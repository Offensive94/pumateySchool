"""
Homework API Routes - CRUD operations for homework and submissions.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
import os
import uuid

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
    Homework,
    HomeworkSubmission,
    HomeworkStatusEnum,
    HomeworkSubmissionStatusEnum,
    User,
    Subject,
    SchoolClass,
    RoleEnum,
)
from app.schemas import (
    HomeworkResponse,
    HomeworkCreate,
    HomeworkUpdate,
    HomeworkSubmissionResponse,
    HomeworkSubmissionCreate,
    HomeworkSubmissionGrade,
)
from app.repositories import HomeworkRepository
from app.core.config import settings

router = APIRouter(prefix="/homework", tags=["homework"])


@router.get("", response_model=List[HomeworkResponse])
async def list_homework(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    subject_id: Optional[UUID] = Query(None),
    class_id: Optional[UUID] = Query(None),
    status_filter: Optional[HomeworkStatusEnum] = Query(None),
):
    """List homework with filtering."""
    homework_repo = HomeworkRepository(db)

    if current_user.role == RoleEnum.STUDENT:
        # Get student's class
        from app.models import StudentClass
        stmt = select(StudentClass).where(
            StudentClass.student_id == current_user.id,
            StudentClass.is_active == True,
        )
        result = await db.execute(stmt)
        student_class = result.scalar_one_or_none()
        if not student_class:
            return []

        homework = await homework_repo.get_student_homework(
            current_user.id,
            student_class.school_class.name,
            skip=pagination["offset"],
            limit=pagination["limit"],
        )
    elif current_user.role == RoleEnum.TEACHER:
        homework = await homework_repo.get_teacher_homework(
            current_user.id,
            skip=pagination["offset"],
            limit=pagination["limit"],
        )
    else:
        # Admin - all homework
        stmt = select(Homework).where(Homework.is_active == True)
        if subject_id:
            stmt = stmt.where(Homework.subject_id == subject_id)
        if status_filter:
            stmt = stmt.where(Homework.status == status_filter)
        stmt = stmt.order_by(Homework.due_date.asc()).offset(pagination["offset"]).limit(pagination["limit"])
        result = await db.execute(stmt)
        homework = result.scalars().all()

    return [HomeworkResponse.model_validate(h) for h in homework]


@router.post("", response_model=HomeworkResponse, status_code=status.HTTP_201_CREATED)
async def create_homework(
    db: DbSession,
    audit: AuditServiceDep,
    notification: NotificationServiceDep,
    client_info: ClientInfo,
    homework_data: HomeworkCreate,
    current_user: User = Depends(RequireTeacherOrAdmin),,
):
):
    """Create new homework."""
    # Verify subject
    stmt = select(Subject).where(Subject.id == homework_data.subject_id)
    result = await db.execute(stmt)
    subject = result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")

    # Verify classes
    class_ids = homework_data.class_ids
    if class_ids:
        stmt = select(SchoolClass).where(SchoolClass.id.in_(class_ids))
        result = await db.execute(stmt)
        classes = result.scalars().all()
        if len(classes) != len(class_ids):
            raise HTTPException(status_code=404, detail="One or more classes not found")
    else:
        classes = []

    # Check teacher permission
    if current_user.role == RoleEnum.TEACHER:
        from app.models import TeacherSubject
        stmt = select(TeacherSubject).where(
            TeacherSubject.teacher_id == current_user.id,
            TeacherSubject.subject_id == homework_data.subject_id,
            TeacherSubject.is_active == True,
        )
        result = await db.execute(stmt)
        teacher_subject = result.scalar_one_or_none()
        if not teacher_subject:
            raise HTTPException(status_code=403, detail="You don't teach this subject")

        # Check if teacher teaches these classes
        for class_obj in classes:
            if class_obj not in teacher_subject.classes:
                raise HTTPException(status_code=403, detail=f"You don't teach class {class_obj.name}")

    # Create homework
    homework = Homework(
        subject_id=homework_data.subject_id,
        teacher_id=current_user.id,
        title=homework_data.title,
        description=homework_data.description,
        attachment_path=homework_data.attachment_path,
        due_date=homework_data.due_date,
        max_grade=homework_data.max_grade,
    )

    homework.classes = classes
    db.add(homework)
    await db.flush()
    await db.refresh(homework)

    # Audit log
    await audit.log_homework_created(
        current_user.id,
        homework.id,
        homework_data.subject_id,
        [str(c) for c in class_ids],
        **client_info,
    )

    # Get student IDs for notification
    student_ids = []
    for class_obj in classes:
        from app.models import StudentClass
        stmt = select(StudentClass).where(
            StudentClass.school_class_id == class_obj.id,
            StudentClass.is_active == True,
        )
        result = await db.execute(stmt)
        student_classes = result.scalars().all()
        student_ids.extend([sc.student_id for sc in student_classes])

    # Notify students
    if student_ids:
        await notification.notify_new_homework(
            student_ids,
            subject.name,
            homework_data.title,
            homework.id,
            homework_data.due_date,
        )

    return HomeworkResponse.model_validate(homework)


@router.get("/{homework_id}", response_model=HomeworkResponse)
async def get_homework(
    homework_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get homework by ID."""
    stmt = select(Homework).where(Homework.id == homework_id)
    result = await db.execute(stmt)
    homework = result.scalar_one_or_none()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check permission
    if current_user.role == RoleEnum.STUDENT:
        from app.models import StudentClass
        stmt = select(StudentClass).where(
            StudentClass.student_id == current_user.id,
            StudentClass.is_active == True,
        )
        result = await db.execute(stmt)
        student_class = result.scalar_one_or_none()
        if not student_class:
            raise HTTPException(status_code=403, detail="Not allowed")

        # Check if homework is for student's class
        class_ids = [c.id for c in homework.classes]
        if student_class.school_class_id not in class_ids:
            raise HTTPException(status_code=403, detail="Not allowed")

    return HomeworkResponse.model_validate(homework)


