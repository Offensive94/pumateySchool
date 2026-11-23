"""
Pydantic Schemas for Request/Response validation.
"""

from datetime import datetime, date, time
from decimal import Decimal
from typing import Optional, List, Any, Dict
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing_extensions import Annotated

from app.models import (
    RoleEnum,
    GenderEnum,
    SanctionTypeEnum,
    GradeTypeEnum,
    AttendanceStatusEnum,
    ScheduleChangeTypeEnum,
    NotificationTypeEnum,
    NotificationPriorityEnum,
    AnnouncementAudienceEnum,
    HomeworkStatusEnum,
    HomeworkSubmissionStatusEnum,
    MessageStatusEnum,
    AuditActionEnum,
)


# ==================== BASE SCHEMAS ====================

class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class IDSchema(BaseSchema):
    id: UUID


class TimestampSchema(BaseSchema):
    created_at: datetime
    updated_at: datetime


# ==================== USER SCHEMAS ====================

class UserBase(BaseSchema):
    email: EmailStr
    username: Optional[str] = Field(None, min_length=3, max_length=150)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    date_of_birth: Optional[date] = None
    gender: Optional[GenderEnum] = None
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    bio: Optional[str] = Field(None, max_length=500)


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)
    role: RoleEnum = RoleEnum.STUDENT
    is_active: bool = True
    is_verified: bool = False


class UserUpdate(BaseSchema):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=150)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    middle_name: Optional[str] = Field(None, max_length=100)
    date_of_birth: Optional[date] = None
    gender: Optional[GenderEnum] = None
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    bio: Optional[str] = Field(None, max_length=500)
    role: Optional[RoleEnum] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None


class UserResponse(UserBase, IDSchema, TimestampSchema):
    role: RoleEnum
    is_active: bool
    is_staff: bool
    is_superuser: bool
    is_verified: bool
    avatar_path: Optional[str] = None
    last_login: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    @property
    def full_name(self) -> str:
        if self.middle_name:
            return f"{self.last_name} {self.first_name} {self.middle_name}"
        return f"{self.last_name} {self.first_name}"


