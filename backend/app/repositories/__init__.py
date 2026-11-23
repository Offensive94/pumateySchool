"""
Base Repository and specific repositories.
"""

from typing import TypeVar, Generic, Type, Optional, List, Any
from uuid import UUID
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, db: AsyncSession, model: Type[ModelType]):
        self.db = db
        self.model = model

    async def get_by_id(self, id: UUID) -> Optional[ModelType]:
        stmt = select(self.model).where(self.model.id == id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[dict] = None,
        order_by: Optional[str] = None,
    ) -> List[ModelType]:
        stmt = select(self.model)
        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    stmt = stmt.where(getattr(self.model, key) == value)
        if order_by and hasattr(self.model, order_by):
            stmt = stmt.order_by(getattr(self.model, order_by))
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def count(self, filters: Optional[dict] = None) -> int:
        stmt = select(func.count(self.model.id))
        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    stmt = stmt.where(getattr(self.model, key) == value)
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def create(self, obj: ModelType) -> ModelType:
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def update(self, obj: ModelType) -> ModelType:
        await self.db.flush()
        return obj

    async def delete(self, id: UUID) -> bool:
        obj = await self.get_by_id(id)
        if not obj:
            return False
        await self.db.delete(obj)
        await self.db.flush()
        return True

    async def soft_delete(self, id: UUID) -> bool:
        obj = await self.get_by_id(id)
        if not obj or not hasattr(obj, "deleted_at"):
            return False
        obj.deleted_at = datetime.now(timezone.utc)
        await self.db.flush()
        return True


# Import datetime here to avoid circular import
from datetime import datetime, timezone


class UserRepository(BaseRepository["User"]):
    def __init__(self, db: AsyncSession):
        from app.models import User
        super().__init__(db, User)

    async def get_by_email(self, email: str) -> Optional["User"]:
        stmt = select(self.model).where(self.model.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional["User"]:
        stmt = select(self.model).where(self.model.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email_or_username(self, identifier: str) -> Optional["User"]:
        stmt = select(self.model).where(
            (self.model.email == identifier) | (self.model.username == identifier)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_role(self, role: str, skip: int = 0, limit: int = 100) -> List["User"]:
        stmt = select(self.model).where(self.model.role == role).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def search(
        self,
        query: str,
        role: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List["User"]:
        stmt = select(self.model).where(
            self.model.email.ilike(f"%{query}%") |
            self.model.username.ilike(f"%{query}%") |
            self.model.first_name.ilike(f"%{query}%") |
            self.model.last_name.ilike(f"%{query}%")
        )
        if role:
            stmt = stmt.where(self.model.role == role)
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()


class NotificationRepository(BaseRepository["Notification"]):
    def __init__(self, db: AsyncSession):
        from app.models import Notification
        super().__init__(db, Notification)

    async def get_user_notifications(
        self,
        user_id: UUID,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0,
    ) -> List["Notification"]:
        stmt = select(self.model).where(self.model.recipient_id == user_id)
        if unread_only:
            stmt = stmt.where(self.model.is_read == False)
        stmt = stmt.order_by(self.model.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_unread_count(self, user_id: UUID) -> int:
        stmt = select(func.count(self.model.id)).where(
            self.model.recipient_id == user_id,
            self.model.is_read == False,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def mark_all_as_read(self, user_id: UUID) -> int:
        stmt = select(self.model).where(
            self.model.recipient_id == user_id,
            self.model.is_read == False,
        )
        result = await self.db.execute(stmt)
        notifications = result.scalars().all()
        count = 0
        for n in notifications:
            n.mark_as_read()
            count += 1
        return count


class GradeRepository(BaseRepository["Grade"]):
    def __init__(self, db: AsyncSession):
        from app.models import Grade
        super().__init__(db, Grade)

    async def get_student_grades(
        self,
        student_id: UUID,
        subject_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List["Grade"]:
        stmt = select(self.model).where(self.model.student_id == student_id)
        if subject_id:
            stmt = stmt.where(self.model.subject_id == subject_id)
        stmt = stmt.order_by(self.model.grade_date.desc(), self.model.created_at.desc())
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_teacher_grades(
        self,
        teacher_id: UUID,
        subject_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List["Grade"]:
        stmt = select(self.model).where(self.model.teacher_id == teacher_id)
        if subject_id:
            stmt = stmt.where(self.model.subject_id == subject_id)
        stmt = stmt.order_by(self.model.grade_date.desc(), self.model.created_at.desc())
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_average_grade(self, student_id: UUID, subject_id: Optional[UUID] = None) -> Optional[float]:
        stmt = select(func.avg(self.model.grade_value)).where(self.model.student_id == student_id)
        if subject_id:
            stmt = stmt.where(self.model.subject_id == subject_id)
        result = await self.db.execute(stmt)
        return result.scalar()


class HomeworkRepository(BaseRepository["Homework"]):
    def __init__(self, db: AsyncSession):
        from app.models import Homework
        super().__init__(db, Homework)

    async def get_student_homework(
        self,
        student_id: UUID,
        class_name: str,
        skip: int = 0,
        limit: int = 100,
    ) -> List["Homework"]:
        from app.models import SchoolClass, HomeworkClasses
        stmt = (
            select(self.model)
            .join(HomeworkClasses, HomeworkClasses.homework_id == self.model.id)
            .join(SchoolClass, SchoolClass.id == HomeworkClasses.school_class_id)
            .where(SchoolClass.name == class_name, self.model.is_active == True)
            .order_by(self.model.due_date.asc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_teacher_homework(
        self,
        teacher_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> List["Homework"]:
        stmt = select(self.model).where(self.model.teacher_id == teacher_id).order_by(self.model.created_at.desc())
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()


class SanctionRepository(BaseRepository["Sanction"]):
    def __init__(self, db: AsyncSession):
        from app.models import Sanction
        super().__init__(db, Sanction)

    async def get_student_sanctions(
        self,
        student_id: UUID,
        active_only: bool = True,
        skip: int = 0,
        limit: int = 100,
    ) -> List["Sanction"]:
        stmt = select(self.model).where(self.model.student_id == student_id)
        if active_only:
            stmt = stmt.where(self.model.is_active == True)
        stmt = stmt.order_by(self.model.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def get_active_sanctions_count(self, student_id: UUID) -> int:
        stmt = select(func.count(self.model.id)).where(
            self.model.student_id == student_id,
            self.model.is_active == True,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one()