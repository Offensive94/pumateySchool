from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum as SQLEnum, Float, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum

from app.database import Base


class RoleEnum(str, enum.Enum):
    """Роли пользователей в системе"""
    DIRECTOR = "director"  # Директор
    DEPUTY_DIRECTOR = "deputy_director"  # Заместитель директора
    HEAD_TEACHER = "head_teacher"  # Завуч
    ACCOUNTANT = "accountant"  # Бухгалтер
    TEACHER = "teacher"  # Учитель
    STUDENT = "student"  # Ученик


class SanctionTypeEnum(str, enum.Enum):
    """Типы санкций"""
    WARNING = "warning"  # Замечание
    REPRIMAND = "reprimand"  # Выговор
    SEVERE_REPRIMAND = "severe_reprimand"  # Строгий выговор
    TEMPORARY_BAN = "temporary_ban"  # Временная блокировка
    ACCESS_RESTRICTION = "access_restriction"  # Ограничение доступа
    BEHAVIOR_POINTS = "behavior_points"  # Баллы поведения


class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    
    # Личная информация
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    middle_name = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    
    # Роль и статус
    role = Column(SQLEnum(RoleEnum), nullable=False, default=RoleEnum.STUDENT)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    
    # Для учеников
    class_name = Column(String(20), nullable=True)  # Например: "10А"
    student_id = Column(String(50), unique=True, nullable=True, index=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Связи
    subjects_teaching = relationship("Subject", back_populates="teacher", foreign_keys="Subject.teacher_id")
    grades_given = relationship("Grade", back_populates="teacher", foreign_keys="Grade.teacher_id")
    grades_received = relationship("Grade", back_populates="student", foreign_keys="Grade.student_id")
    homework_created = relationship("Homework", back_populates="teacher", foreign_keys="Homework.teacher_id")
    homework_submissions = relationship("HomeworkSubmission", back_populates="student")
    sanctions_issued = relationship("Sanction", back_populates="issued_by_user", foreign_keys="Sanction.issued_by")
    sanctions_received = relationship("Sanction", back_populates="student", foreign_keys="Sanction.student_id")
    notifications = relationship("Notification", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


class Subject(Base):
    """Модель предмета"""
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    teacher = relationship("User", back_populates="subjects_teaching", foreign_keys=[teacher_id])
    grades = relationship("Grade", back_populates="subject")
    homework = relationship("Homework", back_populates="subject")
    schedule_entries = relationship("ScheduleEntry", back_populates="subject")

    def __repr__(self):
        return f"<Subject {self.name}>"


class Grade(Base):
    """Модель оценки"""
    __tablename__ = "grades"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Оценка (1-5 система)
    grade = Column(Integer, nullable=False)  # 1, 2, 3, 4, 5
    comment = Column(Text, nullable=True)
    
    # Дата выставления
    date = Column(Date, nullable=False, default=func.current_date())
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    student = relationship("User", back_populates="grades_received", foreign_keys=[student_id])
    teacher = relationship("User", back_populates="grades_given", foreign_keys=[teacher_id])
    subject = relationship("Subject", back_populates="grades")

    def __repr__(self):
        return f"<Grade {self.grade} for student {self.student_id} in subject {self.subject_id}>"


class Homework(Base):
    """Модель домашнего задания"""
    __tablename__ = "homework"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    teacher_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Информация о задании
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    deadline = Column(DateTime(timezone=True), nullable=True)
    
    # Для какого класса
    class_name = Column(String(20), nullable=False)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    subject = relationship("Subject", back_populates="homework")
    teacher = relationship("User", back_populates="homework_created", foreign_keys=[teacher_id])
    submissions = relationship("HomeworkSubmission", back_populates="homework")

    def __repr__(self):
        return f"<Homework {self.title}>"


class HomeworkSubmission(Base):
    """Модель сдачи домашнего задания"""
    __tablename__ = "homework_submissions"

    id = Column(Integer, primary_key=True, index=True)
    homework_id = Column(Integer, ForeignKey("homework.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Ответ ученика
    text_answer = Column(Text, nullable=True)
    file_path = Column(String(500), nullable=True)
    
    # Статус
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    is_late = Column(Boolean, default=False)
    
    # Связи
    homework = relationship("Homework", back_populates="submissions")
    student = relationship("User", back_populates="homework_submissions")

    def __repr__(self):
        return f"<HomeworkSubmission by student {self.student_id} for homework {self.homework_id}>"


class Schedule(Base):
    """Модель расписания (общая таблица)"""
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)  # Например: "Расписание на 1 семестр 2024"
    is_active = Column(Boolean, default=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    entries = relationship("ScheduleEntry", back_populates="schedule")

    def __repr__(self):
        return f"<Schedule {self.name}>"


class ScheduleEntry(Base):
    """Модель записи в расписании"""
    __tablename__ = "schedule_entries"

    id = Column(Integer, primary_key=True, index=True)
    schedule_id = Column(Integer, ForeignKey("schedules.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    
    # Информация о занятии
    class_name = Column(String(20), nullable=False)
    day_of_week = Column(Integer, nullable=False)  # 0=Понедельник, 6=Воскресенье
    lesson_number = Column(Integer, nullable=False)  # Номер урока (1, 2, 3...)
    room = Column(String(50), nullable=True)  # Номер кабинета
    
    # Время
    start_time = Column(String(10), nullable=True)  # Например: "08:00"
    end_time = Column(String(10), nullable=True)  # Например: "08:45"
    
    # Связи
    schedule = relationship("Schedule", back_populates="entries")
    subject = relationship("Subject", back_populates="schedule_entries")

    def __repr__(self):
        return f"<ScheduleEntry {self.class_name} - {self.subject_id}>"


class Sanction(Base):
    """Модель санкции"""
    __tablename__ = "sanctions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    issued_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Тип и описание санкции
    sanction_type = Column(SQLEnum(SanctionTypeEnum), nullable=False)
    reason = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    
    # Баллы поведения (если применимо)
    behavior_points = Column(Integer, default=0)
    
    # Срок действия (для временных санкций)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    
    # Статус
    is_active = Column(Boolean, default=True)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Связи
    student = relationship("User", back_populates="sanctions_received", foreign_keys=[student_id])
    issued_by_user = relationship("User", back_populates="sanctions_issued", foreign_keys=[issued_by])

    def __repr__(self):
        return f"<Sanction {self.sanction_type} for student {self.student_id}>"


class Notification(Base):
    """Модель уведомления"""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Содержание уведомления
    title = Column(String(300), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=False)  # grade, homework, sanction, etc.
    
    # Статус
    is_read = Column(Boolean, default=False)
    
    # Временные метки
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # Связи
    user = relationship("User", back_populates="notifications")

    def __repr__(self):
        return f"<Notification {self.title} for user {self.user_id}>"


class AuditLog(Base):
    """Модель аудита действий"""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Информация о действии
    action = Column(String(100), nullable=False)  # create_user, update_grade, delete_subject, etc.
    entity_type = Column(String(50), nullable=False)  # user, grade, subject, etc.
    entity_id = Column(Integer, nullable=True)
    
    # Детали
    details = Column(Text, nullable=True)  # JSON с подробностями
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    # Временная метка
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Связи
    user = relationship("User", back_populates="audit_logs")

    def __repr__(self):
        return f"<AuditLog {self.action} by user {self.user_id}>"
