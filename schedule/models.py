from django.db import models
from django.utils import timezone
from accounts.models import User
from academic.models import SchoolClass, Subject
import uuid


class Schedule(models.Model):
    """Модель расписания"""
    
    WEEKDAY_CHOICES = [
        (1, 'Понедельник'),
        (2, 'Вторник'),
        (3, 'Среда'),
        (4, 'Четверг'),
        (5, 'Пятница'),
        (6, 'Суббота'),
        (7, 'Воскресенье'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name='schedules', verbose_name='Класс')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='schedules', verbose_name='Предмет')
    teacher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='teaching_schedules',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Учитель'
    )
    
    # День недели и номер урока
    weekday = models.PositiveIntegerField('День недели', choices=WEEKDAY_CHOICES)
    lesson_number = models.PositiveIntegerField('Номер урока', help_text='Порядковый номер урока в расписании')
    
    # Время урока
    start_time = models.TimeField('Время начала')
    end_time = models.TimeField('Время окончания')
    
    # Кабинет
    room_number = models.CharField('Номер кабинета', max_length=20, blank=True)
    
    # Период действия расписания
    valid_from = models.DateField('Действует с', default=timezone.now)
    valid_until = models.DateField('Действует до', null=True, blank=True)
    
    is_active = models.BooleanField('Активно', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Расписание'
        verbose_name_plural = 'Расписание'
        ordering = ['weekday', 'lesson_number']
        unique_together = ['school_class', 'weekday', 'lesson_number', 'valid_from']
        indexes = [
            models.Index(fields=['school_class', 'weekday']),
            models.Index(fields=['teacher', 'weekday']),
            models.Index(fields=['valid_from', 'valid_until']),
        ]
    
    def __str__(self):
        return f"{self.school_class} - {self.get_weekday_display()} - Урок {self.lesson_number} - {self.subject.name}"
    
    def is_valid_now(self):
        """Проверяет, действительно ли расписание сейчас"""
        today = timezone.now().date()
        if self.valid_until:
            return self.valid_from <= today <= self.valid_until
        return self.valid_from <= today


class ScheduleChange(models.Model):
    """Модель изменений в расписании (замены)"""
    
    CHANGE_TYPE_CHOICES = [
        ('substitution', 'Замена учителя'),
        ('cancellation', 'Отмена урока'),
        ('room_change', 'Изменение кабинета'),
        ('time_change', 'Изменение времени'),
        ('other', 'Другое'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE, related_name='changes', verbose_name='Расписание')
    
    # Тип изменения
    change_type = models.CharField('Тип изменения', max_length=20, choices=CHANGE_TYPE_CHOICES)
    
    # Дата изменения
    date = models.DateField('Дата', help_text='Дата, на которую действует изменение')
    
    # Новые значения (если применимо)
    substitute_teacher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='substitute_schedules',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Замещающий учитель'
    )
    new_room_number = models.CharField('Новый кабинет', max_length=20, blank=True)
    new_start_time = models.TimeField('Новое время начала', null=True, blank=True)
    new_end_time = models.TimeField('Новое время окончания', null=True, blank=True)
    
    # Причина изменения
    reason = models.TextField('Причина', blank=True)
    
    # Кто внес изменение
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_schedule_changes',
        verbose_name='Создал'
    )
    
    is_active = models.BooleanField('Активно', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Изменение в расписании'
        verbose_name_plural = 'Изменения в расписании'
        ordering = ['-date']
        indexes = [
            models.Index(fields=['schedule', 'date']),
            models.Index(fields=['date', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.schedule.school_class} - {self.date} - {self.get_change_type_display()}"


class Bell(models.Model):
    """Модель звонков (расписание звонков)"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson_number = models.PositiveIntegerField('Номер урока', unique=True)
    start_time = models.TimeField('Время начала')
    end_time = models.TimeField('Время окончания')
    
    # Перемена после урока
    break_duration = models.PositiveIntegerField('Длительность перемены (минут)', default=10)
    
    is_active = models.BooleanField('Активно', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Звонок'
        verbose_name_plural = 'Звонки'
        ordering = ['lesson_number']
    
    def __str__(self):
        return f"Урок {self.lesson_number}: {self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}"


class ScheduleTemplate(models.Model):
    """Шаблон расписания для быстрого создания"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField('Название шаблона', max_length=200)
    description = models.TextField('Описание', blank=True)
    
    # Для каких классов шаблон
    grade_number = models.PositiveIntegerField('Номер класса', help_text='Например: 1, 2, 3... 11')
    
    # JSON с данными расписания
    schedule_data = models.JSONField('Данные расписания', help_text='JSON с расписанием')
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_schedule_templates',
        verbose_name='Создал'
    )
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Шаблон расписания'
        verbose_name_plural = 'Шаблоны расписания'
        ordering = ['grade_number', 'name']
    
    def __str__(self):
        return f"{self.name} (Класс {self.grade_number})"
