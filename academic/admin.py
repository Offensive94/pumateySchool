from django.contrib import admin
from .models import (
    SchoolClass, Subject, TeacherSubject, StudentClass,
    Grade, Homework, HomeworkSubmission, Attendance
)


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    """Админ-панель для классов"""
    
    list_display = ['__str__', 'class_teacher', 'academic_year', 'get_students_count', 'max_students', 'is_active']
    list_filter = ['grade_number', 'academic_year', 'is_active']
    search_fields = ['grade_number', 'letter', 'academic_year', 'class_teacher__first_name', 'class_teacher__last_name']
    raw_id_fields = ['class_teacher']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('grade_number', 'letter', 'academic_year', 'class_teacher')
        }),
        ('Дополнительная информация', {
            'fields': ('room_number', 'max_students', 'is_active')
        }),
    )


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    """Админ-панель для предметов"""
    
    list_display = ['name', 'code', 'grade_levels', 'hours_per_week', 'is_active']
    list_filter = ['is_active', 'hours_per_week']
    search_fields = ['name', 'code', 'description']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'code', 'description')
        }),
        ('Параметры', {
            'fields': ('grade_levels', 'hours_per_week', 'is_active')
        }),
    )


@admin.register(TeacherSubject)
class TeacherSubjectAdmin(admin.ModelAdmin):
    """Админ-панель для связи учителей с предметами"""
    
    list_display = ['teacher', 'subject', 'start_date', 'end_date', 'is_active']
    list_filter = ['is_active', 'start_date', 'subject']
    search_fields = ['teacher__first_name', 'teacher__last_name', 'subject__name']
    raw_id_fields = ['teacher']
    filter_horizontal = ['classes']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('teacher', 'subject', 'classes')
        }),
        ('Период', {
            'fields': ('start_date', 'end_date', 'is_active')
        }),
    )


@admin.register(StudentClass)
class StudentClassAdmin(admin.ModelAdmin):
    """Админ-панель для связи учеников с классами"""
    
    list_display = ['student', 'school_class', 'enrollment_date', 'graduation_date', 'is_active']
    list_filter = ['is_active', 'school_class', 'enrollment_date']
    search_fields = ['student__first_name', 'student__last_name', 'school_class__grade_number', 'school_class__letter']
    raw_id_fields = ['student']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('student', 'school_class')
        }),
        ('Период обучения', {
            'fields': ('enrollment_date', 'graduation_date', 'is_active')
        }),
    )


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    """Админ-панель для оценок"""
    
    list_display = ['student', 'subject', 'grade_value', 'grade_type', 'teacher', 'date']
    list_filter = ['grade_value', 'grade_type', 'date', 'subject']
    search_fields = ['student__first_name', 'student__last_name', 'subject__name', 'topic']
    raw_id_fields = ['student', 'teacher']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('student', 'subject', 'teacher')
        }),
        ('Оценка', {
            'fields': ('grade_value', 'grade_type', 'weight', 'date')
        }),
        ('Дополнительно', {
            'fields': ('topic', 'comment')
        }),
    )


@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    """Админ-панель для домашних заданий"""
    
    list_display = ['title', 'subject', 'teacher', 'assigned_date', 'due_date', 'is_active']
    list_filter = ['subject', 'assigned_date', 'due_date', 'is_active']
    search_fields = ['title', 'description', 'subject__name', 'teacher__first_name', 'teacher__last_name']
    raw_id_fields = ['teacher']
    filter_horizontal = ['classes']
    date_hierarchy = 'due_date'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('subject', 'teacher', 'classes')
        }),
        ('Задание', {
            'fields': ('title', 'description', 'attachment', 'max_grade')
        }),
        ('Даты', {
            'fields': ('assigned_date', 'due_date', 'is_active')
        }),
    )


@admin.register(HomeworkSubmission)
class HomeworkSubmissionAdmin(admin.ModelAdmin):
    """Админ-панель для сдачи домашних заданий"""
    
    list_display = ['student', 'homework', 'status', 'submitted_at', 'graded_at']
    list_filter = ['status', 'submitted_at', 'graded_at']
    search_fields = ['student__first_name', 'student__last_name', 'homework__title']
    raw_id_fields = ['student', 'homework', 'grade']
    date_hierarchy = 'submitted_at'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('homework', 'student', 'status')
        }),
        ('Ответ ученика', {
            'fields': ('answer_text', 'attachment', 'submitted_at')
        }),
        ('Оценка', {
            'fields': ('grade', 'teacher_comment', 'graded_at')
        }),
    )


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    """Админ-панель для посещаемости"""
    
    list_display = ['student', 'subject', 'date', 'lesson_number', 'status', 'teacher']
    list_filter = ['status', 'date', 'subject']
    search_fields = ['student__first_name', 'student__last_name', 'subject__name']
    raw_id_fields = ['student', 'teacher']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('student', 'subject', 'teacher')
        }),
        ('Посещаемость', {
            'fields': ('status', 'date', 'lesson_number', 'comment')
        }),
    )
