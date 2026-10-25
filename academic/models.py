from django.db import models
from django.utils import timezone
from accounts.models import User
import uuid


class SchoolClass(models.Model):
    """Модель класса (например, 1А, 2Б и т.д.)"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    grade_number = models.PositiveIntegerField('Номер класса', help_text='Например: 1, 2, 3... 11')
    letter = models.CharField('Буква класса', max_length=5, help_text='Например: А, Б, В')
    
    # Классный руководитель
    class_teacher = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='managed_classes',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Классный руководитель'
    )
    
    # Учебный год
    academic_year = models.CharField('Учебный год', max_length=20, help_text='Например: 2025-2026')
    
    # Дополнительная информация
    room_number = models.CharField('Номер кабинета', max_length=20, blank=True)
    max_students = models.PositiveIntegerField('Максимум учеников', default=30)
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Класс'
        verbose_name_plural = 'Классы'
        ordering = ['grade_number', 'letter']
        unique_together = ['grade_number', 'letter', 'academic_year']
        indexes = [
            models.Index(fields=['grade_number', 'letter']),
            models.Index(fields=['academic_year']),
        ]
    
    def __str__(self):
        return f"{self.grade_number}{self.letter} ({self.academic_year})"
    
    def get_students_count(self):
        """Возвращает количество учеников в классе"""
        return self.students.count()
    
    def has_space(self):
        """Проверяет, есть ли свободные места в классе"""
        return self.get_students_count() < self.max_students


class Subject(models.Model):
    """Модель предмета"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField('Название предмета', max_length=200, unique=True)
    description = models.TextField('Описание', blank=True)
    code = models.CharField('Код предмета', max_length=20, unique=True, help_text='Например: MATH, PHYS, CHEM')
    
    # Для каких классов предназначен предмет
    grade_levels = models.CharField('Классы', max_length=100, help_text='Например: 1-4, 5-9, 10-11', blank=True)
    
    # Количество часов в неделю (по умолчанию)
    hours_per_week = models.PositiveIntegerField('Часов в неделю', default=1)
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['code']),
        ]
    
    def __str__(self):
        return self.name


