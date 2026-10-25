from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.core.validators import RegexValidator
import uuid


class UserManager(BaseUserManager):
    """Менеджер для кастомной модели пользователя"""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email обязателен')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('role', 'director')
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser должен иметь is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser должен иметь is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Кастомная модель пользователя с ролевой системой"""
    
    ROLE_CHOICES = [
        ('director', 'Директор'),
        ('deputy_director', 'Заместитель директора'),
        ('head_teacher', 'Завуч'),
        ('accountant', 'Бухгалтер'),
        ('teacher', 'Учитель'),
        ('student', 'Ученик'),
        ('parent', 'Родитель'),
    ]
    
    GENDER_CHOICES = [
        ('M', 'Мужской'),
        ('F', 'Женский'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField('Email', unique=True, max_length=255)
    username = models.CharField('Имя пользователя', max_length=150, unique=True, blank=True, null=True)
    
    # Личная информация
    first_name = models.CharField('Имя', max_length=100)
    last_name = models.CharField('Фамилия', max_length=100)
    middle_name = models.CharField('Отчество', max_length=100, blank=True)
    date_of_birth = models.DateField('Дата рождения', null=True, blank=True)
    gender = models.CharField('Пол', max_length=1, choices=GENDER_CHOICES, blank=True)
    
    # Контактная информация
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Номер телефона должен быть в формате: '+999999999'. До 15 цифр."
    )
    phone_number = models.CharField('Телефон', validators=[phone_regex], max_length=17, blank=True)
    address = models.TextField('Адрес', blank=True)
    
    # Роль и права
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES, default='student')
    
    # Фото профиля
    avatar = models.ImageField('Фото профиля', upload_to='avatars/', blank=True, null=True)
    
    # Статусы
    is_active = models.BooleanField('Активен', default=True)
    is_staff = models.BooleanField('Персонал', default=False)
    is_verified = models.BooleanField('Верифицирован', default=False)
    
    # Временные метки
    date_joined = models.DateTimeField('Дата регистрации', default=timezone.now)
    last_login = models.DateTimeField('Последний вход', null=True, blank=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    # Дополнительная информация
    bio = models.TextField('О себе', blank=True, max_length=500)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
    
    def get_full_name(self):
        """Возвращает полное имя пользователя"""
        if self.middle_name:
            return f"{self.last_name} {self.first_name} {self.middle_name}"
        return f"{self.last_name} {self.first_name}"
    
    def get_short_name(self):
        """Возвращает краткое имя пользователя"""
        return self.first_name
    
    def is_admin(self):
        """Проверяет, является ли пользователь администратором"""
        return self.role in ['director', 'deputy_director', 'head_teacher']
    
    def is_teacher_role(self):
        """Проверяет, является ли пользователь учителем"""
        return self.role == 'teacher' or self.is_admin()
    
    def is_student_role(self):
        """Проверяет, является ли пользователь учеником"""
        return self.role == 'student'
    
    def is_parent_role(self):
        """Проверяет, является ли пользователь родителем"""
        return self.role == 'parent'
    
    def can_manage_users(self):
        """Может ли пользователь управлять другими пользователями"""
        return self.role in ['director', 'deputy_director', 'head_teacher']
    
    def can_manage_grades(self):
        """Может ли пользователь управлять оценками"""
        return self.role in ['director', 'deputy_director', 'head_teacher', 'teacher']
    
    def can_manage_subjects(self):
        """Может ли пользователь управлять предметами"""
        return self.role in ['director', 'deputy_director', 'head_teacher']
    
    def can_view_all_grades(self):
        """Может ли пользователь видеть все оценки"""
        return self.role in ['director', 'deputy_director', 'head_teacher']


class TeacherProfile(models.Model):
    """Профиль учителя с дополнительной информацией"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    employee_id = models.CharField('Табельный номер', max_length=50, unique=True)
    hire_date = models.DateField('Дата приема на работу')
    specialization = models.CharField('Специализация', max_length=200, blank=True)
    education = models.TextField('Образование', blank=True)
    experience_years = models.PositiveIntegerField('Стаж работы (лет)', default=0)
    
    # Рабочая информация
    office_number = models.CharField('Номер кабинета', max_length=20, blank=True)
    work_phone = models.CharField('Рабочий телефон', max_length=20, blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Профиль учителя'
        verbose_name_plural = 'Профили учителей'
    
    def __str__(self):
        return f"Профиль учителя: {self.user.get_full_name()}"


class StudentProfile(models.Model):
    """Профиль ученика с дополнительной информацией"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField('Номер ученика', max_length=50, unique=True)
    enrollment_date = models.DateField('Дата зачисления')
    
    # Медицинская информация
    blood_type = models.CharField('Группа крови', max_length=10, blank=True)
    allergies = models.TextField('Аллергии', blank=True)
    medical_notes = models.TextField('Медицинские заметки', blank=True)
    
    # Контакты для экстренных случаев
    emergency_contact_name = models.CharField('Контактное лицо', max_length=200, blank=True)
    emergency_contact_phone = models.CharField('Телефон контактного лица', max_length=20, blank=True)
    emergency_contact_relation = models.CharField('Отношение', max_length=100, blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Профиль ученика'
        verbose_name_plural = 'Профили учеников'
    
    def __str__(self):
        return f"Профиль ученика: {self.user.get_full_name()}"


class ParentProfile(models.Model):
    """Профиль родителя"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='parent_profile')
    children = models.ManyToManyField(User, related_name='parents', limit_choices_to={'role': 'student'})
    occupation = models.CharField('Профессия', max_length=200, blank=True)
    workplace = models.CharField('Место работы', max_length=200, blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Профиль родителя'
        verbose_name_plural = 'Профили родителей'
    
    def __str__(self):
        return f"Профиль родителя: {self.user.get_full_name()}"


class Sanction(models.Model):
    """Модель для санкций (замечания, выговоры и т.д.)"""
    
    SANCTION_TYPES = [
        ('warning', 'Замечание'),
        ('reprimand', 'Выговор'),
        ('severe_reprimand', 'Строгий выговор'),
        ('suspension', 'Временное отстранение'),
        ('other', 'Другое'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sanctions', verbose_name='Пользователь')
    sanction_type = models.CharField('Тип санкции', max_length=20, choices=SANCTION_TYPES)
    reason = models.TextField('Причина')
    description = models.TextField('Описание', blank=True)
    
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='issued_sanctions', verbose_name='Выдал')
    issued_at = models.DateTimeField('Дата выдачи', default=timezone.now)
    
    # Для временных санкций
    valid_until = models.DateTimeField('Действует до', null=True, blank=True)
    is_active = models.BooleanField('Активна', default=True)
    
    # Отмена санкции
    revoked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='revoked_sanctions', verbose_name='Отменил')
    revoked_at = models.DateTimeField('Дата отмены', null=True, blank=True)
    revoke_reason = models.TextField('Причина отмены', blank=True)
    
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)
    
    class Meta:
        verbose_name = 'Санкция'
        verbose_name_plural = 'Санкции'
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['issued_at']),
        ]
    
    def __str__(self):
        return f"{self.get_sanction_type_display()} - {self.user.get_full_name()}"
    
    def revoke(self, revoked_by, reason=''):
        """Отменить санкцию"""
        self.is_active = False
        self.revoked_by = revoked_by
        self.revoked_at = timezone.now()
        self.revoke_reason = reason
        self.save()


