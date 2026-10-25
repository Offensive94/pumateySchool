from django.contrib import admin
from .models import Schedule, ScheduleChange, Bell, ScheduleTemplate


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    """Админ-панель для расписания"""
    
    list_display = ['school_class', 'weekday', 'lesson_number', 'subject', 'teacher', 'start_time', 'end_time', 'room_number', 'is_active']
    list_filter = ['weekday', 'lesson_number', 'school_class', 'subject', 'is_active']
    search_fields = ['school_class__grade_number', 'school_class__letter', 'subject__name', 'teacher__first_name', 'teacher__last_name', 'room_number']
    raw_id_fields = ['school_class', 'subject', 'teacher']
    date_hierarchy = 'valid_from'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('school_class', 'subject', 'teacher')
        }),
        ('Время и место', {
            'fields': ('weekday', 'lesson_number', 'start_time', 'end_time', 'room_number')
        }),
        ('Период действия', {
            'fields': ('valid_from', 'valid_until', 'is_active')
        }),
    )


@admin.register(ScheduleChange)
class ScheduleChangeAdmin(admin.ModelAdmin):
    """Админ-панель для изменений в расписании"""
    
    list_display = ['schedule', 'date', 'change_type', 'substitute_teacher', 'created_by', 'is_active']
    list_filter = ['change_type', 'date', 'is_active']
    search_fields = ['schedule__school_class__grade_number', 'schedule__school_class__letter', 'reason']
    raw_id_fields = ['schedule', 'substitute_teacher', 'created_by']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('schedule', 'change_type', 'date')
        }),
        ('Изменения', {
            'fields': ('substitute_teacher', 'new_room_number', 'new_start_time', 'new_end_time')
        }),
        ('Дополнительно', {
            'fields': ('reason', 'created_by', 'is_active')
        }),
    )


@admin.register(Bell)
class BellAdmin(admin.ModelAdmin):
    """Админ-панель для звонков"""
    
    list_display = ['lesson_number', 'start_time', 'end_time', 'break_duration', 'is_active']
    list_filter = ['is_active']
    ordering = ['lesson_number']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('lesson_number', 'start_time', 'end_time', 'break_duration', 'is_active')
        }),
    )


@admin.register(ScheduleTemplate)
class ScheduleTemplateAdmin(admin.ModelAdmin):
    """Админ-панель для шаблонов расписания"""
    
    list_display = ['name', 'grade_number', 'created_by', 'is_active']
    list_filter = ['grade_number', 'is_active']
    search_fields = ['name', 'description']
    raw_id_fields = ['created_by']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'description', 'grade_number')
        }),
        ('Данные', {
            'fields': ('schedule_data', 'created_by', 'is_active')
        }),
    )
