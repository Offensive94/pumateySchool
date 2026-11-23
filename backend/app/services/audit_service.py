"""
Audit Service - Centralized logging for all important actions.
"""

from datetime import datetime, timezone
from uuid import UUID
from typing import Optional, Dict, Any, List
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, AuditActionEnum, User
from app.schemas import AuditLogResponse


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log_action(
        self,
        action: AuditActionEnum,
        user_id: Optional[UUID] = None,
        model_name: Optional[str] = None,
        object_id: Optional[str] = None,
        description: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        changes: Optional[Dict[str, Any]] = None,
    ) -> AuditLog:
        """Log a generic action."""
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            model_name=model_name,
            object_id=object_id,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent,
            changes=changes,
        )
        self.db.add(audit_log)
        await self.db.flush()
        return audit_log

    # User actions
    async def log_user_created(
        self,
        creator_id: UUID,
        new_user_id: UUID,
        new_user_role: str,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.CREATE,
            user_id=creator_id,
            model_name="User",
            object_id=str(new_user_id),
            description=f"Created user with role {new_user_role}",
            ip_address=ip_address,
            changes={"role": new_user_role},
        )

    async def log_user_updated(
        self,
        updater_id: UUID,
        updated_user_id: UUID,
        changes: Dict[str, Any],
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.UPDATE,
            user_id=updater_id,
            model_name="User",
            object_id=str(updated_user_id),
            description="Updated user profile",
            ip_address=ip_address,
            changes=changes,
        )

    async def log_user_deleted(
        self,
        deleter_id: UUID,
        deleted_user_id: UUID,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.DELETE,
            user_id=deleter_id,
            model_name="User",
            object_id=str(deleted_user_id),
            description="Deleted user",
            ip_address=ip_address,
        )

    async def log_password_change(self, user_id: UUID, ip_address: Optional[str] = None) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.UPDATE,
            user_id=user_id,
            model_name="User",
            object_id=str(user_id),
            description="Changed password",
            ip_address=ip_address,
        )

    async def log_password_reset(self, user_id: UUID, ip_address: Optional[str] = None) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.UPDATE,
            user_id=user_id,
            model_name="User",
            object_id=str(user_id),
            description="Password reset via token",
            ip_address=ip_address,
        )

    # Auth actions
    async def log_login(
        self,
        user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.LOGIN,
            user_id=user_id,
            model_name="Auth",
            description="User logged in",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    async def log_logout(
        self,
        user_id: UUID,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.LOGOUT,
            user_id=user_id,
            model_name="Auth",
            description="User logged out",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    async def log_failed_login(
        self,
        username: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.LOGIN,
            user_id=None,
            model_name="Auth",
            description=f"Failed login attempt for {username}",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    # Grade actions
    async def log_grade_created(
        self,
        teacher_id: UUID,
        grade_id: UUID,
        student_id: UUID,
        subject_id: UUID,
        grade_value: int,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.CREATE,
            user_id=teacher_id,
            model_name="Grade",
            object_id=str(grade_id),
            description=f"Created grade {grade_value} for student {student_id} in subject {subject_id}",
            ip_address=ip_address,
            changes={"student_id": str(student_id), "subject_id": str(subject_id), "grade_value": grade_value},
        )

    async def log_grade_updated(
        self,
        teacher_id: UUID,
        grade_id: UUID,
        old_value: int,
        new_value: int,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.UPDATE,
            user_id=teacher_id,
            model_name="Grade",
            object_id=str(grade_id),
            description=f"Updated grade from {old_value} to {new_value}",
            ip_address=ip_address,
            changes={"old_value": old_value, "new_value": new_value},
        )

    async def log_grade_deleted(
        self,
        teacher_id: UUID,
        grade_id: UUID,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.DELETE,
            user_id=teacher_id,
            model_name="Grade",
            object_id=str(grade_id),
            description="Deleted grade",
            ip_address=ip_address,
        )

    # Homework actions
    async def log_homework_created(
        self,
        teacher_id: UUID,
        homework_id: UUID,
        subject_id: UUID,
        class_ids: List[UUID],
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.CREATE,
            user_id=teacher_id,
            model_name="Homework",
            object_id=str(homework_id),
            description=f"Created homework for subject {subject_id} for classes {class_ids}",
            ip_address=ip_address,
            changes={"subject_id": str(subject_id), "class_ids": [str(c) for c in class_ids]},
        )

    async def log_homework_submitted(
        self,
        student_id: UUID,
        homework_id: UUID,
        is_late: bool,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.CREATE,
            user_id=student_id,
            model_name="HomeworkSubmission",
            object_id=str(homework_id),
            description=f"Submitted homework {'(late)' if is_late else ''}",
            ip_address=ip_address,
            changes={"homework_id": str(homework_id), "is_late": is_late},
        )

    # Sanction actions
    async def log_sanction_issued(
        self,
        issuer_id: UUID,
        sanction_id: UUID,
        student_id: UUID,
        sanction_type: str,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.CREATE,
            user_id=issuer_id,
            model_name="Sanction",
            object_id=str(sanction_id),
            description=f"Issued sanction {sanction_type} to student {student_id}",
            ip_address=ip_address,
            changes={"student_id": str(student_id), "sanction_type": sanction_type},
        )

    async def log_sanction_resolved(
        self,
        resolver_id: UUID,
        sanction_id: UUID,
        student_id: UUID,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.UPDATE,
            user_id=resolver_id,
            model_name="Sanction",
            object_id=str(sanction_id),
            description=f"Resolved sanction for student {student_id}",
            ip_address=ip_address,
            changes={"student_id": str(student_id)},
        )

    # Schedule actions
    async def log_schedule_updated(
        self,
        updater_id: UUID,
        schedule_id: UUID,
        action_type: str,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        return await self.log_action(
            action=AuditActionEnum.UPDATE,
            user_id=updater_id,
            model_name="Schedule",
            object_id=str(schedule_id),
            description=f"Schedule {action_type}",
            ip_address=ip_address,
            changes={"action_type": action_type},
        )

    # Query methods
    async def get_user_activity(
        self,
        user_id: UUID,
        days: int = 30,
        limit: int = 100,
    ) -> List[AuditLogResponse]:
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        stmt = (
            select(AuditLog)
            .where(AuditLog.user_id == user_id, AuditLog.timestamp >= cutoff)
            .order_by(desc(AuditLog.timestamp))
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        logs = result.scalars().all()
        return [AuditLogResponse.model_validate(log) for log in logs]

    async def get_entity_history(
        self,
        model_name: str,
        object_id: str,
        limit: int = 50,
    ) -> List[AuditLogResponse]:
        stmt = (
            select(AuditLog)
            .where(AuditLog.model_name == model_name, AuditLog.object_id == object_id)
            .order_by(desc(AuditLog.timestamp))
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        logs = result.scalars().all()
        return [AuditLogResponse.model_validate(log) for log in logs]

    async def get_recent_actions(
        self,
        limit: int = 50,
        action: Optional[AuditActionEnum] = None,
    ) -> List[AuditLogResponse]:
        stmt = select(AuditLog).order_by(desc(AuditLog.timestamp)).limit(limit)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        result = await self.db.execute(stmt)
        logs = result.scalars().all()
        return [AuditLogResponse.model_validate(log) for log in logs]