"""
Sanctions API Routes - CRUD operations for sanctions.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    DbSession,
    CurrentUser,
    RequireAdmin,
    RequireTeacherOrAdmin,
    PaginationParams,
    AuditServiceDep,
    NotificationServiceDep,
    ClientInfo,
)
from app.models import (
    Sanction,
    SanctionTypeEnum,
    User,
    RoleEnum,
)
from app.schemas import (
    SanctionResponse,
    SanctionCreate,
    SanctionUpdate,
    SanctionResolve,
)
from app.repositories import SanctionRepository

router = APIRouter(prefix="/sanctions", tags=["sanctions"])


@router.get("", response_model=List[SanctionResponse])
async def list_sanctions(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    student_id: Optional[UUID] = Query(None),
    sanction_type: Optional[SanctionTypeEnum] = Query(None),
    active_only: bool = Query(True),
):
    """List sanctions with filtering."""
    sanction_repo = SanctionRepository(db)

    if current_user.role == RoleEnum.STUDENT:
        # Students see only their sanctions
        sanctions = await sanction_repo.get_student_sanctions(
            current_user.id,
            active_only=active_only,
            skip=pagination["offset"],
            limit=pagination["limit"],
        )
    elif current_user.role == RoleEnum.TEACHER:
        # Teachers see sanctions for their classes
        from app.models import StudentClass, SchoolClass, TeacherSubject
        stmt = select(StudentClass.student_id).join(SchoolClass).join(
            TeacherSubject, TeacherSubject.classes.contains(SchoolClass)
        ).where(
            TeacherSubject.teacher_id == current_user.id,
            TeacherSubject.is_active == True,
        )
        result = await db.execute(stmt)
        student_ids = [row[0] for row in result.all()]

        stmt = select(Sanction).where(Sanction.student_id.in_(student_ids))
        if active_only:
            stmt = stmt.where(Sanction.is_active == True)
        if sanction_type:
            stmt = stmt.where(Sanction.sanction_type == sanction_type)
        stmt = stmt.order_by(Sanction.created_at.desc())
        stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
        result = await db.execute(stmt)
        sanctions = result.scalars().all()
    else:
        # Admins see all
        stmt = select(Sanction)
        if student_id:
            stmt = stmt.where(Sanction.student_id == student_id)
        if active_only:
            stmt = stmt.where(Sanction.is_active == True)
        if sanction_type:
            stmt = stmt.where(Sanction.sanction_type == sanction_type)
        stmt = stmt.order_by(Sanction.created_at.desc())
        stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
        result = await db.execute(stmt)
        sanctions = result.scalars().all()

    return [SanctionResponse.model_validate(s) for s in sanctions]


@router.post("", response_model=SanctionResponse, status_code=status.HTTP_201_CREATED)
async def create_sanction(
    db: DbSession,
    audit: AuditServiceDep,
    notification: NotificationServiceDep,
    client_info: ClientInfo,
    sanction_data: SanctionCreate,
    current_user: User = Depends(RequireTeacherOrAdmin),,
):
):
    """Create new sanction."""
    # Verify student
    stmt = select(User).where(User.id == sanction_data.student_id, User.role == RoleEnum.STUDENT)
    result = await db.execute(stmt)
    student = result.scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Check teacher permission - can only sanction students in their classes
    if current_user.role == RoleEnum.TEACHER:
        from app.models import StudentClass, SchoolClass, TeacherSubject
        stmt = select(StudentClass.student_id).join(SchoolClass).join(
            TeacherSubject, TeacherSubject.classes.contains(SchoolClass)
        ).where(
            TeacherSubject.teacher_id == current_user.id,
            TeacherSubject.is_active == True,
        )
        result = await db.execute(stmt)
        teacher_student_ids = [row[0] for row in result.all()]

        if sanction_data.student_id not in teacher_student_ids:
            raise HTTPException(status_code=403, detail="You can only sanction students in your classes")

    # Create sanction
    sanction = Sanction(
        student_id=sanction_data.student_id,
        issued_by=current_user.id,
        sanction_type=sanction_data.sanction_type,
        reason=sanction_data.reason,
        description=sanction_data.description,
        behavior_points=sanction_data.behavior_points,
        valid_until=sanction_data.valid_until,
    )

    db.add(sanction)
    await db.flush()
    await db.refresh(sanction)

    # Audit log
    await audit.log_sanction_issued(
        current_user.id,
        sanction.id,
        sanction_data.student_id,
        sanction_data.sanction_type.value,
        **client_info,
    )

    # Notify student
    await notification.notify_sanction(
        sanction_data.student_id,
        sanction_data.sanction_type.value,
        sanction_data.reason,
        sanction.id,
        current_user.full_name,
    )

    return SanctionResponse.model_validate(sanction)


@router.get("/{sanction_id}", response_model=SanctionResponse)
async def get_sanction(
    sanction_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get sanction by ID."""
    stmt = select(Sanction).where(Sanction.id == sanction_id)
    result = await db.execute(stmt)
    sanction = result.scalar_one_or_none()
    if not sanction:
        raise HTTPException(status_code=404, detail="Sanction not found")

    # Check permission
    if current_user.role == RoleEnum.STUDENT and sanction.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    return SanctionResponse.model_validate(sanction)


