from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.cache import cache
from django.utils import timezone
from .models import User, AuditLog
from .decorators import admin_required
import logging

logger = logging.getLogger('accounts')


def login_view(request):
    """Вход в систему"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        # Проверяем количество попыток входа
        ip = get_client_ip(request)
        cache_key = f'login_attempts_{ip}'
        attempts = cache.get(cache_key, 0)
        
        if attempts >= 5:
            messages.error(request, 'Слишком много попыток входа. Попробуйте через 15 минут.')
            return render(request, 'accounts/login.html')
        
        user = authenticate(request, email=email, password=password)
        
        if user is not None:
            if user.is_active:
                login(request, user)
                
                # Сбрасываем счетчик попыток
                cache.delete(cache_key)
                
                # Логируем вход
                AuditLog.objects.create(
                    user=user,
                    action='login',
                    description='Успешный вход в систему',
                    ip_address=ip,
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
                )
                
                messages.success(request, f'Добро пожаловать, {user.get_full_name()}!')
                
                # Перенаправляем на нужную страницу в зависимости от роли
                next_url = request.GET.get('next', 'dashboard')
                return redirect(next_url)
            else:
                messages.error(request, 'Ваш аккаунт деактивирован.')
        else:
            # Увеличиваем счетчик неудачных попыток
            cache.set(cache_key, attempts + 1, 900)  # 15 минут
            messages.error(request, 'Неверный email или пароль.')
            
            # Логируем неудачную попытку
            logger.warning(f'Failed login attempt for email: {email} from IP: {ip}')
    
    return render(request, 'accounts/login.html')


@login_required
def logout_view(request):
    """Выход из системы"""
    # Логируем выход
    AuditLog.objects.create(
        user=request.user,
        action='logout',
        description='Выход из системы',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
    )
    
    logout(request)
    messages.success(request, 'Вы успешно вышли из системы.')
    return redirect('accounts:login')


@login_required
def profile_view(request):
    """Просмотр профиля пользователя"""
    user = request.user
    
    context = {
        'user': user,
    }
    
    # Добавляем дополнительную информацию в зависимости от роли
    if user.is_teacher_role():
        context['teacher_profile'] = getattr(user, 'teacher_profile', None)
        context['teaching_subjects'] = user.teaching_subjects.filter(is_active=True)
    elif user.is_student_role():
        context['student_profile'] = getattr(user, 'student_profile', None)
        context['student_class'] = user.student_classes.filter(is_active=True).first()
    elif user.is_parent_role():
        context['parent_profile'] = getattr(user, 'parent_profile', None)
    
    return render(request, 'accounts/profile.html', context)


@login_required
def profile_edit_view(request):
    """Редактирование профиля пользователя"""
    user = request.user
    
    if request.method == 'POST':
        # Обновляем основную информацию
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.middle_name = request.POST.get('middle_name', user.middle_name)
        user.phone_number = request.POST.get('phone_number', user.phone_number)
        user.address = request.POST.get('address', user.address)
        user.bio = request.POST.get('bio', user.bio)
        
        # Обработка загрузки аватара
        if 'avatar' in request.FILES:
            user.avatar = request.FILES['avatar']
        
        user.save()
        
        # Логируем изменение
        AuditLog.objects.create(
            user=user,
            action='update',
            model_name='User',
            object_id=str(user.id),
            description='Обновление профиля',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
        
        messages.success(request, 'Профиль успешно обновлен.')
        return redirect('accounts:profile')
    
    return render(request, 'accounts/profile_edit.html', {'user': user})


@login_required
def change_password_view(request):
    """Смена пароля"""
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        # Проверяем старый пароль
        if not request.user.check_password(old_password):
            messages.error(request, 'Неверный текущий пароль.')
            return render(request, 'accounts/change_password.html')
        
        # Проверяем совпадение новых паролей
        if new_password != confirm_password:
            messages.error(request, 'Новые пароли не совпадают.')
            return render(request, 'accounts/change_password.html')
        
        # Проверяем длину пароля
        if len(new_password) < 8:
            messages.error(request, 'Пароль должен содержать минимум 8 символов.')
            return render(request, 'accounts/change_password.html')
        
        # Устанавливаем новый пароль
        request.user.set_password(new_password)
        request.user.save()
        
        # Логируем смену пароля
        AuditLog.objects.create(
            user=request.user,
            action='update',
            model_name='User',
            object_id=str(request.user.id),
            description='Смена пароля',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
        
        # Повторно авторизуем пользователя
        login(request, request.user)
        
        messages.success(request, 'Пароль успешно изменен.')
        return redirect('accounts:profile')
    
    return render(request, 'accounts/change_password.html')


@login_required
def dashboard_view(request):
    """Главная панель управления"""
    user = request.user
    
    context = {
        'user': user,
    }
    
    # Получаем непрочитанные уведомления
    context['unread_notifications'] = user.notifications.filter(is_read=False).order_by('-created_at')[:5]
    context['unread_count'] = user.notifications.filter(is_read=False).count()
    
    # Данные в зависимости от роли
    if user.is_admin():
        # Статистика для администраторов
        from academic.models import SchoolClass, Grade, Homework
        from django.db.models import Count
        
        context['total_students'] = User.objects.filter(role='student', is_active=True).count()
        context['total_teachers'] = User.objects.filter(role='teacher', is_active=True).count()
        context['total_classes'] = SchoolClass.objects.filter(is_active=True).count()
        context['recent_grades'] = Grade.objects.select_related('student', 'subject', 'teacher').order_by('-created_at')[:10]
        
    elif user.is_teacher_role():
        # Данные для учителей
        from academic.models import Grade, Homework, Attendance
        
        context['my_subjects'] = user.teaching_subjects.filter(is_active=True)
        context['recent_homeworks'] = Homework.objects.filter(teacher=user, is_active=True).order_by('-due_date')[:5]
        context['pending_submissions'] = user.created_homeworks.filter(
            submissions__status='submitted'
        ).distinct().count()
        
    elif user.is_student_role():
        # Данные для учеников
        from academic.models import Grade, Homework, HomeworkSubmission
        
        context['my_class'] = user.student_classes.filter(is_active=True).first()
        context['recent_grades'] = user.grades.select_related('subject', 'teacher').order_by('-date')[:10]
        context['pending_homeworks'] = HomeworkSubmission.objects.filter(
            student=user,
            status='not_submitted',
            homework__due_date__gte=timezone.now()
        ).select_related('homework', 'homework__subject')[:5]
        
    elif user.is_parent_role():
        # Данные для родителей
        parent_profile = getattr(user, 'parent_profile', None)
        if parent_profile:
            children = parent_profile.children.all()
            context['children'] = children
            
            # Последние оценки детей
            from academic.models import Grade
            context['children_grades'] = Grade.objects.filter(
                student__in=children
            ).select_related('student', 'subject', 'teacher').order_by('-date')[:10]
    
    return render(request, 'accounts/dashboard.html', context)


def get_client_ip(request):
    """Получает IP адрес клиента"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
