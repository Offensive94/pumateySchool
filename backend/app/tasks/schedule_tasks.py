"""
Schedule-related background tasks.
"""

from celery import shared_task
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, date, timedelta, timezone
from app.core.database import get_db_context
from app.models import Schedule, ScheduleChange, User, Notification
from app.services.notification_service import NotificationService
import logging

logger = logging.getLogger(__name__)


@shared_task
def check_schedule_changes() -> int:
    """Check for schedule changes today and notify affected users."""
    async def _check():
        async with get_db_context() as db:
            today = date.today()

            # Find active schedule changes for today
            stmt = select(ScheduleChange).where(
                and_(
                    ScheduleChange.change_date == today,
                    ScheduleChange.is_active == True,
                )
            )
            result = await db.execute(stmt)
            changes = result.scalars().all()

            if not changes:
                return 0

            notification_service = NotificationService(db)
            notified = 0

            for change in changes:
                # Get the schedule to find affected class
                stmt = select(Schedule).where(Schedule.id == change.schedule_id)
                result = await db.execute(stmt)
                schedule = result.scalar_one_or_none()

                if not schedule:
                    continue

                # Get students in the class
                from app.models import StudentClass, SchoolClass
                stmt = select(StudentClass.student_id).where(
                    and_(
                        StudentClass.school_class_id == schedule.school_class_id,
                        StudentClass.is_active == True,
                    )
                )
                result = await db.execute(stmt)
                student_ids = [row[0] for row in result.all()]

                # Build message
                change_messages = {
                    "substitution": f"Замена учителя на уроке {schedule.subject.name}",
                    "cancellation": f"Отмена урока {schedule.subject.name}",
                    "room_change": f"Смена кабинета для {schedule.subject.name}",
                    "time_change": f"Изменение времени для {schedule.subject.name}",
                }

                message = change_messages.get(change.change_type.value, "Изменение в расписании")
                if change.reason:
                    message += f". Причина: {change.reason}"

                # Notify students
                for student_id in student_ids:
                    await notification_service.create_notification(
                        recipient_id=student_id,
                        notification_type="schedule_change",
                        priority="high",
                        title="Изменение в расписании",
                        message=message,
                        related_object_type="schedule",
                        related_object_id=str(change.id),
                        link=f"/schedule?class={schedule.school_class.name}",
                    )
                    notified += 1

            return notified

    return asyncio.run(_check())


@shared_task
def generate_schedule_for_week(class_id: str, week_start: str) -> bool:
    """Generate schedule for a class for a specific week (placeholder)."""
    async def _generate():
        async with get_db_context() as db:
            # This would integrate with schedule templates
            # For now, just log
            logger.info(f"Schedule generation requested for class {class_id} week {week_start}")
        return True

    return asyncio.run(_generate())


@shared_task
def activate_schedule(schedule_id: str) -> bool:
    """Activate a schedule (deactivate others for same classes)."""
    async def _activate():
        async with get_db_context() as db:
            # Get the schedule to activate
            stmt = select(Schedule).where(Schedule.id == schedule_id)
            result = await db.execute(stmt)
            schedule = result.scalar_one_or_none()

            if not schedule:
                return False

            # Deactivate all schedules for the same class
            stmt = select(Schedule).where(
                and_(
                    Schedule.school_class_id == schedule.school_class_id,
                    Schedule.is_active == True,
                )
            )
            result = await db.execute(stmt)
            active_schedules = result.scalars().all()

            for s in active_schedules:
                s.is_active = False

            # Activate the new schedule
            schedule.is_active = True

            await db.commit()
            return True

    return asyncio.run(_activate())


@shared_task
def send_schedule_reminders() -> int:
    """Send reminders about upcoming lessons."""
    async def _send():
        async with get_db_context() as db:
            now = datetime.now(timezone.utc)
            today = now.date()
            current_time = now.time()

            # Find lessons starting in next 15 minutes
            lesson_start = (datetime.combine(today, current_time) + timedelta(minutes=15)).time()

            stmt = select(Schedule).where(
                and_(
                    Schedule.is_active == True,
                    Schedule.weekday == today.isoweekday(),
                )
            )
            result = await db.execute(stmt)
            schedules = result.scalars().all()

            notified = 0
            notification_service = NotificationService(db)

            for schedule in schedules:
                if schedule.start_time <= lesson_start <= (datetime.combine(today, schedule.start_time) + timedelta(minutes=15)).time():
                    # Get students
                    from app.models import StudentClass
                    stmt = select(StudentClass.student_id).where(
                        and_(
                            StudentClass.school_class_id == schedule.school_class_id,
                            StudentClass.is_active == True,
                        )
                    )
                    result = await db.execute(stmt)
                    student_ids = [row[0] for row in result.all()]

                    for student_id in student_ids:
                        await notification_service.create_notification(
                            recipient_id=student_id,
                            notification_type="schedule_change",
                            priority="normal",
                            title="Скоро начнется урок",
                            message=f"Через 15 минут начнется {schedule.subject.name} в кабинете {schedule.room_number or 'не указан'}",
                            related_object_type="schedule",
                            related_object_id=str(schedule.id),
                        )
                        notified += 1

            return notified

    return asyncio.run(_send())


import asyncio