async def update_homework(
    homework_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    homework_data: HomeworkUpdate,
    current_user: User = Depends(RequireTeacherOrAdmin),,
):
):
    """Update homework."""
    stmt = select(Homework).where(Homework.id == homework_id)
    result = await db.execute(stmt)
    homework = result.scalar_one_or_none()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check permission
    if current_user.role == RoleEnum.TEACHER and homework.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Update fields
    for field, value in homework_data.model_dump(exclude_unset=True).items():
        if field == "class_ids":
            if value is not None:
                stmt = select(SchoolClass).where(SchoolClass.id.in_(value))
                result = await db.execute(stmt)
                classes = result.scalars().all()
                homework.classes = classes
        else:
            setattr(homework, field, value)

    await db.commit()
    await db.refresh(homework)
    return HomeworkResponse.model_validate(homework)


async def delete_homework(
    homework_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    current_user: User = Depends(RequireAdmin),,
):
):
    """Delete homework."""
    stmt = select(Homework).where(Homework.id == homework_id)
    result = await db.execute(stmt)
    homework = result.scalar_one_or_none()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    await db.delete(homework)
    await db.commit()


# Homework Submission endpoints
@router.post("/{homework_id}/submit", response_model=HomeworkSubmissionResponse, status_code=status.HTTP_201_CREATED)
async def submit_homework(
    homework_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
    audit: AuditServiceDep,
    notification: NotificationServiceDep,
    client_info: ClientInfo,
    submission_data: HomeworkSubmissionCreate,
    file: Optional[UploadFile] = File(None),
):
    """Submit homework."""
    if current_user.role != RoleEnum.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can submit homework")

    # Verify homework
    stmt = select(Homework).where(Homework.id == homework_id)
    result = await db.execute(stmt)
    homework = result.scalar_one_or_none()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check if homework is for student's class
    from app.models import StudentClass
    stmt = select(StudentClass).where(
        StudentClass.student_id == current_user.id,
        StudentClass.is_active == True,
    )
    result = await db.execute(stmt)
    student_class = result.scalar_one_or_none()
    if not student_class:
        raise HTTPException(status_code=403, detail="Not allowed")

    class_ids = [c.id for c in homework.classes]
    if student_class.school_class_id not in class_ids:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Check if already submitted
    stmt = select(HomeworkSubmission).where(
        HomeworkSubmission.homework_id == homework_id,
        HomeworkSubmission.student_id == current_user.id,
    )
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Already submitted")

    # Handle file upload
    file_path = None
    if file:
        # Validate file
        if file.size > settings.MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File too large")

        # Save file
        upload_dir = os.path.join(settings.UPLOAD_DIR, "homework_submissions")
        os.makedirs(upload_dir, exist_ok=True)
        file_ext = os.path.splitext(file.filename)[1]
        unique_name = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(upload_dir, unique_name)

        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

    # Check if late
    is_late = datetime.now(timezone.utc) > homework.due_date

    # Create submission
    submission = HomeworkSubmission(
        homework_id=homework_id,
        student_id=current_user.id,
        answer_text=submission_data.answer_text,
        attachment_path=file_path,
        status=HomeworkSubmissionStatusEnum.SUBMITTED,
        submitted_at=datetime.now(timezone.utc),
        is_late=is_late,
    )

    db.add(submission)
    await db.flush()
    await db.refresh(submission)

    # Update homework status if needed
    if homework.status == HomeworkStatusEnum.ASSIGNED:
        homework.status = HomeworkStatusEnum.IN_PROGRESS

    await db.commit()

    # Audit log
    await audit.log_homework_submitted(current_user.id, homework_id, is_late, **client_info)

    return HomeworkSubmissionResponse.model_validate(submission)


