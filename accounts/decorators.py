from django.contrib.auth.decorators import login_required
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    """
    Декоратор для проверки роли пользователя
    Использование: @role_required('director', 'head_teacher')
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if request.user.role in roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, 'У вас нет прав для доступа к этой странице.')
            raise PermissionDenied
        return _wrapped_view
    return decorator


def admin_required(view_func):
    """
    Декоратор для проверки административных прав
    (директор, заместитель директора, завуч)
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_admin():
            return view_func(request, *args, **kwargs)
        messages.error(request, 'Требуются административные права.')
        raise PermissionDenied
    return _wrapped_view


def teacher_required(view_func):
    """
    Декоратор для проверки прав учителя
    (учитель или администратор)
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_teacher_role():
            return view_func(request, *args, **kwargs)
        messages.error(request, 'Требуются права учителя.')
        raise PermissionDenied
    return _wrapped_view


def student_required(view_func):
    """
    Декоратор для проверки роли ученика
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_student_role():
            return view_func(request, *args, **kwargs)
        messages.error(request, 'Доступ только для учеников.')
        raise PermissionDenied
    return _wrapped_view


def parent_required(view_func):
    """
    Декоратор для проверки роли родителя
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_parent_role():
            return view_func(request, *args, **kwargs)
        messages.error(request, 'Доступ только для родителей.')
        raise PermissionDenied
    return _wrapped_view


def can_manage_users(view_func):
    """
    Декоратор для проверки прав на управление пользователями
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.can_manage_users():
            return view_func(request, *args, **kwargs)
        messages.error(request, 'У вас нет прав на управление пользователями.')
        raise PermissionDenied
    return _wrapped_view


def can_manage_subjects(view_func):
    """
    Декоратор для проверки прав на управление предметами
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if request.user.can_manage_subjects():
            return view_func(request, *args, **kwargs)
        messages.error(request, 'У вас нет прав на управление предметами.')
        raise PermissionDenied
    return _wrapped_view
