"""
Grades API Routes - CRUD operations for grades.
"""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    DbSession,
    CurrentUser,
    RequireAdminDep,
    RequireTeacherOrAdminDep,
    PaginationParams,
    AuditServiceDep,
    get_client_info,
    ClientInfo,
)
from app.models import Grade, GradeType, Subject, SchoolClass, User
from app.schemas import (
    GradeResponse,
    GradeCreate,
    GradeUpdate,
    GradeListResponse,
    SectionFinalGradeResponse,
    SectionFinalGradeCreate,
    SectionFinalGradeUpdate,
    SectionFinalGradeListResponse,
)
from app.repositories import GradeRepository

router = APIRouter(prefix="/grades", tags=["grades"])


@router.get("", response_model=GradeListResponse)
async def list_grades(
    db: DbSession,
    pagination: PaginationParams,
    audit: AuditServiceDep,
    student_id: Optional[UUID] = Query(None),
    subject_id: Optional[UUID] = Query(None),
    teacher_id: Optional[UUID] = Query(None),
    grade_type: Optional[GradeType] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user: RequireTeacherOrAdminDep = None,
):
    """List grades with filtering and pagination."""
    grade_repo = GradeRepository(db)

    filters = {}
    if student_id:
        filters["student_id"] = student_id
    if subject_id:
        filters["subject_id"] = subject_id
    if teacher_id:
        filters["teacher_id"] = teacher_id
    if grade_type:
        filters["grade_type"] = grade_type

    grades = await grade_repo.get_all(
        skip=pagination["offset"],
        limit=pagination["limit"],
        filters=filters,
    )

    total = await grade_repo.count(filters)

    return GradeListResponse(
        grades=[GradeResponse.model_validate(g) for g in grades],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
        total_pages=(total + pagination["page_size"] - 1) // pagination["page_size"],
    )


