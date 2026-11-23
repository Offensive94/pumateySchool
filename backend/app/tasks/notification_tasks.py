"""
Notification background tasks.
"""

from celery import shared_task
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta, timezone
from app.core.database import get_db_context
from app.models import (
    Notification,
    NotificationTypeEnum,
    Homework,
    HomeworkSubmission,
    User,
    User as UserModel,
    NotificationSettings,
    RoleEnum,
)
from app.services.notification_service import NotificationService
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_homework_reminders() -> int:
    """Send reminders for homework due soon."""
    async def _send():
        async with get_db_context() as db:
            # Find homework due in 24 hours
            now = datetime.now(timezone.utc)
            due_soon = now + timedelta(hours=24)
            due_very_soon = now + timedelta(hours=2)

            # Homework due in 24 hours
            stmt = select(Homework).where(
                and_(
                    Homework.due_date <= due_soon,
                    Homework.due_date > now,
                    Homework.is_active == True,
                    Homework.status != "graded",
                )
            )
            result = await db.execute(stmt)
            homework_list = result.scalars().all()

            count = 0
            notification_service = NotificationService(db)

            for hw in homework_list:
                # Get students who haven't submitted
                stmt = select(HomeworkSubmission.student_id).where(
                    HomeworkSubmission.homework_id == hw.id
                )
                result = await db.execute(stmt)
                submitted_ids = {row[0] for row in result.all()}

                # Get all students in homework classes
                student_ids = []
                for class_obj in hw.classes:
                    from app.models import StudentClass
                    stmt = select(StudentClass.student_id).where(
                        and_(
                            StudentClass.school_class_id == class_obj.id,
                            StudentClass.is_active == True,
                        )
                    )
                    result = await db.execute(stmt)
                    class_students = [row[0] for row in result.all()]
                    student_ids.extend(class_students)

                # Filter out already submitted
                pending_students = [sid for sid in student_ids if sid not in submitted_ids]

                # Send reminders
                for student_id in pending_students:
                    # Check notification settings
                    stmt = select(NotificationSettings).where(
                        NotificationSettings.user_id == student_id
                    )
                    result = await db.execute(stmt)
                    settings = result.scalar_one_or_none()

                    if settings and settings.notify_homework_due:
                        hours_left = int((hw.due_date - now).total_seconds() / 3600)
                        await notification_service.notify_homework_due(
                            student_id,
                            hw.title,
                            hw.id,
                            hours_left,
                        )
                        count += 1

                # Urgent reminders (2 hours)
                if hw.due_date <= due_very_soon:
                    for student_id in pending_students:
                        stmt = select(NotificationSettings).where(
                            NotificationSettings.user_id == student_id
                        )
                        result = await db.execute(stmt)
                        settings = result.scalar_one_or_none()

                        if settings and settings.notify_homework_due:
                            await notification_service.notify_homework_due(
                                student_id,
                                hw.title,
                                hw.id,
                                2,
                            )

            return count

    return asyncio.run(_send())


@shared_task
def send_daily_digest() -> int:
    """Send daily email digest to users who opted in."""
    async def _send():
        async with get_db_context() as db:
            # Get users with email digest enabled
            stmt = select(UserModel).join(NotificationSettings).where(
                and_(
                    NotificationSettings.email_digest == True,
                    NotificationSettings.email_notifications == True,
                    UserModel.is_active == True,
                    UserModel.email.isnot(None),
                )
            )
            result = await db.execute(stmt)
            users = result.scalars().all()

            count = 0
            yesterday = datetime.now(timezone.utc) - timedelta(days=1)

            for user in users:
                # Get unread notifications from last 24h
                stmt = select(Notification).where(
                    and_(
                        Notification.recipient_id == user.id,
                        Notification.created_at >= yesterday,
                        Notification.is_read == False,
                    )
                ).order_by(Notification.created_at.desc()).limit(20)
                result = await db.execute(stmt)
                notifications = result.scalars().all()

                if not notifications:
                    continue

                # Build digest email
                # TODO: Send email via email_tasks.send_email
                count += 1

            return count

    return asyncio.run(_send())


@shared_task
def cleanup_old_notifications() -> int:
    """Clean up read notifications older than 30 days."""
    async def _cleanup():
        async with get_db_context() as db:
            cutoff = datetime.now(timezone.utc) - timedelta(days=30)

            stmt = select(Notification).where(
                and_(
                    Notification.is_read == True,
                    Notification.read_at < cutoff,
                )
            )
            result = await db.execute(stmt)
            notifications = result.scalars().all()

            count = 0
            for n in notifications:
                await db.delete(n)
                count += 1

            await db.commit()
            logger.info(f"Cleaned up {count} old notifications")
            return count

    return asyncio.run(_cleanup())


@shared_task
def notify_grade_created(student_id: str, subject_name: str, grade_value: int, teacher_name: str, grade_id: str) -> bool:
    """Send grade notification (async)."""
    async def _notify():
        async with get_db_context() as db:
            service = NotificationService(db)
            await service.notify_new_grade(
                student_id=student_id,
                subject_name=subject_name,
                grade_value=grade_value,
                teacher_name=teacher_name,
                grade_id=grade_id,
            )
        return True

    return asyncio.run(_notify())


@shared_task
def notify_homework_created(student_ids: list, subject_name: str, homework_title: str, homework_id: str, due_date: str) -> int:
    """Send homework notifications to multiple students."""
    async def _notify():
        async with get_db_context() as db:
            service = NotificationService(db)
            due_dt = datetime.fromisoformat(due_date)
            await service.notify_new_homework(
                student_ids=student_ids,
                subject_name=subject_name,
                homework_title=homework_title,
                homework_id=homework_id,
                due_date=due_dt,
            )
        return len(student_ids)

    return asyncio.run(_notify())


@shared_task
def notify_sanction_issued(student_id: str, sanction_type: str, reason: str, sanction_id: str, issued_by_name: str) -> bool:
    """Send sanction notification."""
    async def _notify():
        async with get_db_context() as db:
            service = NotificationService(db)
            await service.notify_sanction(
                student_id=student_id,
                sanction_type=sanction_type,
                reason=reason,
                sanction_id=sanction_id,
                issued_by_name=issued_by_name,
            )
        return True

    return asyncio.run(_notify())


@shared_task
def notify_schedule_change(class_name: str, message: str, schedule_id: str) -> int:
    """Notify all students in class about schedule change."""
    async def _notify():
        async with get_db_context() as db:
            service = NotificationService(db)
            notifications = await service.notify_schedule_change(
                class_name=class_name,
                message=message,
                schedule_id=schedule_id,
            )
        return len(notifications)

    return asyncio.run(_notify())


import asyncio