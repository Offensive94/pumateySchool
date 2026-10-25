from django.db import models
from django.utils import timezone
from accounts.models import User
import uuid


class Notification(models.Model):
    """Модель уведомлений"""
    
    NOTIFICATION_TYPES = [
        ('grade', 'Новая оценка'),
        ('homework', 'Новое домашнее задание'),
        ('homework_due', 'Срок сдачи домашнего задания'),
        ('homework_graded', 'Домашнее задание оценено'),
        ('attendance', 'Отметка о посещаемости'),
        ('schedule_change', 'Изменение в расписании'),
        ('announcement', 'Объявление'),
        ('sanction', 'Санкция'),
        ('message', 'Сообщение'),
        ('system', 'Системное уведомление'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Низкий'),
        ('normal', 'Обычный'),
        ('high', 'Высокий'),
        ('urgent', 'Срочный'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name='Получатель')
    
    # Тип и приоритет
    notification_type = models.CharField('Тип уведомления', max_length=20, choices=NOTIFICATION_TYPES)
    priority = models.CharField('Приоритет', max_length=10, choices=PRIORITY_CHOICES, default='normal')
    
    # Содержание
    title = models.CharField('Заголовок', max_length=200)
    message = models.TextField('Сообщение')
    
    # Ссылка на связанный объект
    related_object_type = models.CharField('Тип объекта', max_length=50, blank=True)
    related_object_id = models.CharField('ID объекта', max_length=100, blank=True)
    link = models.CharField('Ссылка', max_length=500, blank=True)
    
    # Статус
    is_read = models.BooleanField('Прочитано', default=False)
    read_at = models.DateTimeField('Прочитано в', null=True, blank=True)
    
    # Отправитель (если есть)
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name='Отправитель'
    )
    
    created_at = models.DateTimeField('Создано', default=timezone.now, db_index=True)
    
    class Meta:
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', '-created_at']),
            models.Index(fields=['notification_type', '-created_at']),
            models.Index(fields=['priority', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.recipient.get_full_name()} - {self.title}"
    
    def mark_as_read(self):
        """Отметить уведомление как прочитанное"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def mark_as_unread(self):
        """Отметить уведомление как непрочитанное"""
        if self.is_read:
            self.is_read = False
            self.read_at = None
            self.save(update_fields=['is_read', 'read_at'])


class Announcement(models.Model):
    """Модель объявлений"""
    
    TARGET_AUDIENCE_CHOICES = [
        ('all', 'Все'),
        ('students', 'Ученики'),
        ('teachers', 'Учителя'),
        ('parents', 'Родители'),
        ('staff', 'Персонал'),
        ('specific_class', 'Конкретный класс'),
        ('specific_grade', 'Конкретная параллель'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Автор объявления
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='announcements',
        verbose_name='Автор'
    )
    
    # Содержание
    title = models.CharField('Заголовок', max_length=300)
    content = models.TextField('Содержание')
    
    # Вложения
    attachment = models.FileField('Прикрепленный файл', upload_to='announcements/', blank=True, null=True)
    
    # Целевая аудитория
    target_audience = models.CharField('Целевая аудитория', max_length=20, choices=TARGET_AUDIENCE_CHOICES, default='all')
    
    # Для конкретного класса или параллели
    specific_classes = models.ManyToManyField('academic.SchoolClass', blank=True, related_name='announcements', verbose_name='Конкретные классы')
    specific_grade_number = models.PositiveIntegerField('Номер параллели', null=True, blank=True)
    
    # Важность
    is_important = models.BooleanField('Важное', default=False)
    is_pinned = models.BooleanField('Закреплено', default=False)
    
    # Период публикации
    published_at = models.DateTimeField('Опубликовано', default=timezone.now)
    expires_at = models.DateTimeField('Истекает', null=True, blank=True)
    
    is_active = models.BooleanField('Активно', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Объявление'
        verbose_name_plural = 'Объявления'
        ordering = ['-is_pinned', '-published_at']
        indexes = [
            models.Index(fields=['-is_pinned', '-published_at']),
            models.Index(fields=['target_audience', '-published_at']),
            models.Index(fields=['is_active', '-published_at']),
        ]
    
    def __str__(self):
        return self.title
    
    def is_expired(self):
        """Проверяет, истекло ли объявление"""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    def is_visible(self):
        """Проверяет, видимо ли объявление"""
        return self.is_active and not self.is_expired()


class Message(models.Model):
    """Модель личных сообщений между пользователями"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages', verbose_name='Отправитель')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages', verbose_name='Получатель')
    
    # Содержание
    subject = models.CharField('Тема', max_length=300)
    body = models.TextField('Сообщение')
    
    # Вложения
    attachment = models.FileField('Прикрепленный файл', upload_to='messages/', blank=True, null=True)
    
    # Статус
    is_read = models.BooleanField('Прочитано', default=False)
    read_at = models.DateTimeField('Прочитано в', null=True, blank=True)
    
    # Удаление
    deleted_by_sender = models.BooleanField('Удалено отправителем', default=False)
    deleted_by_recipient = models.BooleanField('Удалено получателем', default=False)
    
    # Ответ на сообщение
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies', verbose_name='Ответ на')
    
    created_at = models.DateTimeField('Создано', default=timezone.now, db_index=True)
    
    class Meta:
        verbose_name = 'Сообщение'
        verbose_name_plural = 'Сообщения'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read', '-created_at']),
            models.Index(fields=['sender', '-created_at']),
        ]
    
    def __str__(self):
        return f"От {self.sender.get_full_name()} к {self.recipient.get_full_name()}: {self.subject}"
    
    def mark_as_read(self):
        """Отметить сообщение как прочитанное"""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class NotificationSettings(models.Model):
    """Настройки уведомлений пользователя"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_settings', verbose_name='Пользователь')
    
    # Типы уведомлений
    notify_new_grade = models.BooleanField('Новые оценки', default=True)
    notify_new_homework = models.BooleanField('Новые домашние задания', default=True)
    notify_homework_due = models.BooleanField('Срок сдачи ДЗ', default=True)
    notify_homework_graded = models.BooleanField('ДЗ оценено', default=True)
    notify_attendance = models.BooleanField('Посещаемость', default=True)
    notify_schedule_change = models.BooleanField('Изменения в расписании', default=True)
    notify_announcements = models.BooleanField('Объявления', default=True)
    notify_sanctions = models.BooleanField('Санкции', default=True)
    notify_messages = models.BooleanField('Личные сообщения', default=True)
    
    # Email уведомления
    email_notifications = models.BooleanField('Email уведомления', default=False)
    email_digest = models.BooleanField('Email дайджест', default=False)
    email_digest_frequency = models.CharField(
        'Частота дайджеста',
        max_length=10,
        choices=[('daily', 'Ежедневно'), ('weekly', 'Еженедельно')],
        default='daily'
    )
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Настройки уведомлений'
        verbose_name_plural = 'Настройки уведомлений'
    
    def __str__(self):
        return f"Настройки уведомлений: {self.user.get_full_name()}"