@router.post("", response_model=GradeResponse, status_code=status.HTTP_201_CREATED)
async def create_grade(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    grade_data: GradeCreate,
    current_user: RequireTeacherOrAdminDep = None,
):
    """Create a new grade."""
    grade_repo = GradeRepository(db)

    # Verify student exists
    from app.repositories import UserRepository
    user_repo = UserRepository(db)
    student = await user_repo.get_by_id(grade_data.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Verify subject exists
    from app.models import Subject
    stmt = select(Subject).where(Subject.id == grade_data.subject_id)
    result = await db.execute(stmt)
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    grade = Grade(
        student_id=grade_data.student_id,
        subject_id=grade_data.subject_id,
        teacher_id=current_user.id,
        grade_value=grade_data.grade_value,
        grade_type=grade_data.grade_type,
        grade_date=grade_data.grade_date,
        description=grade_data.description,
        weight=grade_data.weight,
    )

    await grade_repo.create(grade)
    await db.commit()
    await db.refresh(grade)

    await audit.log_action(
        user_id=current_user.id,
        action="create",
        entity_type="grade",
        entity_id=grade.id,
        new_values=grade_data.model_dump(),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return grade


@router.get("/my", response_model=GradeListResponse)
async def get_my_grades(
    db: DbSession,
    pagination: PaginationParams,
    subject_id: Optional[UUID] = Query(None),
    grade_type: Optional[GradeType] = Query(None),
    current_user: CurrentUser = None,
):
    """Get current user's grades (for students/parents)."""
    grade_repo = GradeRepository(db)

    # For students, get their own grades
    if current_user.role == "student":
        grades = await grade_repo.get_student_grades(current_user.id, subject_id)
    elif current_user.role == "parent":
        # Get children's grades
        from app.models import StudentProfile
        stmt = select(StudentProfile).where(StudentProfile.parent_id == current_user.id)
        result = await db.execute(stmt)
        children = result.scalars().all()
        all_grades = []
        for child in children:
            child_grades = await grade_repo.get_student_grades(child.user_id, subject_id)
            all_grades.extend(child_grades)
        grades = all_grades
    elif current_user.role == "teacher":
        grades = await grade_repo.get_teacher_grades(current_user.id, subject_id)
    else:
        grades = []

    # Apply grade_type filter
    if grade_type:
        grades = [g for g in grades if g.grade_type == grade_type]

    # Apply pagination
    total = len(grades)
    grades = grades[pagination["offset"]:pagination["offset"] + pagination["limit"]]

    return GradeListResponse(
        grades=[GradeResponse.model_validate(g) for g in grades],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
        total_pages=(total + pagination["page_size"] - 1) // pagination["page_size"],
    )


@router.get("/student/{student_id}", response_model=GradeListResponse)
async def get_student_grades(
    db: DbSession,
    pagination: PaginationParams,
    student_id: UUID,
    subject_id: Optional[UUID] = Query(None),
    current_user: RequireTeacherOrAdminDep = None,
):
    """Get grades for a specific student."""
    grade_repo = GradeRepository(db)
    grades = await grade_repo.get_student_grades(student_id, subject_id)

    total = len(grades)
    grades = grades[pagination["offset"]:pagination["offset"] + pagination["limit"]]

    return GradeListResponse(
        grades=[GradeResponse.model_validate(g) for g in grades],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
        total_pages=(total + pagination["page_size"] - 1) // pagination["page_size"],
    )


@router.get("/average/{student_id}")
async def get_average_grade(
    db: DbSession,
    student_id: UUID,
    subject_id: Optional[UUID] = Query(None),
    current_user: RequireTeacherOrAdminDep = None,
):
    """Get average grade for a student."""
    grade_repo = GradeRepository(db)
    avg = await grade_repo.get_average_grade(student_id, subject_id)
    return {"average": round(avg, 2) if avg else None}


@router.get("/{grade_id}", response_model=GradeResponse)
async def get_grade(
    db: DbSession,
    grade_id: UUID,
    current_user: RequireTeacherOrAdminDep = None,
):
    """Get grade by ID."""
    grade_repo = GradeRepository(db)
    grade = await grade_repo.get_by_id(grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")
    return grade


@router.patch("/{grade_id}", response_model=GradeResponse)
async def update_grade(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    grade_id: UUID,
    grade_data: GradeUpdate,
    current_user: RequireTeacherOrAdminDep = None,
):
    """Update grade by ID."""
    grade_repo = GradeRepository(db)
    grade = await grade_repo.get_by_id(grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")

    old_values = grade.model_dump()
    update_data = grade_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(grade, field, value)

    await grade_repo.update(grade)
    await db.commit()
    await db.refresh(grade)

    await audit.log_action(
        user_id=current_user.id,
        action="update",
        entity_type="grade",
        entity_id=grade.id,
        old_values=old_values,
        new_values=update_data,
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return grade


@router.delete("/{grade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_grade(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    grade_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Delete grade by ID."""
    grade_repo = GradeRepository(db)
    grade = await grade_repo.get_by_id(grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")

    await grade_repo.delete(grade_id)
    await db.commit()

    await audit.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="grade",
        entity_id=grade_id,
        old_values=grade.model_dump(),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )


# Section Final Grades
@router.get("/sections/final", response_model=SectionFinalGradeListResponse)
async def list_section_final_grades(
    db: DbSession,
    pagination: PaginationParams,
    student_id: Optional[UUID] = Query(None),
    section_id: Optional[UUID] = Query(None),
    current_user: RequireTeacherOrAdminDep = None,
):
    """List section final grades."""
    from app.repositories import GradeRepository
    from app.models import SectionFinalGrade

    filters = {}
    if student_id:
        filters["student_id"] = student_id
    if section_id:
        filters["section_id"] = section_id

    stmt = select(SectionFinalGrade)
    for key, value in filters.items():
        stmt = stmt.where(getattr(SectionFinalGrade, key) == value)
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
    result = await db.execute(stmt)
    grades = result.scalars().all()

    # Count
    count_stmt = select(func.count(SectionFinalGrade.id))
    for key, value in filters.items():
        count_stmt = count_stmt.where(getattr(SectionFinalGrade, key) == value)
    count_result = await db.execute(count_stmt)
    total = count_result.scalar_one()

    return SectionFinalGradeListResponse(
        grades=[SectionFinalGradeResponse.model_validate(g) for g in grades],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
        total_pages=(total + pagination["page_size"] - 1) // pagination["page_size"],
    )


@router.post("/sections/final", response_model=SectionFinalGradeResponse, status_code=status.HTTP_201_CREATED)
async def create_section_final_grade(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    grade_data: SectionFinalGradeCreate,
    current_user: RequireTeacherOrAdminDep = None,
):
    """Create section final grade."""
    from app.models import SectionFinalGrade

    grade = SectionFinalGrade(**grade_data.model_dump())
    db.add(grade)
    await db.flush()
    await db.commit()
    await db.refresh(grade)

    await audit.log_action(
        user_id=current_user.id,
        action="create",
        entity_type="section_final_grade",
        entity_id=grade.id,
        new_values=grade_data.model_dump(),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return grade


@router.get("/sections/final/{grade_id}", response_model=SectionFinalGradeResponse)
async def get_section_final_grade(
    db: DbSession,
    grade_id: UUID,
    current_user: RequireTeacherOrAdminDep = None,
):
    """Get section final grade by ID."""
    from app.models import SectionFinalGrade

    stmt = select(SectionFinalGrade).where(SectionFinalGrade.id == grade_id)
    result = await db.execute(stmt)
    grade = result.scalar_one_or_none()
    if not grade:
        raise HTTPException(status_code=404, detail="Section final grade not found")
    return grade


@router.patch("/sections/final/{grade_id}", response_model=SectionFinalGradeResponse)
async def update_section_final_grade(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    grade_id: UUID,
    grade_data: SectionFinalGradeUpdate,
    current_user: RequireTeacherOrAdminDep = None,
):
    """Update section final grade."""
    from app.models import SectionFinalGrade

    stmt = select(SectionFinalGrade).where(SectionFinalGrade.id == grade_id)
    result = await db.execute(stmt)
    grade = result.scalar_one_or_none()
    if not grade:
        raise HTTPException(status_code=404, detail="Section final grade not found")

    old_values = grade.model_dump()
    update_data = grade_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(grade, field, value)

    await db.flush()
    await db.commit()
    await db.refresh(grade)

    await audit.log_action(
        user_id=current_user.id,
        action="update",
        entity_type="section_final_grade",
        entity_id=grade.id,
        old_values=old_values,
        new_values=update_data,
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return grade


@router.delete("/sections/final/{grade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_section_final_grade(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    grade_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Delete section final grade."""
    from app.models import SectionFinalGrade

    stmt = select(SectionFinalGrade).where(SectionFinalGrade.id == grade_id)
    result = await db.execute(stmt)
    grade = result.scalar_one_or_none()
    if not grade:
        raise HTTPException(status_code=404, detail="Section final grade not found")

    await db.delete(grade)
    await db.commit()

    await audit.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="section_final_grade",
        entity_id=grade_id,
        old_values=grade.model_dump(),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