@router.get("/{homework_id}/submissions", response_model=List[HomeworkSubmissionResponse])
async def list_submissions(
    homework_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """List submissions for homework."""
    # Check permission
    stmt = select(Homework).where(Homework.id == homework_id)
    result = await db.execute(stmt)
    homework = result.scalar_one_or_none()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    if current_user.role == RoleEnum.STUDENT:
        # Students see only their submission
        stmt = select(HomeworkSubmission).where(
            HomeworkSubmission.homework_id == homework_id,
            HomeworkSubmission.student_id == current_user.id,
        )
    elif current_user.role == RoleEnum.TEACHER:
        if homework.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not allowed")
        stmt = select(HomeworkSubmission).where(HomeworkSubmission.homework_id == homework_id)
    else:
        stmt = select(HomeworkSubmission).where(HomeworkSubmission.homework_id == homework_id)

    result = await db.execute(stmt)
    submissions = result.scalars().all()
    return [HomeworkSubmissionResponse.model_validate(s) for s in submissions]


async def grade_submission(
    submission_id: UUID,
    db: DbSession,
    audit: AuditServiceDep,
    notification: NotificationServiceDep,
    client_info: ClientInfo,
    grade_data: HomeworkSubmissionGrade,
    current_user: User = Depends(RequireTeacherOrAdmin),,
):
):
    """Grade a homework submission."""
    stmt = select(HomeworkSubmission).where(HomeworkSubmission.id == submission_id)
    result = await db.execute(stmt)
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    # Check permission
    homework = submission.homework
    if current_user.role == RoleEnum.TEACHER and homework.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Create grade
    grade = Grade(
        student_id=submission.student_id,
        subject_id=homework.subject_id,
        teacher_id=current_user.id,
        grade_value=grade_data.grade_value,
        grade_type=GradeTypeEnum.HOMEWORK,
        topic=homework.title,
        comment=grade_data.teacher_comment,
        grade_date=date.today(),
        weight=1.0,
    )

    db.add(grade)
    await db.flush()

    # Update submission
    submission.status = HomeworkSubmissionStatusEnum.GRADED
    submission.grade_id = grade.id
    submission.teacher_comment = grade_data.teacher_comment
    submission.graded_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(submission)

    # Notify student
    await notification.notify_homework_graded(
        submission.student_id,
        homework.title,
        grade_data.grade_value,
        homework.id,
    )

    return HomeworkSubmissionResponse.model_validate(submission)


from datetime import date, timezone
from app.models import Grade, GradeTypeEnum