async def update_sanction(
    sanction_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    sanction_data: SanctionUpdate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Update sanction (admin only)."""
    stmt = select(Sanction).where(Sanction.id == sanction_id)
    result = await db.execute(stmt)
    sanction = result.scalar_one_or_none()
    if not sanction:
        raise HTTPException(status_code=404, detail="Sanction not found")

    for field, value in sanction_data.model_dump(exclude_unset=True).items():
        setattr(sanction, field, value)

    await db.commit()
    await db.refresh(sanction)
    return SanctionResponse.model_validate(sanction)


async def resolve_sanction(
    sanction_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    resolve_data: SanctionResolve,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Resolve (revoke) sanction."""
    stmt = select(Sanction).where(Sanction.id == sanction_id)
    result = await db.execute(stmt)
    sanction = result.scalar_one_or_none()
    if not sanction:
        raise HTTPException(status_code=404, detail="Sanction not found")

    if not sanction.is_active:
        raise HTTPException(status_code=400, detail="Sanction already resolved")

    sanction.revoke(current_user.id, resolve_data.revoke_reason or "")
    await db.commit()
    await db.refresh(sanction)

    # Notify student
    from app.services.notification_service import NotificationService
    notification = NotificationService(db)
    await notification.create_notification(
        recipient_id=sanction.student_id,
        notification_type="sanction",
        title="Санкция снята",
        message=f"Санкция '{sanction.sanction_type.value}' была снята администрацией",
        related_object_type="sanction",
        related_object_id=str(sanction_id),
    )

    return SanctionResponse.model_validate(sanction)


async def delete_sanction(
    sanction_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Delete sanction (director only)."""
    stmt = select(Sanction).where(Sanction.id == sanction_id)
    result = await db.execute(stmt)
    sanction = result.scalar_one_or_none()
    if not sanction:
        raise HTTPException(status_code=404, detail="Sanction not found")

    await db.delete(sanction)
    await db.commit()


@router.get("/student/{student_id}/history", response_model=List[SanctionResponse])
async def get_student_sanction_history(
    student_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get full sanction history for a student."""
    # Check permission
    if current_user.role == RoleEnum.STUDENT and student_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    elif current_user.role == RoleEnum.TEACHER:
        # Check if teacher teaches this student
        from app.models import StudentClass, SchoolClass, TeacherSubject
        stmt = select(StudentClass.student_id).join(SchoolClass).join(
            TeacherSubject, TeacherSubject.classes.contains(SchoolClass)
        ).where(
            TeacherSubject.teacher_id == current_user.id,
            TeacherSubject.is_active == True,
        )
        result = await db.execute(stmt)
        teacher_student_ids = [row[0] for row in result.all()]
        if student_id not in teacher_student_ids:
            raise HTTPException(status_code=403, detail="Not allowed")

    sanction_repo = SanctionRepository(db)
    sanctions = await sanction_repo.get_student_sanctions(student_id, active_only=False)
    return [SanctionResponse.model_validate(s) for s in sanctions]


@router.get("/student/{student_id}/stats")
async def get_student_sanction_stats(
    student_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get sanction statistics for a student."""
    sanction_repo = SanctionRepository(db)
    active_count = await sanction_repo.get_active_sanctions_count(student_id)

    # Total behavior points
    stmt = select(func.sum(Sanction.behavior_points)).where(
        Sanction.student_id == student_id,
        Sanction.is_active == True,
    )
    result = await db.execute(stmt)
    total_points = result.scalar() or 0

    # By type
    stmt = select(Sanction.sanction_type, func.count(Sanction.id)).where(
        Sanction.student_id == student_id,
    ).group_by(Sanction.sanction_type)
    result = await db.execute(stmt)
    by_type = {row[0].value: row[1] for row in result.all()}

    return {
        "active_sanctions": active_count,
        "total_behavior_points": total_points,
        "by_type": by_type,
    }