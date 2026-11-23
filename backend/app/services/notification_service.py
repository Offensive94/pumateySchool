"""
Notification Service - Handle all notification logic.
"""

from datetime import datetime, timezone, timedelta
from uuid import UUID
from typing import Optional, List
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Notification,
    NotificationTypeEnum,
    NotificationPriorityEnum,
    User,
    Homework,
    Grade,
    Sanction,
    Announcement,
    Message,
    SchoolClass,
)
from app.schemas import NotificationResponse
from app.repositories import NotificationRepository


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = NotificationRepository(db)

    async def create_notification(
        self,
        recipient_id: UUID,
        notification_type: NotificationTypeEnum,
        title: str,
        message: str,
        priority: NotificationPriorityEnum = NotificationPriorityEnum.NORMAL,
        related_object_type: Optional[str] = None,
        related_object_id: Optional[str] = None,
        link: Optional[str] = None,
        sender_id: Optional[UUID] = None,
    ) -> Notification:
        """Create a new notification."""
        notification = Notification(
            recipient_id=recipient_id,
            notification_type=notification_type,
            priority=priority,
            title=title,
            message=message,
            related_object_type=related_object_type,
            related_object_id=related_object_id,
            link=link,
            sender_id=sender_id,
        )
        self.db.add(notification)
        await self.db.flush()
        return notification

    # Specific notification creators
    async def notify_new_grade(
        self,
        student_id: UUID,
        subject_name: str,
        grade_value: int,
        teacher_name: str,
        grade_id: UUID,
    ) -> Notification:
        return await self.create_notification(
            recipient_id=student_id,
            notification_type=NotificationTypeEnum.GRADE,
            priority=NotificationPriorityEnum.NORMAL,
            title=f"Новая оценка по {subject_name}",
            message=f"Вы получили {grade_value} от {teacher_name}",
            related_object_type="grade",
            related_object_id=str(grade_id),
            link=f"/grades/{grade_id}",
        )

    async def notify_new_homework(
        self,
        student_ids: List[UUID],
        subject_name: str,
        homework_title: str,
        homework_id: UUID,
        due_date: datetime,
    ) -> List[Notification]:
        notifications = []
        for student_id in student_ids:
            notification = await self.create_notification(
                recipient_id=student_id,
                notification_type=NotificationTypeEnum.HOMEWORK,
                priority=NotificationPriorityEnum.HIGH,
                title=f"Новое ДЗ по {subject_name}",
                message=f"{homework_title} — сдать до {due_date.strftime('%d.%m.%Y %H:%M')}",
                related_object_type="homework",
                related_object_id=str(homework_id),
                link=f"/homework/{homework_id}",
            )
            notifications.append(notification)
        return notifications

    async def notify_homework_due(
        self,
        student_id: UUID,
        homework_title: str,
        homework_id: UUID,
        hours_left: int,
    ) -> Notification:
        priority = NotificationPriorityEnum.URGENT if hours_left <= 2 else NotificationPriorityEnum.HIGH
        return await self.create_notification(
            recipient_id=student_id,
            notification_type=NotificationTypeEnum.HOMEWORK_DUE,
            priority=priority,
            title="Срок сдачи ДЗ приближается",
            message=f"До дедлайна по «{homework_title}» осталось {hours_left} ч.",
            related_object_type="homework",
            related_object_id=str(homework_id),
            link=f"/homework/{homework_id}",
        )

    async def notify_homework_graded(
        self,
        student_id: UUID,
        homework_title: str,
        grade_value: int,
        homework_id: UUID,
    ) -> Notification:
        return await self.create_notification(
            recipient_id=student_id,
            notification_type=NotificationTypeEnum.HOMEWORK_GRADED,
            priority=NotificationPriorityEnum.NORMAL,
            title="Домашнее задание оценено",
            message=f"Ваше ДЗ «{homework_title}» оценено на {grade_value}",
            related_object_type="homework",
            related_object_id=str(homework_id),
            link=f"/homework/{homework_id}",
        )

    async def notify_sanction(
        self,
        student_id: UUID,
        sanction_type: str,
        reason: str,
        sanction_id: UUID,
        issued_by_name: str,
    ) -> Notification:
        return await self.create_notification(
            recipient_id=student_id,
            notification_type=NotificationTypeEnum.SANCTION,
            priority=NotificationPriorityEnum.HIGH,
            title=f"Выдана санкция: {sanction_type}",
            message=f"{issued_by_name} выдал(а) санкцию: {reason}",
            related_object_type="sanction",
            related_object_id=str(sanction_id),
            link=f"/sanctions/{sanction_id}",
        )

    async def notify_schedule_change(
        self,
        class_name: str,
        message: str,
        schedule_id: UUID,
    ) -> List[Notification]:
        # Get all students in class
        stmt = select(User).join(SchoolClass.students).where(
            and_(
                SchoolClass.name == class_name,
                User.role == "student",
                User.is_active == True,
            )
        )
        result = await self.db.execute(stmt)
        students = result.scalars().all()

        notifications = []
        for student in students:
            notification = await self.create_notification(
                recipient_id=student.id,
                notification_type=NotificationTypeEnum.SCHEDULE_CHANGE,
                priority=NotificationPriorityEnum.HIGH,
                title="Изменение в расписании",
                message=message,
                related_object_type="schedule",
                related_object_id=str(schedule_id),
                link=f"/schedule?class={class_name}",
            )
            notifications.append(notification)
        return notifications

    async def notify_announcement(
        self,
        recipient_ids: List[UUID],
        title: str,
        content: str,
        announcement_id: UUID,
    ) -> List[Notification]:
        notifications = []
        for recipient_id in recipient_ids:
            notification = await self.create_notification(
                recipient_id=recipient_id,
                notification_type=NotificationTypeEnum.ANNOUNCEMENT,
                priority=NotificationPriorityEnum.NORMAL,
                title=title,
                message=content[:200] + ("..." if len(content) > 200 else ""),
                related_object_type="announcement",
                related_object_id=str(announcement_id),
                link=f"/announcements/{announcement_id}",
            )
            notifications.append(notification)
        return notifications

    async def notify_new_message(
        self,
        recipient_id: UUID,
        sender_name: str,
        subject: str,
        message_id: UUID,
    ) -> Notification:
        return await self.create_notification(
            recipient_id=recipient_id,
            notification_type=NotificationTypeEnum.MESSAGE,
            priority=NotificationPriorityEnum.NORMAL,
            title=f"Новое сообщение от {sender_name}",
            message=subject,
            related_object_type="message",
            related_object_id=str(message_id),
            link=f"/messages/{message_id}",
        )

    # Query methods
    async def get_user_notifications(
        self,
        user_id: UUID,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> List[NotificationResponse]:
        return await self.repo.get_user_notifications(user_id, unread_only, limit, offset)

    async def get_unread_count(self, user_id: UUID) -> int:
        return await self.repo.get_unread_count(user_id)

    async def mark_as_read(self, notification_id: UUID, user_id: UUID) -> bool:
        notification = await self.repo.get_by_id(notification_id)
        if not notification or notification.recipient_id != user_id:
            return False
        notification.mark_as_read()
        await self.db.commit()
        return True

    async def mark_all_as_read(self, user_id: UUID) -> int:
        count = await self.repo.mark_all_as_read(user_id)
        await self.db.commit()
        return count

    async def delete_notification(self, notification_id: UUID, user_id: UUID) -> bool:
        notification = await self.repo.get_by_id(notification_id)
        if not notification or notification.recipient_id != user_id:
            return False
        await self.db.delete(notification)
        await self.db.commit()
        return True