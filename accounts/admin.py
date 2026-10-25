from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import User, TeacherProfile, StudentProfile, ParentProfile, Sanction, AuditLog


class TeacherProfileInline(admin.StackedInline):
    """Inline для профиля учителя"""
    model = TeacherProfile
    can_delete = False
    verbose_name_plural = 'Профиль учителя'
    fk_name = 'user'
    fields = ('employee_id', 'hire_date', 'specialization', 'education', 'experience_years', 'office_number', 'work_phone')


class StudentProfileInline(admin.StackedInline):
    """Inline для профиля ученика"""
    model = StudentProfile
    can_delete = False
    verbose_name_plural = 'Профиль ученика'
    fk_name = 'user'
    fields = ('student_id', 'enrollment_date', 'blood_type', 'allergies', 'medical_notes', 'emergency_contact_name', 'emergency_contact_phone', 'emergency_contact_relation')


class ParentProfileInline(admin.StackedInline):
    """Inline для профиля родителя"""
    model = ParentProfile
    can_delete = False
    verbose_name_plural = 'Профиль родителя'
    fk_name = 'user'
    filter_horizontal = ['children']


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Админ-панель для пользователей"""
    
    list_display = ['email', 'get_full_name', 'role', 'is_active', 'is_verified', 'date_joined']
    list_filter = ['role', 'is_active', 'is_verified', 'is_staff', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name', 'middle_name', 'phone_number']
    ordering = ['-date_joined']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('email', 'username', 'password')
        }),
        ('Личные данные', {
            'fields': ('first_name', 'last_name', 'middle_name', 'date_of_birth', 'gender', 'avatar', 'bio')
        }),
        ('Контактная информация', {
            'fields': ('phone_number', 'address')
        }),
        ('Роль и права', {
            'fields': ('role', 'is_active', 'is_verified', 'is_staff', 'is_superuser')
        }),
        ('Группы и права доступа', {
            'fields': ('groups', 'user_permissions'),
            'classes': ('collapse',)
        }),
        ('Важные даты', {
            'fields': ('last_login', 'date_joined')
        }),
    )
    
    add_fieldsets = (
        ('Создание пользователя', {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'role', 'password1', 'password2'),
        }),
    )
    
    readonly_fields = ['date_joined', 'last_login']
    
    def get_inline_instances(self, request, obj=None):
        """Показываем inline только для соответствующих ролей"""
        if not obj:
            return []
        
        inlines = []
        if obj.role in ['teacher', 'director', 'deputy_director', 'head_teacher']:
            inlines.append(TeacherProfileInline(self.model, self.admin_site))
        elif obj.role == 'student':
            inlines.append(StudentProfileInline(self.model, self.admin_site))
        elif obj.role == 'parent':
            inlines.append(ParentProfileInline(self.model, self.admin_site))
        
        return inlines


@admin.register(Sanction)
class SanctionAdmin(admin.ModelAdmin):
    """Админ-панель для санкций"""
    
    list_display = ['user', 'sanction_type', 'issued_by', 'issued_at', 'is_active', 'valid_until']
    list_filter = ['sanction_type', 'is_active', 'issued_at']
    search_fields = ['user__first_name', 'user__last_name', 'reason', 'description']
    raw_id_fields = ['user', 'issued_by', 'revoked_by']
    date_hierarchy = 'issued_at'
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('user', 'sanction_type', 'reason', 'description')
        }),
        ('Выдача санкции', {
            'fields': ('issued_by', 'issued_at', 'valid_until', 'is_active')
        }),
        ('Отмена санкции', {
            'fields': ('revoked_by', 'revoked_at', 'revoke_reason'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['issued_at', 'revoked_at']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Админ-панель для логов аудита"""
    
    list_display = ['user', 'action', 'model_name', 'object_id', 'timestamp', 'ip_address']
    list_filter = ['action', 'model_name', 'timestamp']
    search_fields = ['user__first_name', 'user__last_name', 'description', 'ip_address']
    date_hierarchy = 'timestamp'
    readonly_fields = ['user', 'action', 'model_name', 'object_id', 'description', 'ip_address', 'user_agent', 'changes', 'timestamp']
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
