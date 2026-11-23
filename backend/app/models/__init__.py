"""
Pumatey School - SQLAlchemy Models
All models use UUID primary keys and UTC timestamps.
"""

import enum
from datetime import datetime, date, time
from decimal import Decimal
from typing import Optional, List, TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    Enum as SQLEnum,
    Float,
    Date,
    Time,
    JSON,
    Index,
    UniqueConstraint,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import relationship, declared_attr, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.database import Base

if TYPE_CHECKING:
    from app.models import (
        User,
        TeacherProfile,
        StudentProfile,
        ParentProfile,
        SchoolClass,
        Subject,
        TeacherSubject,
        StudentClass,
        Grade,
        SubjectSection,
        SubjectTopic,
        SectionFinalGrade,
        Homework,
        HomeworkSubmission,
        Attendance,
        Sanction,
        Schedule,
        ScheduleEntry,
        ScheduleChange,
        Bell,
        ScheduleTemplate,
        Notification,
        Announcement,
        Message,
        NotificationSettings,
        AuditLog,
    )


class RoleEnum(str, enum.Enum):
    """User roles in the system."""
    DIRECTOR = "director"
    DEPUTY_DIRECTOR = "deputy_director"
    HEAD_TEACHER = "head_teacher"
    ACCOUNTANT = "accountant"
    TEACHER = "teacher"
    STUDENT = "student"
    PARENT = "parent"


class GenderEnum(str, enum.Enum):
    MALE = "M"
    FEMALE = "F"


class SanctionTypeEnum(str, enum.Enum):
    WARNING = "warning"
    REPRIMAND = "reprimand"
    SEVERE_REPRIMAND = "severe_reprimand"
    TEMPORARY_BAN = "temporary_ban"
    ACCESS_RESTRICTION = "access_restriction"
    BEHAVIOR_POINTS = "behavior_points"
    SUSPENSION = "suspension"
    OTHER = "other"


class GradeTypeEnum(str, enum.Enum):
    HOMEWORK = "homework"
    CLASSWORK = "classwork"
    TEST = "test"
    QUIZ = "quiz"
    EXAM = "exam"
    PROJECT = "project"
    ORAL = "oral"
    PRACTICAL = "practical"
    CONTOUR_MAP = "contour_map"
    VERIFICATION = "verification"
    DICTATION = "dictation"
    ESSAY = "essay"
    PRESENTATION = "presentation"
    LAB_WORK = "lab_work"
    OTHER = "other"


class GradeValueEnum(int, enum.Enum):
    UNSATISFACTORY_1 = 1
    UNSATISFACTORY_2 = 2
    SATISFACTORY = 3
    GOOD = 4
    EXCELLENT = 5


