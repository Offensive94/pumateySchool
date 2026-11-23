"""
Schedule API Routes - CRUD operations for schedules, changes, and bells.
"""

from typing import Optional, List
from uuid import UUID
from datetime import date, time
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy import select, and_, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession
import openpyxl
import os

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
    Schedule,
    ScheduleChange,
    ScheduleChangeTypeEnum,
    Bell,
    SchoolClass,
    Subject,
    User,
    RoleEnum,
)
from app.schemas import (
    ScheduleResponse,
    ScheduleCreate,
    ScheduleUpdate,
    ScheduleChangeResponse,
    ScheduleChangeCreate,
    ScheduleChangeUpdate,
    BellResponse,
    BellCreate,
    BellUpdate,
    ScheduleTemplateResponse,
    ScheduleTemplateCreate,
    ScheduleTemplateUpdate,
)
from app.core.config import settings

router = APIRouter(prefix="/schedule", tags=["schedule"])


@router.get("", response_model=List[ScheduleResponse])
async def list_schedules(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    class_id: Optional[UUID] = Query(None),
    teacher_id: Optional[UUID] = Query(None),
    weekday: Optional[int] = Query(None, ge=1, le=7),
    active_only: bool = Query(True),
):
    """List schedules with filtering."""
    stmt = select(Schedule)
    if active_only:
        stmt = stmt.where(Schedule.is_active == True)

    if current_user.role == RoleEnum.STUDENT:
        # Get student's class
        from app.models import StudentClass
        stmt_sc = select(StudentClass).where(
            StudentClass.student_id == current_user.id,
            StudentClass.is_active == True,
        )
        result = await db.execute(stmt_sc)
        student_class = result.scalar_one_or_none()
        if student_class:
            stmt = stmt.where(Schedule.school_class_id == student_class.school_class_id)
        else:
            return []
    elif current_user.role == RoleEnum.TEACHER:
        stmt = stmt.where(Schedule.teacher_id == current_user.id)

    if class_id:
        stmt = stmt.where(Schedule.school_class_id == class_id)
    if teacher_id and current_user.role in (RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER):
        stmt = stmt.where(Schedule.teacher_id == teacher_id)
    if weekday:
        stmt = stmt.where(Schedule.weekday == weekday)

    stmt = stmt.order_by(Schedule.weekday, Schedule.lesson_number)
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
    result = await db.execute(stmt)
    schedules = result.scalars().all()

    return [ScheduleResponse.model_validate(s) for s in schedules]


