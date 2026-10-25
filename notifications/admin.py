from django.contrib import admin
from .models import Notification, Announcement, Message, NotificationSettings


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Админ-панель для уведомлений"""
    
    list_display = ['recipient', 'title', 'notification_type', 'priority', 'is_read', 'created_at']
    list_filter = ['notification_type', 'priority', 'is_read', 'created_at']
    search_fields = ['recipient__first_name', 'recipient__last_name', 'title', 'message']
    raw_id_fields = ['recipient', 'sender']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'read_at']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('recipient', 'sender', 'notification_type', 'priority')
        }),
        ('Содержание', {
            'fields': ('title', 'message', 'link')
        }),
        ('Связанный объект', {
            'fields': ('related_object_type', 'related_object_id'),
            'classes': ('collapse',)
        }),
        ('Статус', {
            'fields': ('is_read', 'read_at', 'created_at')
        }),
    )
    
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        for notification in queryset:
            notification.mark_as_read()
        self.message_user(request, f"{queryset.count()} уведомлений отмечено как прочитанные")
    mark_as_read.short_description = "Отметить как прочитанные"
    
    def mark_as_unread(self, request, queryset):
        for notification in queryset:
            notification.mark_as_unread()
        self.message_user(request, f"{queryset.count()} уведомлений отмечено как непрочитанные")
    mark_as_unread.short_description = "Отметить как непрочитанные"


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    """Админ-панель для объявлений"""
    
    list_display = ['title', 'author', 'target_audience', 'is_important', 'is_pinned', 'published_at', 'is_active']
    list_filter = ['target_audience', 'is_important', 'is_pinned', 'is_active', 'published_at']
    search_fields = ['title', 'content', 'author__first_name', 'author__last_name']
    raw_id_fields = ['author']
    filter_horizontal = ['specific_classes']
    date_hierarchy = 'published_at'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('author', 'title', 'content', 'attachment')
        }),
        ('Целевая аудитория', {
            'fields': ('target_audience', 'specific_classes', 'specific_grade_number')
        }),
        ('Настройки', {
            'fields': ('is_important', 'is_pinned', 'published_at', 'expires_at', 'is_active')
        }),
    )


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Админ-панель для сообщений"""
    
    list_display = ['sender', 'recipient', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['sender__first_name', 'sender__last_name', 'recipient__first_name', 'recipient__last_name', 'subject', 'body']
    raw_id_fields = ['sender', 'recipient', 'reply_to']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'read_at']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('sender', 'recipient', 'reply_to')
        }),
        ('Содержание', {
            'fields': ('subject', 'body', 'attachment')
        }),
        ('Статус', {
            'fields': ('is_read', 'read_at', 'deleted_by_sender', 'deleted_by_recipient', 'created_at')
        }),
    )


@admin.register(NotificationSettings)
class NotificationSettingsAdmin(admin.ModelAdmin):
    """Админ-панель для настроек уведомлений"""
    
    list_display = ['user', 'notify_new_grade', 'notify_new_homework', 'email_notifications']
    search_fields = ['user__first_name', 'user__last_name', 'user__email']
    raw_id_fields = ['user']
    
    fieldsets = (
        ('Пользователь', {
            'fields': ('user',)
        }),
        ('Уведомления на сайте', {
            'fields': (
                'notify_new_grade',
                'notify_new_homework',
                'notify_homework_due',
                'notify_homework_graded',
                'notify_attendance',
                'notify_schedule_change',
                'notify_announcements',
                'notify_sanctions',
                'notify_messages',
            )
        }),
        ('Email уведомления', {
            'fields': ('email_notifications', 'email_digest', 'email_digest_frequency')
        }),
    )