class AttendanceStatusEnum(str, enum.Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EXCUSED = "excused"
    SICK = "sick"


class ScheduleChangeTypeEnum(str, enum.Enum):
    SUBSTITUTION = "substitution"
    CANCELLATION = "cancellation"
    ROOM_CHANGE = "room_change"
    TIME_CHANGE = "time_change"
    OTHER = "other"


class NotificationTypeEnum(str, enum.Enum):
    GRADE = "grade"
    HOMEWORK = "homework"
    HOMEWORK_DUE = "homework_due"
    HOMEWORK_GRADED = "homework_graded"
    ATTENDANCE = "attendance"
    SCHEDULE_CHANGE = "schedule_change"
    ANNOUNCEMENT = "announcement"
    SANCTION = "sanction"
    MESSAGE = "message"
    SYSTEM = "system"


class NotificationPriorityEnum(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class AnnouncementAudienceEnum(str, enum.Enum):
    ALL = "all"
    STUDENTS = "students"
    TEACHERS = "teachers"
    PARENTS = "parents"
    STAFF = "staff"
    SPECIFIC_CLASS = "specific_class"
    SPECIFIC_GRADE = "specific_grade"


class HomeworkStatusEnum(str, enum.Enum):
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    GRADED = "graded"
    OVERDUE = "overdue"


class HomeworkSubmissionStatusEnum(str, enum.Enum):
    NOT_SUBMITTED = "not_submitted"
    SUBMITTED = "submitted"
    GRADED = "graded"
    RETURNED = "returned"


class MessageStatusEnum(str, enum.Enum):
    UNREAD = "unread"
    READ = "read"
    ARCHIVED = "archived"


class AuditActionEnum(str, enum.Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    VIEW = "view"
    EXPORT = "export"
    IMPORT = "import"
    BULK_CREATE = "bulk_create"
    BULK_UPDATE = "bulk_update"
    BULK_DELETE = "bulk_delete"


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDMixin:
    """Mixin for UUID primary key."""
    id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
        nullable=False,
    )


class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[Optional[str]] = mapped_column(String(150), unique=True, index=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # Personal info
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    middle_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    gender: Mapped[Optional[GenderEnum]] = mapped_column(SQLEnum(GenderEnum), nullable=True)

    # Contact
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Role & status
    role: Mapped[RoleEnum] = mapped_column(
        SQLEnum(RoleEnum),
        default=RoleEnum.STUDENT,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_staff: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Avatar
    avatar_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Bio
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Timestamps
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    # Relationships
    teacher_profile: Mapped[Optional["TeacherProfile"]] = relationship(
        "TeacherProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    student_profile: Mapped[Optional["StudentProfile"]] = relationship(
        "StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    parent_profile: Mapped[Optional["ParentProfile"]] = relationship(
        "ParentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    # Teacher relationships
    teaching_subjects: Mapped[List["TeacherSubject"]] = relationship(
        "TeacherSubject", back_populates="teacher", foreign_keys="TeacherSubject.teacher_id"
    )
    given_grades: Mapped[List["Grade"]] = relationship(
        "Grade", back_populates="teacher", foreign_keys="Grade.teacher_id"
    )
    created_homeworks: Mapped[List["Homework"]] = relationship(
        "Homework", back_populates="teacher", foreign_keys="Homework.teacher_id"
    )
    marked_attendance: Mapped[List["Attendance"]] = relationship(
        "Attendance", back_populates="teacher", foreign_keys="Attendance.teacher_id"
    )
    teaching_schedules: Mapped[List["Schedule"]] = relationship(
        "Schedule", back_populates="teacher", foreign_keys="Schedule.teacher_id"
    )
    issued_sanctions: Mapped[List["Sanction"]] = relationship(
        "Sanction", back_populates="issued_by_user", foreign_keys="Sanction.issued_by"
    )
    revoked_sanctions: Mapped[List["Sanction"]] = relationship(
        "Sanction", back_populates="revoked_by_user", foreign_keys="Sanction.revoked_by"
    )
    managed_classes: Mapped[List["SchoolClass"]] = relationship(
        "SchoolClass", back_populates="class_teacher", foreign_keys="SchoolClass.class_teacher_id"
    )
    created_schedule_changes: Mapped[List["ScheduleChange"]] = relationship(
        "ScheduleChange", back_populates="created_by_user", foreign_keys="ScheduleChange.created_by"
    )
    created_schedule_templates: Mapped[List["ScheduleTemplate"]] = relationship(
        "ScheduleTemplate", back_populates="created_by_user", foreign_keys="ScheduleTemplate.created_by"
    )
    sent_notifications: Mapped[List["Notification"]] = relationship(
        "Notification", back_populates="sender", foreign_keys="Notification.sender_id"
    )
    authored_announcements: Mapped[List["Announcement"]] = relationship(
        "Announcement", back_populates="author", foreign_keys="Announcement.author_id"
    )
    sent_messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="sender", foreign_keys="Message.sender_id"
    )
    received_messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="recipient", foreign_keys="Message.recipient_id"
    )

    # Student relationships
    grades_received: Mapped[List["Grade"]] = relationship(
        "Grade", back_populates="student", foreign_keys="Grade.student_id"
    )
    homework_submissions: Mapped[List["HomeworkSubmission"]] = relationship(
        "HomeworkSubmission", back_populates="student"
    )
    attendance_records: Mapped[List["Attendance"]] = relationship(
        "Attendance", back_populates="student", foreign_keys="Attendance.student_id"
    )
    sanctions_received: Mapped[List["Sanction"]] = relationship(
        "Sanction", back_populates="student", foreign_keys="Sanction.student_id"
    )
    student_classes: Mapped[List["StudentClass"]] = relationship(
        "StudentClass", back_populates="student"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        "Notification", back_populates="recipient", foreign_keys="Notification.recipient_id"
    )
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog", back_populates="user"
    )
    notification_settings: Mapped[Optional["NotificationSettings"]] = relationship(
        "NotificationSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    children: Mapped[List["User"]] = relationship(
        "User",
        secondary="parent_profiles",
        primaryjoin="User.id==ParentProfile.user_id",
        secondaryjoin="User.id==ParentProfile.children_id",
        backref="parents",
    )

    __table_args__ = (
        Index("ix_users_role_active", "role", "is_active"),
        Index("ix_users_email_active", "email", "is_active"),
        CheckConstraint("length(username) >= 3", name="ck_username_min_length"),
    )

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"

    @property
    def full_name(self) -> str:
        if self.middle_name:
            return f"{self.last_name} {self.first_name} {self.middle_name}"
        return f"{self.last_name} {self.first_name}"

    @property
    def short_name(self) -> str:
        return self.first_name

    def is_admin(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
        )

    def is_teacher_role(self) -> bool:
        return self.role == RoleEnum.TEACHER or self.is_admin()

    def is_student_role(self) -> bool:
        return self.role == RoleEnum.STUDENT

    def is_parent_role(self) -> bool:
        return self.role == RoleEnum.PARENT

    def can_manage_users(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
        )

    def can_manage_grades(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
            RoleEnum.TEACHER,
        )

    def can_manage_subjects(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
        )

    def can_view_all_grades(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
        )

    def can_manage_schedule(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
        )

    def can_issue_sanctions(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
            RoleEnum.TEACHER,
        )

    def can_resolve_sanctions(self) -> bool:
        return self.role in (
            RoleEnum.DIRECTOR,
            RoleEnum.DEPUTY_DIRECTOR,
            RoleEnum.HEAD_TEACHER,
        )

    def can_delete_sanctions(self) -> bool:
        return self.role == RoleEnum.DIRECTOR


class TeacherProfile(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "teacher_profiles"

    user_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    employee_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    hire_date: Mapped[date] = mapped_column(Date, nullable=False)
    specialization: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    education: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    office_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    work_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="teacher_profile")

    def __repr__(self) -> str:
        return f"<TeacherProfile {self.employee_id}>"


class StudentProfile(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "student_profiles"

    user_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    student_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    enrollment_date: Mapped[date] = mapped_column(Date, nullable=False)

    # Medical
    blood_type: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    allergies: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    medical_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Emergency contacts
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    emergency_contact_relation: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="student_profile")

    def __repr__(self) -> str:
        return f"<StudentProfile {self.student_id}>"


class ParentProfile(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "parent_profiles"

    user_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    occupation: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    workplace: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    # Many-to-many with children (students)
    children: Mapped[List["User"]] = relationship(
        "User",
        secondary="parent_children",
        backref="parent_profiles",
    )

    user: Mapped["User"] = relationship("User", back_populates="parent_profile")

    def __repr__(self) -> str:
        return f"<ParentProfile user_id={self.user_id}>"


# Association table for ParentProfile <-> User (children)
class ParentChildren(Base):
    __tablename__ = "parent_children"

    parent_profile_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("parent_profiles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    children_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )


class SchoolClass(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "school_classes"

    grade_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    letter: Mapped[str] = mapped_column(String(5), nullable=False)
    academic_year: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    class_teacher_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    room_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    max_students: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    class_teacher: Mapped[Optional["User"]] = relationship(
        "User", back_populates="managed_classes", foreign_keys=[class_teacher_id]
    )
    students: Mapped[List["StudentClass"]] = relationship(
        "StudentClass", back_populates="school_class"
    )
    subject_teachers: Mapped[List["TeacherSubject"]] = relationship(
        "TeacherSubject", back_populates="classes", secondary="teacher_subject_classes"
    )
    homeworks: Mapped[List["Homework"]] = relationship(
        "Homework", back_populates="classes", secondary="homework_classes"
    )
    schedules: Mapped[List["Schedule"]] = relationship(
        "Schedule", back_populates="school_class"
    )
    subject_sections: Mapped[List["SubjectSection"]] = relationship(
        "SubjectSection", back_populates="school_class"
    )
    announcements: Mapped[List["Announcement"]] = relationship(
        "Announcement", back_populates="specific_classes", secondary="announcement_classes"
    )

    __table_args__ = (
        UniqueConstraint("grade_number", "letter", "academic_year", name="uq_class_year"),
        Index("ix_school_classes_grade_letter", "grade_number", "letter"),
    )

    def __repr__(self) -> str:
        return f"<SchoolClass {self.grade_number}{self.letter} ({self.academic_year})>"

    @property
    def name(self) -> str:
        return f"{self.grade_number}{self.letter}"


class Subject(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "subjects"

    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    grade_levels: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # e.g., "1-4,5-9,10-11"
    hours_per_week: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    teachers: Mapped[List["TeacherSubject"]] = relationship(
        "TeacherSubject", back_populates="subject"
    )
    grades: Mapped[List["Grade"]] = relationship("Grade", back_populates="subject")
    homeworks: Mapped[List["Homework"]] = relationship("Homework", back_populates="subject")
    schedules: Mapped[List["Schedule"]] = relationship("Schedule", back_populates="subject")
    attendance_records: Mapped[List["Attendance"]] = relationship(
        "Attendance", back_populates="subject"
    )
    sections: Mapped[List["SubjectSection"]] = relationship(
        "SubjectSection", back_populates="subject"
    )

    def __repr__(self) -> str:
        return f"<Subject {self.code}: {self.name}>"


class TeacherSubject(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "teacher_subjects"

    teacher_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    teacher: Mapped["User"] = relationship(
        "User", back_populates="teaching_subjects", foreign_keys=[teacher_id]
    )
    subject: Mapped["Subject"] = relationship("Subject", back_populates="teachers")
    classes: Mapped[List["SchoolClass"]] = relationship(
        "SchoolClass",
        secondary="teacher_subject_classes",
        back_populates="subject_teachers",
    )

    __table_args__ = (
        UniqueConstraint("teacher_id", "subject_id", name="uq_teacher_subject"),
        Index("ix_teacher_subjects_active", "teacher_id", "is_active"),
        Index("ix_teacher_subjects_subject_active", "subject_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<TeacherSubject teacher={self.teacher_id} subject={self.subject_id}>"


# Association table for TeacherSubject <-> SchoolClass
class TeacherSubjectClasses(Base):
    __tablename__ = "teacher_subject_classes"

    teacher_subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("teacher_subjects.id", ondelete="CASCADE"),
        primary_key=True,
    )
    school_class_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("school_classes.id", ondelete="CASCADE"),
        primary_key=True,
    )


class StudentClass(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "student_classes"

    student_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    school_class_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("school_classes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    enrollment_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    graduation_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    student: Mapped["User"] = relationship("User", back_populates="student_classes")
    school_class: Mapped["SchoolClass"] = relationship("SchoolClass", back_populates="students")

    __table_args__ = (
        UniqueConstraint("student_id", "school_class_id", "is_active", name="uq_student_class_active"),
        Index("ix_student_classes_student_active", "student_id", "is_active"),
        Index("ix_student_classes_class_active", "school_class_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<StudentClass student={self.student_id} class={self.school_class_id}>"


class Grade(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "grades"

    student_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    teacher_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )

    grade_value: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    grade_type: Mapped[GradeTypeEnum] = mapped_column(
        SQLEnum(GradeTypeEnum),
        default=GradeTypeEnum.CLASSWORK,
        nullable=False,
    )

    topic: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    topic_link_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subject_topics.id", ondelete="SET NULL"),
        nullable=True,
    )
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    grade_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False, index=True)
    weight: Mapped[Decimal] = mapped_column(Float, default=1.0, nullable=False)  # Weight for average calculation

    student: Mapped["User"] = relationship("User", back_populates="grades_received", foreign_keys=[student_id])
    teacher: Mapped["User"] = relationship("User", back_populates="given_grades", foreign_keys=[teacher_id])
    subject: Mapped["Subject"] = relationship("Subject", back_populates="grades")
    topic_link: Mapped[Optional["SubjectTopic"]] = relationship("SubjectTopic", back_populates="grades")
    homework_submission: Mapped[Optional["HomeworkSubmission"]] = relationship(
        "HomeworkSubmission", back_populates="grade", uselist=False
    )

    __table_args__ = (
        Index("ix_grades_student_subject_date", "student_id", "subject_id", "grade_date"),
        Index("ix_grades_teacher_date", "teacher_id", "grade_date"),
        CheckConstraint("grade_value >= 1 AND grade_value <= 5", name="ck_grade_value_range"),
        CheckConstraint("weight > 0 AND weight <= 10", name="ck_grade_weight_range"),
    )

    def __repr__(self) -> str:
        return f"<Grade {self.grade_value} student={self.student_id} subject={self.subject_id}>"


class SubjectSection(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "subject_sections"

    subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    school_class_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("school_classes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    final_grade_auto: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    subject: Mapped["Subject"] = relationship("Subject", back_populates="sections")
    school_class: Mapped["SchoolClass"] = relationship("SchoolClass", back_populates="subject_sections")
    topics: Mapped[List["SubjectTopic"]] = relationship(
        "SubjectTopic", back_populates="section", cascade="all, delete-orphan"
    )
    final_grades: Mapped[List["SectionFinalGrade"]] = relationship(
        "SectionFinalGrade", back_populates="section"
    )

    __table_args__ = (
        UniqueConstraint("subject_id", "school_class_id", "name", name="uq_section_name"),
        Index("ix_subject_sections_subject_class_active", "subject_id", "school_class_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<SubjectSection {self.subject_id} - {self.school_class_id} - {self.name}>"


class SubjectTopic(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "subject_topics"

    section_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subject_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    control_type: Mapped[GradeTypeEnum] = mapped_column(
        SQLEnum(GradeTypeEnum),
        default=GradeTypeEnum.CLASSWORK,
        nullable=False,
    )
    order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    topic_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    section: Mapped["SubjectSection"] = relationship("SubjectSection", back_populates="topics")
    grades: Mapped[List["Grade"]] = relationship("Grade", back_populates="topic_link")

    __table_args__ = (
        Index("ix_subject_topics_section_active", "section_id", "is_active"),
        Index("ix_subject_topics_order", "section_id", "order"),
    )

    def __repr__(self) -> str:
        return f"<SubjectTopic {self.name} (section={self.section_id})>"


class SectionFinalGrade(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "section_final_grades"

    section_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subject_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    grade_value: Mapped[int] = mapped_column(Integer, nullable=False)
    is_manual: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    section: Mapped["SubjectSection"] = relationship("SubjectSection", back_populates="final_grades")
    student: Mapped["User"] = relationship("User")

    __table_args__ = (
        UniqueConstraint("section_id", "student_id", name="uq_section_final_grade"),
        Index("ix_section_final_grades_student", "student_id"),
        CheckConstraint("grade_value >= 1 AND grade_value <= 5", name="ck_section_final_grade_range"),
    )

    def __repr__(self) -> str:
        return f"<SectionFinalGrade section={self.section_id} student={self.student_id} grade={self.grade_value}>"


class Homework(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "homeworks"

    subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    teacher_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    assigned_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    max_grade: Mapped[int] = mapped_column(Integer, default=5, nullable=False)

    status: Mapped[HomeworkStatusEnum] = mapped_column(
        SQLEnum(HomeworkStatusEnum),
        default=HomeworkStatusEnum.ASSIGNED,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    teacher: Mapped["User"] = relationship("User", back_populates="created_homeworks", foreign_keys=[teacher_id])
    subject: Mapped["Subject"] = relationship("Subject", back_populates="homeworks")
    classes: Mapped[List["SchoolClass"]] = relationship(
        "SchoolClass",
        secondary="homework_classes",
        back_populates="homeworks",
    )
    submissions: Mapped[List["HomeworkSubmission"]] = relationship(
        "HomeworkSubmission", back_populates="homework", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_homeworks_teacher_subject", "teacher_id", "subject_id"),
        Index("ix_homeworks_due_date_active", "due_date", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Homework {self.title} (due={self.due_date})>"

    @property
    def is_overdue(self) -> bool:
        return datetime.now(timezone.utc) > self.due_date


class HomeworkSubmission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "homework_submissions"

    homework_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("homeworks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    answer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    status: Mapped[HomeworkSubmissionStatusEnum] = mapped_column(
        SQLEnum(HomeworkSubmissionStatusEnum),
        default=HomeworkSubmissionStatusEnum.NOT_SUBMITTED,
        nullable=False,
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_late: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Grading
    grade_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("grades.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    teacher_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    graded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    homework: Mapped["Homework"] = relationship("Homework", back_populates="submissions")
    student: Mapped["User"] = relationship("User", back_populates="homework_submissions")
    grade: Mapped[Optional["Grade"]] = relationship("Grade", back_populates="homework_submission")

    __table_args__ = (
        UniqueConstraint("homework_id", "student_id", name="uq_homework_submission"),
        Index("ix_homework_submissions_status", "status"),
        Index("ix_homework_submissions_student_homework", "student_id", "homework_id"),
    )

    def __repr__(self) -> str:
        return f"<HomeworkSubmission student={self.student_id} homework={self.homework_id} status={self.status}>"


class Attendance(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "attendance"

    student_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    teacher_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )

    status: Mapped[AttendanceStatusEnum] = mapped_column(
        SQLEnum(AttendanceStatusEnum),
        default=AttendanceStatusEnum.PRESENT,
        nullable=False,
    )
    attendance_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False, index=True)
    lesson_number: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    student: Mapped["User"] = relationship("User", back_populates="attendance_records", foreign_keys=[student_id])
    teacher: Mapped["User"] = relationship("User", back_populates="marked_attendance", foreign_keys=[teacher_id])
    subject: Mapped["Subject"] = relationship("Subject", back_populates="attendance_records")

    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", "attendance_date", "lesson_number", name="uq_attendance"),
        Index("ix_attendance_student_date", "student_id", "attendance_date"),
        Index("ix_attendance_subject_date", "subject_id", "attendance_date"),
    )

    def __repr__(self) -> str:
        return f"<Attendance student={self.student_id} subject={self.subject_id} date={self.attendance_date} status={self.status}>"


class Sanction(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "sanctions"

    student_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    issued_by: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
        index=True,
    )

    sanction_type: Mapped[SanctionTypeEnum] = mapped_column(
        SQLEnum(SanctionTypeEnum),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    behavior_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    # Revocation
    revoked_by: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoke_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    student: Mapped["User"] = relationship("User", back_populates="sanctions_received", foreign_keys=[student_id])
    issued_by_user: Mapped["User"] = relationship("User", back_populates="issued_sanctions", foreign_keys=[issued_by])
    revoked_by_user: Mapped[Optional["User"]] = relationship(
        "User", back_populates="revoked_sanctions", foreign_keys=[revoked_by]
    )

    __table_args__ = (
        Index("ix_sanctions_student_active", "student_id", "is_active"),
        Index("ix_sanctions_issued_by", "issued_by"),
        Index("ix_sanctions_valid_until", "valid_until"),
    )

    def __repr__(self) -> str:
        return f"<Sanction {self.sanction_type} student={self.student_id}>"

    def revoke(self, revoked_by_user_id: str, reason: str = "") -> None:
        self.is_active = False
        self.revoked_by = revoked_by_user_id
        self.revoked_at = datetime.now(timezone.utc)
        self.revoke_reason = reason


class Schedule(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "schedules"

    school_class_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("school_classes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    teacher_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    weekday: Mapped[int] = mapped_column(Integer, nullable=False)  # 1=Monday, 7=Sunday
    lesson_number: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    valid_from: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    valid_until: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    school_class: Mapped["SchoolClass"] = relationship("SchoolClass", back_populates="schedules")
    subject: Mapped["Subject"] = relationship("Subject", back_populates="schedules")
    teacher: Mapped[Optional["User"]] = relationship("User", back_populates="teaching_schedules", foreign_keys=[teacher_id])
    changes: Mapped[List["ScheduleChange"]] = relationship("ScheduleChange", back_populates="schedule", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("school_class_id", "weekday", "lesson_number", "valid_from", name="uq_schedule"),
        Index("ix_schedules_class_weekday", "school_class_id", "weekday"),
        Index("ix_schedules_teacher_weekday", "teacher_id", "weekday"),
        Index("ix_schedules_valid_range", "valid_from", "valid_until"),
    )

    def __repr__(self) -> str:
        return f"<Schedule class={self.school_class_id} weekday={self.weekday} lesson={self.lesson_number}>"

    def is_valid_now(self) -> bool:
        today = date.today()
        if self.valid_until:
            return self.valid_from <= today <= self.valid_until
        return self.valid_from <= today


class ScheduleChange(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "schedule_changes"

    schedule_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("schedules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    change_type: Mapped[ScheduleChangeTypeEnum] = mapped_column(
        SQLEnum(ScheduleChangeTypeEnum),
        nullable=False,
    )
    change_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    substitute_teacher_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    new_room_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    new_start_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    new_end_time: Mapped[Optional[time]] = mapped_column(Time, nullable=True)

    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    schedule: Mapped["Schedule"] = relationship("Schedule", back_populates="changes")
    substitute_teacher: Mapped[Optional["User"]] = relationship("User", foreign_keys=[substitute_teacher_id])
    created_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by])

    __table_args__ = (
        Index("ix_schedule_changes_schedule_date", "schedule_id", "change_date"),
        Index("ix_schedule_changes_date_active", "change_date", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<ScheduleChange schedule={self.schedule_id} date={self.change_date} type={self.change_type}>"


class Bell(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "bells"

    lesson_number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    break_duration: Mapped[int] = mapped_column(Integer, default=10, nullable=False)  # minutes
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        return f"<Bell lesson={self.lesson_number} {self.start_time}-{self.end_time}>"


class ScheduleTemplate(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "schedule_templates"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    grade_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    schedule_data: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_by: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_by_user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[created_by])

    def __repr__(self) -> str:
        return f"<ScheduleTemplate {self.name} (grade={self.grade_number})>"


class Notification(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "notifications"

    recipient_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    notification_type: Mapped[NotificationTypeEnum] = mapped_column(
        SQLEnum(NotificationTypeEnum),
        nullable=False,
    )
    priority: Mapped[NotificationPriorityEnum] = mapped_column(
        SQLEnum(NotificationPriorityEnum),
        default=NotificationPriorityEnum.NORMAL,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    related_object_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    related_object_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    sender_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    recipient: Mapped["User"] = relationship("User", back_populates="notifications", foreign_keys=[recipient_id])
    sender: Mapped[Optional["User"]] = relationship("User", back_populates="sent_notifications", foreign_keys=[sender_id])

    __table_args__ = (
        Index("ix_notifications_recipient_unread_created", "recipient_id", "is_read", "created_at"),
        Index("ix_notifications_type_created", "notification_type", "created_at"),
        Index("ix_notifications_priority_created", "priority", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Notification {self.title} for {self.recipient_id}>"

    def mark_as_read(self) -> None:
        if not self.is_read:
            self.is_read = True
            self.read_at = datetime.now(timezone.utc)

    def mark_as_unread(self) -> None:
        if self.is_read:
            self.is_read = False
            self.read_at = None


class Announcement(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "announcements"

    author_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    target_audience: Mapped[AnnouncementAudienceEnum] = mapped_column(
        SQLEnum(AnnouncementAudienceEnum),
        default=AnnouncementAudienceEnum.ALL,
        nullable=False,
    )
    specific_grade_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    is_important: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    author: Mapped["User"] = relationship("User", back_populates="authored_announcements", foreign_keys=[author_id])
    specific_classes: Mapped[List["SchoolClass"]] = relationship(
        "SchoolClass",
        secondary="announcement_classes",
        back_populates="announcements",
    )

    __table_args__ = (
        Index("ix_announcements_pinned_published", "is_pinned", "published_at"),
        Index("ix_announcements_audience_published", "target_audience", "published_at"),
        Index("ix_announcements_active_published", "is_active", "published_at"),
    )

    def __repr__(self) -> str:
        return f"<Announcement {self.title}>"

    def is_expired(self) -> bool:
        if self.expires_at:
            return datetime.now(timezone.utc) > self.expires_at
        return False

    def is_visible(self) -> bool:
        return self.is_active and not self.is_expired()


class AnnouncementClasses(Base):
    __tablename__ = "announcement_classes"

    announcement_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("announcements.id", ondelete="CASCADE"),
        primary_key=True,
    )
    school_class_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("school_classes.id", ondelete="CASCADE"),
        primary_key=True,
    )


class Message(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "messages"

    sender_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    recipient_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    subject: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    status: Mapped[MessageStatusEnum] = mapped_column(
        SQLEnum(MessageStatusEnum),
        default=MessageStatusEnum.UNREAD,
        nullable=False,
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    deleted_by_sender: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_by_recipient: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    reply_to_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
    )

    sender: Mapped["User"] = relationship("User", back_populates="sent_messages", foreign_keys=[sender_id])
    recipient: Mapped["User"] = relationship("User", back_populates="received_messages", foreign_keys=[recipient_id])
    reply_to: Mapped[Optional["Message"]] = relationship("Message", back_populates="replies", remote_side="Message.id")
    replies: Mapped[List["Message"]] = relationship("Message", back_populates="reply_to")

    __table_args__ = (
        Index("ix_messages_recipient_status_created", "recipient_id", "status", "created_at"),
        Index("ix_messages_sender_created", "sender_id", "created_at"),
        Index("ix_messages_reply_to", "reply_to_id"),
    )

    def __repr__(self) -> str:
        return f"<Message from {self.sender_id} to {self.recipient_id}: {self.subject}>"

    def mark_as_read(self) -> None:
        if self.status == MessageStatusEnum.UNREAD:
            self.status = MessageStatusEnum.READ
            self.read_at = datetime.now(timezone.utc)


class NotificationSettings(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "notification_settings"

    user_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    # In-app notifications
    notify_new_grade: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_new_homework: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_homework_due: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_homework_graded: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_attendance: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_schedule_change: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_announcements: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_sanctions: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_messages: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Email notifications
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_digest: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_digest_frequency: Mapped[str] = mapped_column(String(10), default="daily", nullable=False)  # daily, weekly

    user: Mapped["User"] = relationship("User", back_populates="notification_settings")

    def __repr__(self) -> str:
        return f"<NotificationSettings user={self.user_id}>"


class AuditLog(UUIDMixin, Base):
    __tablename__ = "audit_logs"

    user_id: Mapped[Optional[str]] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    action: Mapped[AuditActionEnum] = mapped_column(
        SQLEnum(AuditActionEnum),
        nullable=False,
    )
    model_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    object_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    ip_address: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changes: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_audit_logs_user_timestamp", "user_id", "timestamp"),
        Index("ix_audit_logs_action_timestamp", "action", "timestamp"),
        Index("ix_audit_logs_model_object", "model_name", "object_id"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} by {self.user_id} at {self.timestamp}>"


# Association tables
class HomeworkClasses(Base):
    __tablename__ = "homework_classes"

    homework_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("homeworks.id", ondelete="CASCADE"),
        primary_key=True,
    )
    school_class_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=False),
        ForeignKey("school_classes.id", ondelete="CASCADE"),
        primary_key=True,
    )