@router.get("/by-class/{class_id}", response_model=List[ScheduleResponse])
async def get_class_schedule(
    class_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    """Get schedule for a specific class."""
    stmt = select(Schedule).where(
        Schedule.school_class_id == class_id,
        Schedule.is_active == True,
    )
    if date_from:
        stmt = stmt.where(Schedule.valid_from <= date_from)
    if date_to:
        stmt = stmt.where(or_(Schedule.valid_until.is_(None), Schedule.valid_until >= date_to))

    stmt = stmt.order_by(Schedule.weekday, Schedule.lesson_number)
    result = await db.execute(stmt)
    schedules = result.scalars().all()

    return [ScheduleResponse.model_validate(s) for s in schedules]


@router.post("", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    schedule_data: ScheduleCreate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Create new schedule entry."""
    # Verify class
    stmt = select(SchoolClass).where(SchoolClass.id == schedule_data.school_class_id)
    result = await db.execute(stmt)
    class_obj = result.scalar_one_or_none()
    if not class_obj:
        raise HTTPException(status_code=404, detail="Class not found")

    # Verify subject
    stmt = select(Subject).where(Subject.id == schedule_data.subject_id)
    result = await db.execute(stmt)
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    # Verify teacher if provided
    if schedule_data.teacher_id:
        stmt = select(User).where(User.id == schedule_data.teacher_id, User.role == RoleEnum.TEACHER)
        result = await db.execute(stmt)
        teacher = result.scalar_one_or_none()
        if not teacher:
            raise HTTPException(status_code=404, detail="Teacher not found")

    # Check for conflicts
    stmt = select(Schedule).where(
        Schedule.school_class_id == schedule_data.school_class_id,
        Schedule.weekday == schedule_data.weekday,
        Schedule.lesson_number == schedule_data.lesson_number,
        Schedule.is_active == True,
    )
    result = await db.execute(stmt)
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Time slot already occupied")

    schedule = Schedule(**schedule_data.model_dump())
    db.add(schedule)
    await db.flush()
    await db.refresh(schedule)

    await audit.log_schedule_updated(current_user.id, schedule.id, "create", **client_info)
    return ScheduleResponse.model_validate(schedule)


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get schedule by ID."""
    stmt = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(stmt)
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return ScheduleResponse.model_validate(schedule)


async def update_schedule(
    schedule_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    schedule_data: ScheduleUpdate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Update schedule."""
    stmt = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(stmt)
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    for field, value in schedule_data.model_dump(exclude_unset=True).items():
        setattr(schedule, field, value)

    await db.commit()
    await db.refresh(schedule)

    await audit.log_schedule_updated(current_user.id, schedule_id, "update", **client_info)
    return ScheduleResponse.model_validate(schedule)


async def delete_schedule(
    schedule_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Delete schedule."""
    stmt = select(Schedule).where(Schedule.id == schedule_id)
    result = await db.execute(stmt)
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    await db.delete(schedule)
    await db.commit()

    await audit.log_schedule_updated(current_user.id, schedule_id, "delete", **client_info)


# Schedule Changes (Substitutions)
async def create_schedule_change(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    change_data: ScheduleChangeCreate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Create schedule change (substitution, cancellation, etc.)."""
    # Verify schedule exists
    stmt = select(Schedule).where(Schedule.id == change_data.schedule_id)
    result = await db.execute(stmt)
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")

    # Verify substitute teacher if provided
    if change_data.substitute_teacher_id:
        stmt = select(User).where(
            User.id == change_data.substitute_teacher_id,
            User.role == RoleEnum.TEACHER,
        )
        result = await db.execute(stmt)
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Substitute teacher not found")

    change = ScheduleChange(
        **change_data.model_dump(),
        created_by=current_user.id,
    )

    db.add(change)
    await db.flush()
    await db.refresh(change)

    return ScheduleChangeResponse.model_validate(change)


@router.get("/changes", response_model=List[ScheduleChangeResponse])
async def list_schedule_changes(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    schedule_id: Optional[UUID] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
):
    """List schedule changes."""
    stmt = select(ScheduleChange).where(ScheduleChange.is_active == True)

    if schedule_id:
        stmt = stmt.where(ScheduleChange.schedule_id == schedule_id)
    if date_from:
        stmt = stmt.where(ScheduleChange.change_date >= date_from)
    if date_to:
        stmt = stmt.where(ScheduleChange.change_date <= date_to)

    stmt = stmt.order_by(ScheduleChange.change_date.desc())
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
    result = await db.execute(stmt)
    changes = result.scalars().all()

    return [ScheduleChangeResponse.model_validate(c) for c in changes]


async def delete_schedule_change(
    change_id: UUID,
    db: DbSession,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Delete schedule change."""
    stmt = select(ScheduleChange).where(ScheduleChange.id == change_id)
    result = await db.execute(stmt)
    change = result.scalar_one_or_none()
    if not change:
        raise HTTPException(status_code=404, detail="Change not found")

    await db.delete(change)
    await db.commit()


# Bell Schedule
@router.get("/bells", response_model=List[BellResponse])
async def list_bells(
    db: DbSession,
    current_user: CurrentUser,
    active_only: bool = Query(True),
):
    """List bell schedule."""
    stmt = select(Bell)
    if active_only:
        stmt = stmt.where(Bell.is_active == True)
    stmt = stmt.order_by(Bell.lesson_number)
    result = await db.execute(stmt)
    bells = result.scalars().all()
    return [BellResponse.model_validate(b) for b in bells]


async def create_bell(
    db: DbSession,
    bell_data: BellCreate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Create bell schedule entry."""
    bell = Bell(**bell_data.model_dump())
    db.add(bell)
    await db.flush()
    await db.refresh(bell)
    return BellResponse.model_validate(bell)


async def update_bell(
    bell_id: UUID,
    db: DbSession,
    bell_data: BellUpdate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Update bell schedule entry."""
    stmt = select(Bell).where(Bell.id == bell_id)
    result = await db.execute(stmt)
    bell = result.scalar_one_or_none()
    if not bell:
        raise HTTPException(status_code=404, detail="Bell not found")

    for field, value in bell_data.model_dump(exclude_unset=True).items():
        setattr(bell, field, value)

    await db.commit()
    await db.refresh(bell)
    return BellResponse.model_validate(bell)


async def delete_bell(
    bell_id: UUID,
    db: DbSession,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Delete bell schedule entry."""
    stmt = select(Bell).where(Bell.id == bell_id)
    result = await db.execute(stmt)
    bell = result.scalar_one_or_none()
    if not bell:
        raise HTTPException(status_code=404, detail="Bell not found")

    await db.delete(bell)
    await db.commit()


# Excel Import
async def import_schedule_excel(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    file: UploadFile = File(...),
    class_id: UUID = Query(...),
    current_user: User = Depends(RequireAdmin),,
):
):
    """Import schedule from Excel file."""
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="File must be Excel format")

    # Save temp file
    temp_path = f"/tmp/schedule_import_{uuid.uuid4()}.xlsx"
    with open(temp_path, "wb") as f:
        content = await file.read()
        f.write(content)

    try:
        wb = openpyxl.load_workbook(temp_path)
        ws = wb.active

        # Expected columns: Weekday, Lesson, Subject, Teacher, Room, Start, End
        subjects_cache = {}
        teachers_cache = {}

        created = 0
        for row in ws.iter_rows(min_row=2, values_only=True):
            if not row[0]:
                continue

            try:
                weekday = int(row[0])
                lesson_number = int(row[1])
                subject_name = str(row[2]).strip()
                teacher_name = str(row[3]).strip() if row[3] else None
                room = str(row[4]).strip() if row[4] else None
                start_time = row[5]
                end_time = row[6]

                # Get or create subject
                if subject_name not in subjects_cache:
                    stmt = select(Subject).where(Subject.name == subject_name)
                    result = await db.execute(stmt)
                    subject = result.scalar_one_or_none()
                    if not subject:
                        subject = Subject(name=subject_name, code=subject_name[:20].upper())
                        db.add(subject)
                        await db.flush()
                    subjects_cache[subject_name] = subject

                subject = subjects_cache[subject_name]

                # Get teacher if provided
                teacher_id = None
                if teacher_name:
                    if teacher_name not in teachers_cache:
                        stmt = select(User).where(
                            User.full_name == teacher_name,
                            User.role == RoleEnum.TEACHER,
                        )
                        result = await db.execute(stmt)
                        teacher = result.scalar_one_or_none()
                        teachers_cache[teacher_name] = teacher.id if teacher else None
                    teacher_id = teachers_cache[teacher_name]

                # Check conflict
                stmt = select(Schedule).where(
                    Schedule.school_class_id == class_id,
                    Schedule.weekday == weekday,
                    Schedule.lesson_number == lesson_number,
                    Schedule.is_active == True,
                )
                result = await db.execute(stmt)
                if result.scalar_one_or_none():
                    continue  # Skip conflicts

                # Parse times
                if isinstance(start_time, time):
                    start_t = start_time
                else:
                    start_t = time.fromisoformat(str(start_time))

                if isinstance(end_time, time):
                    end_t = end_time
                else:
                    end_t = time.fromisoformat(str(end_time))

                schedule = Schedule(
                    school_class_id=class_id,
                    subject_id=subject.id,
                    teacher_id=teacher_id,
                    weekday=weekday,
                    lesson_number=lesson_number,
                    start_time=start_t,
                    end_time=end_t,
                    room_number=room,
                    is_active=True,
                )
                db.add(schedule)
                created += 1

            except Exception as e:
                continue

        await db.commit()
        await audit.log_schedule_updated(current_user.id, class_id, f"import_excel_{created}", **client_info)

        return {"imported": created}

    finally:
        os.remove(temp_path)


# Schedule Templates
async def list_templates(
    db: DbSession,
    grade_number: Optional[int] = Query(None, ge=1, le=11),
    current_user: User = Depends(RequireAdmin),,
):
):
    """List schedule templates."""
    from app.models import ScheduleTemplate
    stmt = select(ScheduleTemplate).where(ScheduleTemplate.is_active == True)
    if grade_number:
        stmt = stmt.where(ScheduleTemplate.grade_number == grade_number)
    stmt = stmt.order_by(ScheduleTemplate.grade_number, ScheduleTemplate.name)
    result = await db.execute(stmt)
    templates = result.scalars().all()
    return [ScheduleTemplateResponse.model_validate(t) for t in templates]


async def create_template(
    db: DbSession,
    template_data: ScheduleTemplateCreate,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Create schedule template."""
    from app.models import ScheduleTemplate
    template = ScheduleTemplate(
        **template_data.model_dump(),
        created_by=current_user.id,
    )
    db.add(template)
    await db.flush()
    await db.refresh(template)
    return ScheduleTemplateResponse.model_validate(template)


from datetime import date, time
import uuid