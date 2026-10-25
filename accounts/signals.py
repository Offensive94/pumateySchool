from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, TeacherProfile, StudentProfile, ParentProfile
from django.utils import timezone


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Автоматически создает профиль при создании пользователя"""
    if created:
        # Генерируем уникальные ID
        if instance.role == 'teacher' or instance.role in ['director', 'deputy_director', 'head_teacher']:
            # Создаем профиль учителя
            employee_id = f"T{instance.id.hex[:8].upper()}"
            TeacherProfile.objects.get_or_create(
                user=instance,
                defaults={
                    'employee_id': employee_id,
                    'hire_date': timezone.now().date(),
                }
            )
        elif instance.role == 'student':
            # Создаем профиль ученика
            student_id = f"S{instance.id.hex[:8].upper()}"
            StudentProfile.objects.get_or_create(
                user=instance,
                defaults={
                    'student_id': student_id,
                    'enrollment_date': timezone.now().date(),
                }
            )
        elif instance.role == 'parent':
            # Создаем профиль родителя
            ParentProfile.objects.get_or_create(
                user=instance,
                defaults={}
            )


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Сохраняет профиль при сохранении пользователя"""
    # Проверяем, изменилась ли роль
    if hasattr(instance, '_state') and not instance._state.adding:
        # Создаем профиль, если его нет
        if instance.role == 'teacher' or instance.role in ['director', 'deputy_director', 'head_teacher']:
            if not hasattr(instance, 'teacher_profile'):
                employee_id = f"T{instance.id.hex[:8].upper()}"
                TeacherProfile.objects.get_or_create(
                    user=instance,
                    defaults={
                        'employee_id': employee_id,
                        'hire_date': timezone.now().date(),
                    }
                )
        elif instance.role == 'student':
            if not hasattr(instance, 'student_profile'):
                student_id = f"S{instance.id.hex[:8].upper()}"
                StudentProfile.objects.get_or_create(
                    user=instance,
                    defaults={
                        'student_id': student_id,
                        'enrollment_date': timezone.now().date(),
                    }
                )
        elif instance.role == 'parent':
            if not hasattr(instance, 'parent_profile'):
                ParentProfile.objects.get_or_create(
                    user=instance,
                    defaults={}
                )
