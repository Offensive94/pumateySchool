from sqlalchemy.orm import Session
from sqlalchemy import select, and_, or_, desc
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import json

from app.models import AuditLog, User


class AuditService:
    """Сервис для работы с аудитом действий"""
    
    @staticmethod
    def log_action(
        db: Session,
        user_id: Optional[int],
        action: str,
        entity_type: str,
        entity_id: Optional[int] = None,
        details: Optional[Dict] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> AuditLog:
        """Создание записи в аудит логе"""
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=json.dumps(details) if details else None,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.add(audit_log)
        db.commit()
        db.refresh(audit_log)
        return audit_log
    
    @staticmethod
    def get_logs(
        db: Session,
        user_id: Optional[int] = None,
        action: Optional[str] = None,
        entity_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditLog]:
        """Получение логов с фильтрацией"""
        query = select(AuditLog)
        
        conditions = []
        if user_id:
            conditions.append(AuditLog.user_id == user_id)
        if action:
            conditions.append(AuditLog.action == action)
        if entity_type:
            conditions.append(AuditLog.entity_type == entity_type)
        if start_date:
            conditions.append(AuditLog.created_at >= start_date)
        if end_date:
            conditions.append(AuditLog.created_at <= end_date)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(desc(AuditLog.created_at)).limit(limit).offset(offset)
        
        result = db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    def get_user_activity(
        db: Session,
        user_id: int,
        days: int = 30
    ) -> List[AuditLog]:
        """Получение активности пользователя за последние N дней"""
        start_date = datetime.utcnow() - timedelta(days=days)
        return AuditService.get_logs(
            db=db,
            user_id=user_id,
            start_date=start_date
        )
    
    @staticmethod
    def get_entity_history(
        db: Session,
        entity_type: str,
        entity_id: int
    ) -> List[AuditLog]:
        """Получение истории изменений конкретной сущности"""
        result = db.execute(
            select(AuditLog).where(
                and_(
                    AuditLog.entity_type == entity_type,
                    AuditLog.entity_id == entity_id
                )
            ).order_by(desc(AuditLog.created_at))
        )
        return result.scalars().all()
    
    @staticmethod
    def log_login(
        db: Session,
        user_id: int,
        ip_address: str,
        user_agent: str,
        success: bool = True
    ):
        """Логирование входа в систему"""
        AuditService.log_action(
            db=db,
            user_id=user_id,
            action="login_success" if success else "login_failed",
            entity_type="auth",
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @staticmethod
    def log_logout(
        db: Session,
        user_id: int,
        ip_address: str,
        user_agent: str
    ):
        """Логирование выхода из системы"""
        AuditService.log_action(
            db=db,
            user_id=user_id,
            action="logout",
            entity_type="auth",
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @staticmethod
    def log_user_created(
        db: Session,
        creator_id: int,
        new_user_id: int,
        new_user_role: str,
        ip_address: str
    ):
        """Логирование создания пользователя"""
        AuditService.log_action(
            db=db,
            user_id=creator_id,
            action="create_user",
            entity_type="user",
            entity_id=new_user_id,
            details={"role": new_user_role},
            ip_address=ip_address
        )
    
    @staticmethod
    def log_user_updated(
        db: Session,
        updater_id: int,
        updated_user_id: int,
        changes: Dict,
        ip_address: str
    ):
        """Логирование обновления пользователя"""
        AuditService.log_action(
            db=db,
            user_id=updater_id,
            action="update_user",
            entity_type="user",
            entity_id=updated_user_id,
            details={"changes": changes},
            ip_address=ip_address
        )
    
    @staticmethod
    def log_user_deleted(
        db: Session,
        deleter_id: int,
        deleted_user_id: int,
        ip_address: str
    ):
        """Логирование удаления пользователя"""
        AuditService.log_action(
            db=db,
            user_id=deleter_id,
            action="delete_user",
            entity_type="user",
            entity_id=deleted_user_id,
            ip_address=ip_address
        )
    
    @staticmethod
    def log_grade_created(
        db: Session,
        teacher_id: int,
        grade_id: int,
        student_id: int,
        subject_id: int,
        grade_value: int,
        ip_address: str
    ):
        """Логирование создания оценки"""
        AuditService.log_action(
            db=db,
            user_id=teacher_id,
            action="create_grade",
            entity_type="grade",
            entity_id=grade_id,
            details={
                "student_id": student_id,
                "subject_id": subject_id,
                "grade": grade_value
            },
            ip_address=ip_address
        )
    
    @staticmethod
    def log_grade_updated(
        db: Session,
        teacher_id: int,
        grade_id: int,
        old_value: int,
        new_value: int,
        ip_address: str
    ):
        """Логирование изменения оценки"""
        AuditService.log_action(
            db=db,
            user_id=teacher_id,
            action="update_grade",
            entity_type="grade",
            entity_id=grade_id,
            details={
                "old_grade": old_value,
                "new_grade": new_value
            },
            ip_address=ip_address
        )
    
    @staticmethod
    def log_grade_deleted(
        db: Session,
        teacher_id: int,
        grade_id: int,
        ip_address: str
    ):
        """Логирование удаления оценки"""
        AuditService.log_action(
            db=db,
            user_id=teacher_id,
            action="delete_grade",
            entity_type="grade",
            entity_id=grade_id,
            ip_address=ip_address
        )
    
    @staticmethod
    def log_sanction_issued(
        db: Session,
        issuer_id: int,
        sanction_id: int,
        student_id: int,
        sanction_type: str,
        ip_address: str
    ):
        """Логирование выдачи санкции"""
        AuditService.log_action(
            db=db,
            user_id=issuer_id,
            action="issue_sanction",
            entity_type="sanction",
            entity_id=sanction_id,
            details={
                "student_id": student_id,
                "sanction_type": sanction_type
            },
            ip_address=ip_address
        )
    
    @staticmethod
    def log_schedule_updated(
        db: Session,
        updater_id: int,
        schedule_id: int,
        action_type: str,
        ip_address: str
    ):
        """Логирование изменения расписания"""
        AuditService.log_action(
            db=db,
            user_id=updater_id,
            action=f"schedule_{action_type}",
            entity_type="schedule",
            entity_id=schedule_id,
            ip_address=ip_address
        )
