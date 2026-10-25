from sqlalchemy.orm import Session
from sqlalchemy import select, and_
from datetime import datetime
from typing import Optional, List

from app.models import Notification, User


class NotificationService:
    """Сервис для работы с уведомлениями"""
    
    @staticmethod
    def create_notification(
        db: Session,
        user_id: int,
        title: str,
        message: str,
        notification_type: str
    ) -> Notification:
        """Создание нового уведомления"""
        notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type
        )
        db.add(notification)
        db.commit()
        db.refresh(notification)
        return notification
    
    @staticmethod
    def get_user_notifications(
        db: Session,
        user_id: int,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[Notification]:
        """Получение уведомлений пользователя"""
        query = select(Notification).where(Notification.user_id == user_id)
        
        if unread_only:
            query = query.where(Notification.is_read == False)
        
        query = query.order_by(Notification.created_at.desc()).limit(limit)
        
        result = db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    def mark_as_read(db: Session, notification_id: int, user_id: int) -> bool:
        """Отметить уведомление как прочитанное"""
        result = db.execute(
            select(Notification).where(
                and_(
                    Notification.id == notification_id,
                    Notification.user_id == user_id
                )
            )
        )
        notification = result.scalar_one_or_none()
        
        if notification:
            notification.is_read = True
            notification.read_at = datetime.utcnow()
            db.commit()
            return True
        return False
    
    @staticmethod
    def mark_all_as_read(db: Session, user_id: int) -> int:
        """Отметить все уведомления пользователя как прочитанные"""
        result = db.execute(
            select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.is_read == False
                )
            )
        )
        notifications = result.scalars().all()
        
        count = 0
        for notification in notifications:
            notification.is_read = True
            notification.read_at = datetime.utcnow()
            count += 1
        
        db.commit()
        return count
    
    @staticmethod
    def get_unread_count(db: Session, user_id: int) -> int:
        """Получение количества непрочитанных уведомлений"""
        result = db.execute(
            select(Notification).where(
                and_(
                    Notification.user_id == user_id,
                    Notification.is_read == False
                )
            )
        )
        return len(result.scalars().all())
    
    @staticmethod
    def notify_new_grade(
        db: Session,
        student_id: int,
        subject_name: str,
        grade: int,
        teacher_name: str
    ):
        """Уведомление о новой оценке"""
        NotificationService.create_notification(
            db=db,
            user_id=student_id,
            title="Новая оценка",
            message=f"Вы получили оценку {grade} по предмету {subject_name} от {teacher_name}",
            notification_type="grade"
        )
    
    @staticmethod
    def notify_new_homework(
        db: Session,
        student_ids: List[int],
        subject_name: str,
        homework_title: str,
        deadline: Optional[datetime] = None
    ):
        """Уведомление о новом домашнем задании"""
        deadline_text = f" (срок: {deadline.strftime('%d.%m.%Y %H:%M')})" if deadline else ""
        
        for student_id in student_ids:
            NotificationService.create_notification(
                db=db,
                user_id=student_id,
                title="Новое домашнее задание",
                message=f"Новое задание по предмету {subject_name}: {homework_title}{deadline_text}",
                notification_type="homework"
            )
    
    @staticmethod
    def notify_sanction(
        db: Session,
        student_id: int,
        sanction_type: str,
        reason: str,
        issued_by_name: str
    ):
        """Уведомление о санкции"""
        sanction_names = {
            "warning": "Замечание",
            "reprimand": "Выговор",
            "severe_reprimand": "Строгий выговор",
            "temporary_ban": "Временная блокировка",
            "access_restriction": "Ограничение доступа",
            "behavior_points": "Баллы поведения"
        }
        
        sanction_name = sanction_names.get(sanction_type, sanction_type)
        
        NotificationService.create_notification(
            db=db,
            user_id=student_id,
            title=f"Санкция: {sanction_name}",
            message=f"Вам выдана санкция '{sanction_name}' от {issued_by_name}. Причина: {reason}",
            notification_type="sanction"
        )
    
    @staticmethod
    def notify_schedule_update(
        db: Session,
        class_name: str,
        message: str
    ):
        """Уведомление об изменении расписания"""
        # Получаем всех учеников класса
        result = db.execute(
            select(User).where(
                and_(
                    User.class_name == class_name,
                    User.role == "student"
                )
            )
        )
        students = result.scalars().all()
        
        for student in students:
            NotificationService.create_notification(
                db=db,
                user_id=student.id,
                title="Изменение расписания",
                message=message,
                notification_type="schedule"
            )