class AuditLog(models.Model):
    """Модель для аудита действий пользователей"""
    
    ACTION_TYPES = [
        ('create', 'Создание'),
        ('update', 'Обновление'),
        ('delete', 'Удаление'),
        ('login', 'Вход'),
        ('logout', 'Выход'),
        ('view', 'Просмотр'),
        ('export', 'Экспорт'),
        ('import', 'Импорт'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='audit_logs', verbose_name='Пользователь')
    action = models.CharField('Действие', max_length=20, choices=ACTION_TYPES)
    model_name = models.CharField('Модель', max_length=100, blank=True)
    object_id = models.CharField('ID объекта', max_length=100, blank=True)
    description = models.TextField('Описание', blank=True)
    
    # Дополнительные данные
    ip_address = models.GenericIPAddressField('IP адрес', null=True, blank=True)
    user_agent = models.TextField('User Agent', blank=True)
    
    # Изменения (JSON)
    changes = models.JSONField('Изменения', null=True, blank=True)
    
    timestamp = models.DateTimeField('Время', default=timezone.now, db_index=True)
    
    class Meta:
        verbose_name = 'Запись аудита'
        verbose_name_plural = 'Записи аудита'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
            models.Index(fields=['model_name', 'object_id']),
        ]
    
    def __str__(self):
        user_name = self.user.get_full_name() if self.user else 'Неизвестный'
        return f"{user_name} - {self.get_action_display()} - {self.timestamp}"