class TeacherSubject(models.Model):
    """Связь учителя с предметами, которые он ведет"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='teaching_subjects',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Учитель'
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='teachers', verbose_name='Предмет')
    
    # Для каких классов учитель ведет этот предмет
    classes = models.ManyToManyField(SchoolClass, related_name='subject_teachers', verbose_name='Классы')
    
    # Период преподавания
    start_date = models.DateField('Дата начала', default=timezone.now)
    end_date = models.DateField('Дата окончания', null=True, blank=True)
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Предмет учителя'
        verbose_name_plural = 'Предметы учителей'
        unique_together = ['teacher', 'subject']
        indexes = [
            models.Index(fields=['teacher', 'is_active']),
            models.Index(fields=['subject', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.teacher.get_full_name()} - {self.subject.name}"


class StudentClass(models.Model):
    """Связь ученика с классом"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='student_classes',
        limit_choices_to={'role': 'student'},
        verbose_name='Ученик'
    )
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name='students', verbose_name='Класс')
    
    # Период обучения в классе
    enrollment_date = models.DateField('Дата зачисления', default=timezone.now)
    graduation_date = models.DateField('Дата выпуска', null=True, blank=True)
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Ученик в классе'
        verbose_name_plural = 'Ученики в классах'
        unique_together = ['student', 'school_class', 'is_active']
        indexes = [
            models.Index(fields=['student', 'is_active']),
            models.Index(fields=['school_class', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.school_class}"


class Grade(models.Model):
    """Модель оценки"""
    
    GRADE_CHOICES = [
        (1, '1 (Неудовлетворительно)'),
        (2, '2 (Неудовлетворительно)'),
        (3, '3 (Удовлетворительно)'),
        (4, '4 (Хорошо)'),
        (5, '5 (Отлично)'),
    ]
    
    GRADE_TYPE_CHOICES = [
        ('homework', 'Домашняя работа'),
        ('classwork', 'Классная работа'),
        ('test', 'Контрольная работа'),
        ('quiz', 'Самостоятельная работа'),
        ('exam', 'Экзамен'),
        ('project', 'Проект'),
        ('oral', 'Устный ответ'),
        ('practical', 'Практическая работа'),
        ('contour_map', 'Контурная карта'),
        ('verification', 'Проверочная работа'),
        ('dictation', 'Диктант'),
        ('essay', 'Сочинение'),
        ('presentation', 'Презентация'),
        ('lab_work', 'Лабораторная работа'),
        ('other', 'Другое'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='grades',
        limit_choices_to={'role': 'student'},
        verbose_name='Ученик'
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='grades', verbose_name='Предмет')
    teacher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='given_grades',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Учитель'
    )
    
    # Оценка
    grade_value = models.PositiveIntegerField('Оценка', choices=GRADE_CHOICES)
    grade_type = models.CharField('Тип оценки', max_length=20, choices=GRADE_TYPE_CHOICES, default='classwork')
    
    # Дополнительная информация
    topic = models.CharField('Тема', max_length=300, blank=True)
    topic_link = models.ForeignKey(
        'SubjectTopic',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='grades',
        verbose_name='Связь с темой'
    )
    comment = models.TextField('Комментарий', blank=True)
    
    # Дата оценки
    date = models.DateField('Дата', default=timezone.now)
    
    # Вес оценки (для расчета средней)
    weight = models.DecimalField('Вес', max_digits=3, decimal_places=1, default=1.0, help_text='Вес оценки при расчете среднего балла')
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Оценка'
        verbose_name_plural = 'Оценки'
        ordering = ['-date', '-created_at']
        indexes = [
            models.Index(fields=['student', 'subject', 'date']),
            models.Index(fields=['teacher', 'date']),
            models.Index(fields=['date']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.subject.name} - {self.grade_value}"


class Homework(models.Model):
    """Модель домашнего задания"""
    
    STATUS_CHOICES = [
        ('assigned', 'Назначено'),
        ('in_progress', 'В процессе'),
        ('submitted', 'Сдано'),
        ('graded', 'Оценено'),
        ('overdue', 'Просрочено'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='homeworks', verbose_name='Предмет')
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_homeworks',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Учитель'
    )
    
    # Для каких классов задание
    classes = models.ManyToManyField(SchoolClass, related_name='homeworks', verbose_name='Классы')
    
    # Информация о задании
    title = models.CharField('Название', max_length=300)
    description = models.TextField('Описание')
    
    # Файлы
    attachment = models.FileField('Прикрепленный файл', upload_to='homework_attachments/', blank=True, null=True)
    
    # Даты
    assigned_date = models.DateTimeField('Дата назначения', default=timezone.now)
    due_date = models.DateTimeField('Срок сдачи')
    
    # Максимальный балл
    max_grade = models.PositiveIntegerField('Максимальная оценка', default=5)
    
    is_active = models.BooleanField('Активно', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Домашнее задание'
        verbose_name_plural = 'Домашние задания'
        ordering = ['-due_date']
        indexes = [
            models.Index(fields=['teacher', 'subject']),
            models.Index(fields=['due_date']),
        ]
    
    def __str__(self):
        return f"{self.subject.name} - {self.title}"
    
    def is_overdue(self):
        """Проверяет, просрочено ли задание"""
        return timezone.now() > self.due_date


class HomeworkSubmission(models.Model):
    """Модель сдачи домашнего задания учеником"""
    
    STATUS_CHOICES = [
        ('not_submitted', 'Не сдано'),
        ('submitted', 'Сдано'),
        ('graded', 'Оценено'),
        ('returned', 'Возвращено на доработку'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    homework = models.ForeignKey(Homework, on_delete=models.CASCADE, related_name='submissions', verbose_name='Домашнее задание')
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='homework_submissions',
        limit_choices_to={'role': 'student'},
        verbose_name='Ученик'
    )
    
    # Ответ ученика
    answer_text = models.TextField('Ответ', blank=True)
    attachment = models.FileField('Прикрепленный файл', upload_to='homework_submissions/', blank=True, null=True)
    
    # Статус и даты
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='not_submitted')
    submitted_at = models.DateTimeField('Дата сдачи', null=True, blank=True)
    
    # Оценка
    grade = models.ForeignKey(Grade, on_delete=models.SET_NULL, null=True, blank=True, related_name='homework_submission', verbose_name='Оценка')
    teacher_comment = models.TextField('Комментарий учителя', blank=True)
    graded_at = models.DateTimeField('Дата оценивания', null=True, blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Сдача домашнего задания'
        verbose_name_plural = 'Сдачи домашних заданий'
        unique_together = ['homework', 'student']
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['homework', 'student']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.homework.title}"
    
    def is_late(self):
        """Проверяет, сдано ли задание с опозданием"""
        if self.submitted_at:
            return self.submitted_at > self.homework.due_date
        return False


class Attendance(models.Model):
    """Модель посещаемости"""
    
    STATUS_CHOICES = [
        ('present', 'Присутствовал'),
        ('absent', 'Отсутствовал'),
        ('late', 'Опоздал'),
        ('excused', 'Отсутствовал по уважительной причине'),
        ('sick', 'Болел'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='attendance_records',
        limit_choices_to={'role': 'student'},
        verbose_name='Ученик'
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='attendance_records', verbose_name='Предмет')
    teacher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='marked_attendance',
        limit_choices_to={'role__in': ['teacher', 'head_teacher', 'deputy_director', 'director']},
        verbose_name='Учитель'
    )
    
    # Статус посещаемости
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='present')
    
    # Дата и время
    date = models.DateField('Дата', default=timezone.now)
    lesson_number = models.PositiveIntegerField('Номер урока', help_text='Порядковый номер урока в расписании')
    
    # Комментарий
    comment = models.TextField('Комментарий', blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Посещаемость'
        verbose_name_plural = 'Посещаемость'
        unique_together = ['student', 'subject', 'date', 'lesson_number']
        ordering = ['-date', 'lesson_number']
        indexes = [
            models.Index(fields=['student', 'date']),
            models.Index(fields=['subject', 'date']),
            models.Index(fields=['date']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.subject.name} - {self.date} - {self.get_status_display()}"


class SubjectSection(models.Model):
    """Модель раздела предмета (например, I полугодие, II полугодие)"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='sections', verbose_name='Предмет')
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name='subject_sections', verbose_name='Класс')
    
    name = models.CharField('Название раздела', max_length=300, help_text='Например: I полугодие, II полугодие')
    description = models.TextField('Описание', blank=True)
    
    # Порядок отображения
    order = models.PositiveIntegerField('Порядок', default=0, help_text='Порядок отображения раздела')
    
    # Период раздела
    start_date = models.DateField('Дата начала', null=True, blank=True)
    end_date = models.DateField('Дата окончания', null=True, blank=True)
    
    # Итоговая оценка за раздел (может быть рассчитана автоматически или выставлена вручную)
    final_grade_auto = models.BooleanField('Автоматический расчёт итоговой оценки', default=True)
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Раздел предмета'
        verbose_name_plural = 'Разделы предметов'
        ordering = ['subject', 'school_class', 'order']
        unique_together = ['subject', 'school_class', 'name']
        indexes = [
            models.Index(fields=['subject', 'school_class', 'is_active']),
            models.Index(fields=['order']),
        ]
    
    def __str__(self):
        return f"{self.subject.name} - {self.school_class} - {self.name}"
    
    def calculate_final_grade(self, student):
        """Рассчитывает итоговую оценку студента за раздел"""
        topics = self.topics.filter(is_active=True)
        total_weighted = 0
        total_weight = 0
        
        for topic in topics:
            grades = Grade.objects.filter(
                student=student,
                subject=self.subject,
                topic_link=topic
            )
            if grades.exists():
                for grade in grades:
                    total_weighted += grade.grade_value * float(grade.weight)
                    total_weight += float(grade.weight)
        
        if total_weight > 0:
            return round(total_weighted / total_weight)
        return None


class SubjectTopic(models.Model):
    """Модель темы предмета"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    section = models.ForeignKey(SubjectSection, on_delete=models.CASCADE, related_name='topics', verbose_name='Раздел')
    
    name = models.CharField('Название темы', max_length=500)
    description = models.TextField('Описание', blank=True)
    
    # Тип контроля для этой темы
    control_type = models.CharField('Тип контроля', max_length=20, choices=Grade.GRADE_TYPE_CHOICES, default='classwork')
    
    # Порядок отображения
    order = models.PositiveIntegerField('Порядок', default=0, help_text='Порядок отображения темы в разделе')
    
    # Дата проведения
    date = models.DateField('Дата', null=True, blank=True)
    
    is_active = models.BooleanField('Активен', default=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Тема предмета'
        verbose_name_plural = 'Темы предметов'
        ordering = ['section', 'order']
        indexes = [
            models.Index(fields=['section', 'is_active']),
            models.Index(fields=['order']),
        ]
    
    def __str__(self):
        return f"{self.section.name} - {self.name}"


class SectionFinalGrade(models.Model):
    """Модель итоговой оценки за раздел"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    section = models.ForeignKey(SubjectSection, on_delete=models.CASCADE, related_name='final_grades', verbose_name='Раздел')
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='section_final_grades',
        limit_choices_to={'role': 'student'},
        verbose_name='Ученик'
    )
    
    # Итоговая оценка
    grade_value = models.PositiveIntegerField('Оценка', choices=Grade.GRADE_CHOICES)
    
    # Была ли оценка выставлена вручную или рассчитана автоматически
    is_manual = models.BooleanField('Выставлена вручную', default=False)
    
    # Комментарий
    comment = models.TextField('Комментарий', blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Итоговая оценка за раздел'
        verbose_name_plural = 'Итоговые оценки за разделы'
        unique_together = ['section', 'student']
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['section', 'student']),
            models.Index(fields=['student']),
        ]
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.section} - {self.grade_value}"