class UserListResponse(BaseSchema):
    users: List[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class UserPasswordChange(BaseSchema):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Passwords do not match")
        return v


class UserPasswordReset(BaseSchema):
    email: EmailStr


class UserPasswordResetConfirm(BaseSchema):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Passwords do not match")
        return v


# ==================== AUTH SCHEMAS ====================

class TokenBase(BaseSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class TokenResponse(TokenBase):
    user: UserResponse


class LoginRequest(BaseSchema):
    username: str = Field(..., description="Email or username")
    password: str
    remember_me: bool = False


class RefreshTokenRequest(BaseSchema):
    refresh_token: str


# ==================== PROFILE SCHEMAS ====================

class TeacherProfileBase(BaseSchema):
    employee_id: str = Field(..., min_length=1, max_length=50)
    hire_date: date
    specialization: Optional[str] = Field(None, max_length=200)
    education: Optional[str] = None
    experience_years: int = Field(0, ge=0)
    office_number: Optional[str] = Field(None, max_length=20)
    work_phone: Optional[str] = Field(None, max_length=20)


class TeacherProfileCreate(TeacherProfileBase):
    user_id: UUID


class TeacherProfileUpdate(BaseSchema):
    employee_id: Optional[str] = Field(None, min_length=1, max_length=50)
    hire_date: Optional[date] = None
    specialization: Optional[str] = Field(None, max_length=200)
    education: Optional[str] = None
    experience_years: Optional[int] = Field(None, ge=0)
    office_number: Optional[str] = Field(None, max_length=20)
    work_phone: Optional[str] = Field(None, max_length=20)


class TeacherProfileResponse(TeacherProfileBase, IDSchema, TimestampSchema):
    user_id: UUID


class StudentProfileBase(BaseSchema):
    student_id: str = Field(..., min_length=1, max_length=50)
    enrollment_date: date
    blood_type: Optional[str] = Field(None, max_length=10)
    allergies: Optional[str] = None
    medical_notes: Optional[str] = None
    emergency_contact_name: Optional[str] = Field(None, max_length=200)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    emergency_contact_relation: Optional[str] = Field(None, max_length=100)


class StudentProfileCreate(StudentProfileBase):
    user_id: UUID


class StudentProfileUpdate(BaseSchema):
    student_id: Optional[str] = Field(None, min_length=1, max_length=50)
    enrollment_date: Optional[date] = None
    blood_type: Optional[str] = Field(None, max_length=10)
    allergies: Optional[str] = None
    medical_notes: Optional[str] = None
    emergency_contact_name: Optional[str] = Field(None, max_length=200)
    emergency_contact_phone: Optional[str] = Field(None, max_length=20)
    emergency_contact_relation: Optional[str] = Field(None, max_length=100)


class StudentProfileResponse(StudentProfileBase, IDSchema, TimestampSchema):
    user_id: UUID


class ParentProfileBase(BaseSchema):
    occupation: Optional[str] = Field(None, max_length=200)
    workplace: Optional[str] = Field(None, max_length=200)
    children_ids: List[UUID] = []


class ParentProfileCreate(ParentProfileBase):
    user_id: UUID


class ParentProfileUpdate(BaseSchema):
    occupation: Optional[str] = Field(None, max_length=200)
    workplace: Optional[str] = Field(None, max_length=200)
    children_ids: Optional[List[UUID]] = None


class ParentProfileResponse(ParentProfileBase, IDSchema, TimestampSchema):
    user_id: UUID
    children: List[UserResponse] = []


# ==================== SCHOOL CLASS SCHEMAS ====================

class SchoolClassBase(BaseSchema):
    grade_number: int = Field(..., ge=1, le=11)
    letter: str = Field(..., min_length=1, max_length=5)
    academic_year: str = Field(..., pattern=r"^\d{4}-\d{4}$")
    class_teacher_id: Optional[UUID] = None
    room_number: Optional[str] = Field(None, max_length=20)
    max_students: int = Field(30, ge=1, le=50)
    is_active: bool = True


class SchoolClassCreate(SchoolClassBase):
    pass


class SchoolClassUpdate(BaseSchema):
    grade_number: Optional[int] = Field(None, ge=1, le=11)
    letter: Optional[str] = Field(None, min_length=1, max_length=5)
    academic_year: Optional[str] = Field(None, pattern=r"^\d{4}-\d{4}$")
    class_teacher_id: Optional[UUID] = None
    room_number: Optional[str] = Field(None, max_length=20)
    max_students: Optional[int] = Field(None, ge=1, le=50)
    is_active: Optional[bool] = None


class SchoolClassResponse(SchoolClassBase, IDSchema, TimestampSchema):
    students_count: int = 0

    @property
    def name(self) -> str:
        return f"{self.grade_number}{self.letter}"


# ==================== SUBJECT SCHEMAS ====================

class SubjectBase(BaseSchema):
    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=20, pattern=r"^[A-Z0-9_]+$")
    description: Optional[str] = None
    grade_levels: Optional[str] = Field(None, max_length=100)
    hours_per_week: int = Field(1, ge=1, le=20)
    is_active: bool = True


class SubjectCreate(SubjectBase):
    pass


class SubjectUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    code: Optional[str] = Field(None, min_length=1, max_length=20, pattern=r"^[A-Z0-9_]+$")
    description: Optional[str] = None
    grade_levels: Optional[str] = Field(None, max_length=100)
    hours_per_week: Optional[int] = Field(None, ge=1, le=20)
    is_active: Optional[bool] = None


class SubjectResponse(SubjectBase, IDSchema, TimestampSchema):
    teachers_count: int = 0


# ==================== TEACHER SUBJECT SCHEMAS ====================

class TeacherSubjectBase(BaseSchema):
    teacher_id: UUID
    subject_id: UUID
    start_date: date = Field(default_factory=date.today)
    end_date: Optional[date] = None
    is_active: bool = True
    class_ids: List[UUID] = []


class TeacherSubjectCreate(TeacherSubjectBase):
    pass


class TeacherSubjectUpdate(BaseSchema):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None
    class_ids: Optional[List[UUID]] = None


class TeacherSubjectResponse(TeacherSubjectBase, IDSchema, TimestampSchema):
    teacher: UserResponse
    subject: SubjectResponse
    classes: List[SchoolClassResponse] = []


# ==================== STUDENT CLASS SCHEMAS ====================

class StudentClassBase(BaseSchema):
    student_id: UUID
    school_class_id: UUID
    enrollment_date: date = Field(default_factory=date.today)
    graduation_date: Optional[date] = None
    is_active: bool = True


class StudentClassCreate(StudentClassBase):
    pass


class StudentClassUpdate(BaseSchema):
    enrollment_date: Optional[date] = None
    graduation_date: Optional[date] = None
    is_active: Optional[bool] = None


class StudentClassResponse(StudentClassBase, IDSchema, TimestampSchema):
    student: UserResponse
    school_class: SchoolClassResponse


# ==================== GRADE SCHEMAS ====================

class GradeBase(BaseSchema):
    student_id: UUID
    subject_id: UUID
    grade_value: int = Field(..., ge=1, le=5)
    grade_type: GradeTypeEnum = GradeTypeEnum.CLASSWORK
    topic: Optional[str] = Field(None, max_length=300)
    topic_link_id: Optional[UUID] = None
    comment: Optional[str] = None
    grade_date: date = Field(default_factory=date.today)
    weight: Decimal = Field(Decimal("1.0"), ge=Decimal("0.1"), le=Decimal("10.0"))


class GradeCreate(GradeBase):
    pass


class GradeUpdate(BaseSchema):
    grade_value: Optional[int] = Field(None, ge=1, le=5)
    grade_type: Optional[GradeTypeEnum] = None
    topic: Optional[str] = Field(None, max_length=300)
    topic_link_id: Optional[UUID] = None
    comment: Optional[str] = None
    grade_date: Optional[date] = None
    weight: Optional[Decimal] = Field(None, ge=Decimal("0.1"), le=Decimal("10.0"))


class GradeResponse(GradeBase, IDSchema, TimestampSchema):
    student: UserResponse
    teacher: UserResponse
    subject: SubjectResponse
    topic_link: Optional["SubjectTopicResponse"] = None


# ==================== SUBJECT SECTION/TOPIC SCHEMAS ====================

class SubjectSectionBase(BaseSchema):
    subject_id: UUID
    school_class_id: UUID
    name: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    order: int = 0
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    final_grade_auto: bool = True
    is_active: bool = True


class SubjectSectionCreate(SubjectSectionBase):
    pass


class SubjectSectionUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = None
    order: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    final_grade_auto: Optional[bool] = None
    is_active: Optional[bool] = None


class SubjectSectionResponse(SubjectSectionBase, IDSchema, TimestampSchema):
    subject: SubjectResponse
    school_class: SchoolClassResponse
    topics_count: int = 0


class SubjectTopicBase(BaseSchema):
    section_id: UUID
    name: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    control_type: GradeTypeEnum = GradeTypeEnum.CLASSWORK
    order: int = 0
    topic_date: Optional[date] = None
    is_active: bool = True


class SubjectTopicCreate(SubjectTopicBase):
    pass


class SubjectTopicUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    control_type: Optional[GradeTypeEnum] = None
    order: Optional[int] = None
    topic_date: Optional[date] = None
    is_active: Optional[bool] = None


class SubjectTopicResponse(SubjectTopicBase, IDSchema, TimestampSchema):
    section: SubjectSectionResponse
    grades_count: int = 0


class SectionFinalGradeBase(BaseSchema):
    section_id: UUID
    student_id: UUID
    grade_value: int = Field(..., ge=1, le=5)
    is_manual: bool = False
    comment: Optional[str] = None


class SectionFinalGradeCreate(SectionFinalGradeBase):
    pass


class SectionFinalGradeUpdate(BaseSchema):
    grade_value: Optional[int] = Field(None, ge=1, le=5)
    is_manual: Optional[bool] = None
    comment: Optional[str] = None


class SectionFinalGradeResponse(SectionFinalGradeBase, IDSchema, TimestampSchema):
    section: SubjectSectionResponse
    student: UserResponse


# ==================== HOMEWORK SCHEMAS ====================

class HomeworkBase(BaseSchema):
    subject_id: UUID
    title: str = Field(..., min_length=1, max_length=300)
    description: str
    attachment_path: Optional[str] = None
    due_date: datetime
    max_grade: int = Field(5, ge=1, le=5)
    class_ids: List[UUID] = []


class HomeworkCreate(HomeworkBase):
    pass


class HomeworkUpdate(BaseSchema):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = None
    attachment_path: Optional[str] = None
    due_date: Optional[datetime] = None
    max_grade: Optional[int] = Field(None, ge=1, le=5)
    class_ids: Optional[List[UUID]] = None
    is_active: Optional[bool] = None


class HomeworkResponse(HomeworkBase, IDSchema, TimestampSchema):
    teacher: UserResponse
    subject: SubjectResponse
    classes: List[SchoolClassResponse] = []
    submissions_count: int = 0
    is_overdue: bool = False


# ==================== HOMEWORK SUBMISSION SCHEMAS ====================

class HomeworkSubmissionBase(BaseSchema):
    homework_id: UUID
    answer_text: Optional[str] = None
    attachment_path: Optional[str] = None


class HomeworkSubmissionCreate(HomeworkSubmissionBase):
    pass


class HomeworkSubmissionGrade(BaseSchema):
    grade_value: int = Field(..., ge=1, le=5)
    teacher_comment: Optional[str] = None


class HomeworkSubmissionResponse(HomeworkSubmissionBase, IDSchema, TimestampSchema):
    homework: HomeworkResponse
    student: UserResponse
    status: HomeworkSubmissionStatusEnum
    submitted_at: Optional[datetime] = None
    is_late: bool = False
    grade: Optional[GradeResponse] = None
    teacher_comment: Optional[str] = None
    graded_at: Optional[datetime] = None


# ==================== ATTENDANCE SCHEMAS ====================

class AttendanceBase(BaseSchema):
    student_id: UUID
    subject_id: UUID
    status: AttendanceStatusEnum = AttendanceStatusEnum.PRESENT
    attendance_date: date = Field(default_factory=date.today)
    lesson_number: int = Field(..., ge=1, le=10)
    comment: Optional[str] = None


class AttendanceCreate(AttendanceBase):
    pass


class AttendanceBulkCreate(BaseSchema):
    subject_id: UUID
    attendance_date: date
    lesson_number: int = Field(..., ge=1, le=10)
    records: List[dict]  # [{"student_id": UUID, "status": "...", "comment": "..."}]


class AttendanceUpdate(BaseSchema):
    status: Optional[AttendanceStatusEnum] = None
    comment: Optional[str] = None


class AttendanceResponse(AttendanceBase, IDSchema, TimestampSchema):
    student: UserResponse
    teacher: UserResponse
    subject: SubjectResponse


# ==================== SANCTION SCHEMAS ====================

class SanctionBase(BaseSchema):
    student_id: UUID
    sanction_type: SanctionTypeEnum
    reason: str
    description: Optional[str] = None
    behavior_points: int = Field(0, ge=0)
    valid_until: Optional[datetime] = None


class SanctionCreate(SanctionBase):
    pass


class SanctionUpdate(BaseSchema):
    reason: Optional[str] = None
    description: Optional[str] = None
    behavior_points: Optional[int] = Field(None, ge=0)
    valid_until: Optional[datetime] = None


class SanctionResolve(BaseSchema):
    revoke_reason: Optional[str] = None


class SanctionResponse(SanctionBase, IDSchema, TimestampSchema):
    student: UserResponse
    issued_by_user: UserResponse
    revoked_by_user: Optional[UserResponse] = None
    revoked_at: Optional[datetime] = None
    revoke_reason: Optional[str] = None
    is_active: bool


# ==================== SCHEDULE SCHEMAS ====================

class ScheduleBase(BaseSchema):
    school_class_id: UUID
    subject_id: UUID
    teacher_id: Optional[UUID] = None
    weekday: int = Field(..., ge=1, le=7)
    lesson_number: int = Field(..., ge=1, le=10)
    start_time: time
    end_time: time
    room_number: Optional[str] = Field(None, max_length=20)
    valid_from: date = Field(default_factory=date.today)
    valid_until: Optional[date] = None
    is_active: bool = True


class ScheduleCreate(ScheduleBase):
    pass


class ScheduleUpdate(BaseSchema):
    subject_id: Optional[UUID] = None
    teacher_id: Optional[UUID] = None
    weekday: Optional[int] = Field(None, ge=1, le=7)
    lesson_number: Optional[int] = Field(None, ge=1, le=10)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    room_number: Optional[str] = Field(None, max_length=20)
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    is_active: Optional[bool] = None


class ScheduleResponse(ScheduleBase, IDSchema, TimestampSchema):
    school_class: SchoolClassResponse
    subject: SubjectResponse
    teacher: Optional[UserResponse] = None
    changes: List["ScheduleChangeResponse"] = []


class ScheduleChangeBase(BaseSchema):
    schedule_id: UUID
    change_type: ScheduleChangeTypeEnum
    change_date: date
    substitute_teacher_id: Optional[UUID] = None
    new_room_number: Optional[str] = Field(None, max_length=20)
    new_start_time: Optional[time] = None
    new_end_time: Optional[time] = None
    reason: Optional[str] = None
    is_active: bool = True


class ScheduleChangeCreate(ScheduleChangeBase):
    pass


class ScheduleChangeUpdate(BaseSchema):
    change_type: Optional[ScheduleChangeTypeEnum] = None
    substitute_teacher_id: Optional[UUID] = None
    new_room_number: Optional[str] = Field(None, max_length=20)
    new_start_time: Optional[time] = None
    new_end_time: Optional[time] = None
    reason: Optional[str] = None
    is_active: Optional[bool] = None


class ScheduleChangeResponse(ScheduleChangeBase, IDSchema, TimestampSchema):
    schedule: ScheduleResponse
    substitute_teacher: Optional[UserResponse] = None
    created_by_user: Optional[UserResponse] = None


class BellBase(BaseSchema):
    lesson_number: int = Field(..., ge=1, le=10)
    start_time: time
    end_time: time
    break_duration: int = Field(10, ge=0, le=60)
    is_active: bool = True


class BellCreate(BellBase):
    pass


class BellUpdate(BaseSchema):
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    break_duration: Optional[int] = Field(None, ge=0, le=60)
    is_active: Optional[bool] = None


class BellResponse(BellBase, IDSchema, TimestampSchema):
    pass


class ScheduleTemplateBase(BaseSchema):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    grade_number: int = Field(..., ge=1, le=11)
    schedule_data: Dict[str, Any]


class ScheduleTemplateCreate(ScheduleTemplateBase):
    pass


class ScheduleTemplateUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    grade_number: Optional[int] = Field(None, ge=1, le=11)
    schedule_data: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class ScheduleTemplateResponse(ScheduleTemplateBase, IDSchema, TimestampSchema):
    created_by_user: Optional[UserResponse] = None


# ==================== NOTIFICATION SCHEMAS ====================

class NotificationBase(BaseSchema):
    recipient_id: UUID
    notification_type: NotificationTypeEnum
    priority: NotificationPriorityEnum = NotificationPriorityEnum.NORMAL
    title: str = Field(..., min_length=1, max_length=300)
    message: str
    related_object_type: Optional[str] = Field(None, max_length=50)
    related_object_id: Optional[str] = Field(None, max_length=100)
    link: Optional[str] = Field(None, max_length=500)
    sender_id: Optional[UUID] = None


class NotificationCreate(NotificationBase):
    pass


class NotificationUpdate(BaseSchema):
    is_read: Optional[bool] = None


class NotificationResponse(NotificationBase, IDSchema):
    recipient: UserResponse
    sender: Optional[UserResponse] = None
    is_read: bool
    read_at: Optional[datetime] = None


class NotificationSettingsBase(BaseSchema):
    notify_new_grade: bool = True
    notify_new_homework: bool = True
    notify_homework_due: bool = True
    notify_homework_graded: bool = True
    notify_attendance: bool = True
    notify_schedule_change: bool = True
    notify_announcements: bool = True
    notify_sanctions: bool = True
    notify_messages: bool = True
    email_notifications: bool = False
    email_digest: bool = False
    email_digest_frequency: str = Field("daily", pattern="^(daily|weekly)$")


class NotificationSettingsUpdate(BaseSchema):
    notify_new_grade: Optional[bool] = None
    notify_new_homework: Optional[bool] = None
    notify_homework_due: Optional[bool] = None
    notify_homework_graded: Optional[bool] = None
    notify_attendance: Optional[bool] = None
    notify_schedule_change: Optional[bool] = None
    notify_announcements: Optional[bool] = None
    notify_sanctions: Optional[bool] = None
    notify_messages: Optional[bool] = None
    email_notifications: Optional[bool] = None
    email_digest: Optional[bool] = None
    email_digest_frequency: Optional[str] = Field(None, pattern="^(daily|weekly)$")


class NotificationSettingsResponse(NotificationSettingsBase, IDSchema, TimestampSchema):
    user_id: UUID


# ==================== ANNOUNCEMENT SCHEMAS ====================

class AnnouncementBase(BaseSchema):
    title: str = Field(..., min_length=1, max_length=300)
    content: str
    attachment_path: Optional[str] = None
    target_audience: AnnouncementAudienceEnum = AnnouncementAudienceEnum.ALL
    specific_grade_number: Optional[int] = Field(None, ge=1, le=11)
    specific_class_ids: List[UUID] = []
    is_important: bool = False
    is_pinned: bool = False
    expires_at: Optional[datetime] = None


class AnnouncementCreate(AnnouncementBase):
    pass


class AnnouncementUpdate(BaseSchema):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    content: Optional[str] = None
    attachment_path: Optional[str] = None
    target_audience: Optional[AnnouncementAudienceEnum] = None
    specific_grade_number: Optional[int] = Field(None, ge=1, le=11)
    specific_class_ids: Optional[List[UUID]] = None
    is_important: Optional[bool] = None
    is_pinned: Optional[bool] = None
    expires_at: Optional[datetime] = None
    is_active: Optional[bool] = None


class AnnouncementResponse(AnnouncementBase, IDSchema, TimestampSchema):
    author: UserResponse
    specific_classes: List[SchoolClassResponse] = []
    is_expired: bool = False
    is_visible: bool = False


# ==================== MESSAGE SCHEMAS ====================

class MessageBase(BaseSchema):
    recipient_id: UUID
    subject: str = Field(..., min_length=1, max_length=300)
    body: str
    attachment_path: Optional[str] = None
    reply_to_id: Optional[UUID] = None


class MessageCreate(MessageBase):
    pass


class MessageUpdate(BaseSchema):
    status: Optional[MessageStatusEnum] = None
    deleted_by_sender: Optional[bool] = None
    deleted_by_recipient: Optional[bool] = None


class MessageResponse(MessageBase, IDSchema, TimestampSchema):
    sender: UserResponse
    recipient: UserResponse
    status: MessageStatusEnum
    read_at: Optional[datetime] = None
    deleted_by_sender: bool
    deleted_by_recipient: bool
    reply_to: Optional["MessageResponse"] = None
    replies: List["MessageResponse"] = []


# ==================== AUDIT LOG SCHEMAS ====================

class AuditLogBase(BaseSchema):
    user_id: Optional[UUID] = None
    action: AuditActionEnum
    model_name: Optional[str] = Field(None, max_length=100)
    object_id: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    ip_address: Optional[str] = Field(None, max_length=50)
    user_agent: Optional[str] = None
    changes: Optional[Dict[str, Any]] = None


class AuditLogResponse(AuditLogBase, IDSchema):
    timestamp: datetime
    user: Optional[UserResponse] = None


# ==================== FILTER/PAGINATION SCHEMAS ====================

class PaginationParams(BaseSchema):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class PaginatedResponse(BaseSchema):
    total: int
    page: int
    page_size: int
    total_pages: int


class DateRangeFilter(BaseSchema):
    date_from: Optional[date] = None
    date_to: Optional[date] = None


# Forward references
UserResponse.model_rebuild()
TeacherProfileResponse.model_rebuild()
StudentProfileResponse.model_rebuild()
ParentProfileResponse.model_rebuild()
SchoolClassResponse.model_rebuild()
SubjectResponse.model_rebuild()
TeacherSubjectResponse.model_rebuild()
StudentClassResponse.model_rebuild()
GradeResponse.model_rebuild()
SubjectSectionResponse.model_rebuild()
SubjectTopicResponse.model_rebuild()
SectionFinalGradeResponse.model_rebuild()
HomeworkResponse.model_rebuild()
HomeworkSubmissionResponse.model_rebuild()
AttendanceResponse.model_rebuild()
SanctionResponse.model_rebuild()
ScheduleResponse.model_rebuild()
ScheduleChangeResponse.model_rebuild()
BellResponse.model_rebuild()
ScheduleTemplateResponse.model_rebuild()
NotificationResponse.model_rebuild()
NotificationSettingsResponse.model_rebuild()
AnnouncementResponse.model_rebuild()
MessageResponse.model_rebuild()
AuditLogResponse.model_rebuild()