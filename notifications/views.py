from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from accounts.decorators import admin_required
from .models import Notification, Announcement, Message, NotificationSettings
from accounts.models import User


@login_required
def notifications_view(request):
    """Просмотр уведомлений"""
    notifications = request.user.notifications.all().order_by('-created_at')
    
    # Фильтр по типу
    notification_type = request.GET.get('type')
    if notification_type:
        notifications = notifications.filter(notification_type=notification_type)
    
    # Фильтр по статусу
    status = request.GET.get('status')
    if status == 'unread':
        notifications = notifications.filter(is_read=False)
    elif status == 'read':
        notifications = notifications.filter(is_read=True)
    
    # Пагинация (первые 50)
    notifications = notifications[:50]
    
    context = {
        'notifications': notifications,
        'unread_count': request.user.notifications.filter(is_read=False).count(),
    }
    
    return render(request, 'notifications/notifications.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """Отметить уведомление как прочитанное"""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.mark_as_read()
    
    # Если есть ссылка, перенаправляем на нее
    if notification.link:
        return redirect(notification.link)
    
    return redirect('notifications:notifications')


@login_required
def mark_all_read(request):
    """Отметить все уведомления как прочитанные"""
    request.user.notifications.filter(is_read=False).update(is_read=True, read_at=timezone.now())
    messages.success(request, 'Все уведомления отмечены как прочитанные.')
    return redirect('notifications:notifications')


@login_required
def announcements_view(request):
    """Просмотр объявлений"""
    user = request.user
    
    # Базовый запрос
    announcements = Announcement.objects.filter(is_active=True)
    
    # Фильтруем по целевой аудитории
    if user.is_student_role():
        student_class = user.student_classes.filter(is_active=True).first()
        
        announcements = announcements.filter(
            models.Q(target_audience='all') |
            models.Q(target_audience='students') |
            (models.Q(target_audience='specific_class') & models.Q(specific_classes=student_class.school_class if student_class else None)) |
            (models.Q(target_audience='specific_grade') & models.Q(specific_grade_number=student_class.school_class.grade_number if student_class else None))
        )
    elif user.is_teacher_role():
        announcements = announcements.filter(
            models.Q(target_audience='all') |
            models.Q(target_audience='teachers') |
            models.Q(target_audience='staff')
        )
    elif user.is_parent_role():
        announcements = announcements.filter(
            models.Q(target_audience='all') |
            models.Q(target_audience='parents')
        )
    
    announcements = announcements.order_by('-is_pinned', '-published_at')[:30]
    
    context = {
        'announcements': announcements,
    }
    
    return render(request, 'notifications/announcements.html', context)


@login_required
def announcement_detail_view(request, announcement_id):
    """Детали объявления"""
    announcement = get_object_or_404(Announcement, id=announcement_id, is_active=True)
    
    context = {
        'announcement': announcement,
    }
    
    return render(request, 'notifications/announcement_detail.html', context)


@login_required
@admin_required
def create_announcement_view(request):
    """Создание объявления (только для администраторов)"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        target_audience = request.POST.get('target_audience')
        is_important = request.POST.get('is_important') == 'on'
        is_pinned = request.POST.get('is_pinned') == 'on'
        expires_at = request.POST.get('expires_at') or None
        
        announcement = Announcement.objects.create(
            author=request.user,
            title=title,
            content=content,
            target_audience=target_audience,
            is_important=is_important,
            is_pinned=is_pinned,
            expires_at=expires_at
        )
        
        # Обработка файла
        if 'attachment' in request.FILES:
            announcement.attachment = request.FILES['attachment']
            announcement.save()
        
        # Если выбраны конкретные классы
        if target_audience == 'specific_class':
            class_ids = request.POST.getlist('classes')
            for class_id in class_ids:
                from academic.models import SchoolClass
                school_class = SchoolClass.objects.get(id=class_id)
                announcement.specific_classes.add(school_class)
        
        # Если выбрана конкретная параллель
        if target_audience == 'specific_grade':
            announcement.specific_grade_number = request.POST.get('grade_number')
            announcement.save()
        
        # Создаём уведомления для целевой аудитории
        recipients = []
        
        if target_audience == 'all':
            recipients = User.objects.filter(is_active=True).exclude(id=request.user.id)
        elif target_audience == 'students':
            recipients = User.objects.filter(role='student', is_active=True)
        elif target_audience == 'teachers':
            recipients = User.objects.filter(role='teacher', is_active=True)
        elif target_audience == 'parents':
            recipients = User.objects.filter(role='parent', is_active=True)
        elif target_audience == 'staff':
            recipients = User.objects.filter(
                role__in=['director', 'deputy_director', 'head_teacher', 'accountant'],
                is_active=True
            )
        elif target_audience == 'specific_class':
            from academic.models import StudentClass
            class_ids = request.POST.getlist('classes')
            recipients = User.objects.filter(
                student_classes__school_class__id__in=class_ids,
                student_classes__is_active=True,
                role='student',
                is_active=True
            ).distinct()
        elif target_audience == 'specific_grade':
            from academic.models import StudentClass
            grade_number = request.POST.get('grade_number')
            recipients = User.objects.filter(
                student_classes__school_class__grade_number=grade_number,
                student_classes__is_active=True,
                role='student',
                is_active=True
            ).distinct()
        
        # Создаём уведомления
        for recipient in recipients:
            Notification.objects.create(
                recipient=recipient,
                sender=request.user,
                notification_type='announcement',
                title='Новое объявление',
                message=title,
                link=f'/notifications/announcement/{announcement.id}/',
                priority='high' if is_important else 'normal'
            )
        
        messages.success(request, f'Объявление создано и отправлено {recipients.count()} получателям.')
        return redirect('notifications:announcements')
    
    from academic.models import SchoolClass
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    context = {
        'classes': classes,
    }
    
    return render(request, 'notifications/create_announcement.html', context)


@login_required
def messages_view(request):
    """Просмотр сообщений"""
    # Входящие сообщения
    inbox = request.user.received_messages.filter(deleted_by_recipient=False).order_by('-created_at')[:20]
    
    # Исходящие сообщения
    sent = request.user.sent_messages.filter(deleted_by_sender=False).order_by('-created_at')[:20]
    
    # Непрочитанные
    unread_count = request.user.received_messages.filter(is_read=False, deleted_by_recipient=False).count()
    
    context = {
        'inbox': inbox,
        'sent': sent,
        'unread_count': unread_count,
    }
    
    return render(request, 'notifications/messages.html', context)


@login_required
def message_detail_view(request, message_id):
    """Детали сообщения"""
    message = get_object_or_404(Message, id=message_id)
    
    # Проверяем права доступа
    if message.recipient != request.user and message.sender != request.user:
        messages.error(request, 'Доступ запрещен.')
        return redirect('notifications:messages')
    
    # Отмечаем как прочитанное, если это получатель
    if message.recipient == request.user:
        message.mark_as_read()
    
    context = {
        'message': message,
    }
    
    return render(request, 'notifications/message_detail.html', context)


@login_required
def send_message_view(request):
    """Отправка сообщения"""
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient')
        subject = request.POST.get('subject')
        body = request.POST.get('body')
        reply_to_id = request.POST.get('reply_to')
        
        recipient = get_object_or_404(User, id=recipient_id)
        
        reply_to = None
        if reply_to_id:
            reply_to = Message.objects.get(id=reply_to_id)
        
        message = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            subject=subject,
            body=body,
            reply_to=reply_to
        )
        
        # Обработка файла
        if 'attachment' in request.FILES:
            message.attachment = request.FILES['attachment']
            message.save()
        
        # Создаем уведомление для получателя
        Notification.objects.create(
            recipient=recipient,
            sender=request.user,
            notification_type='message',
            title='Новое сообщение',
            message=f'{request.user.get_full_name()} отправил(а) вам сообщение: {subject}',
            link=f'/notifications/message/{message.id}/',
            related_object_type='Message',
            related_object_id=str(message.id)
        )
        
        messages.success(request, 'Сообщение отправлено.')
        return redirect('notifications:messages')
    
    # GET запрос
    recipient_id = request.GET.get('to')
    reply_to_id = request.GET.get('reply_to')
    
    recipient = None
    reply_to = None
    
    if recipient_id:
        recipient = get_object_or_404(User, id=recipient_id)
    
    if reply_to_id:
        reply_to = get_object_or_404(Message, id=reply_to_id)
        recipient = reply_to.sender
    
    # Список пользователей для отправки
    users = User.objects.filter(is_active=True).exclude(id=request.user.id).order_by('last_name', 'first_name')
    
    context = {
        'users': users,
        'recipient': recipient,
        'reply_to': reply_to,
    }
    
    return render(request, 'notifications/send_message.html', context)


@login_required
def notification_settings_view(request):
    """Настройки уведомлений"""
    settings, created = NotificationSettings.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        settings.notify_new_grade = request.POST.get('notify_new_grade') == 'on'
        settings.notify_new_homework = request.POST.get('notify_new_homework') == 'on'
        settings.notify_homework_due = request.POST.get('notify_homework_due') == 'on'
        settings.notify_homework_graded = request.POST.get('notify_homework_graded') == 'on'
        settings.notify_attendance = request.POST.get('notify_attendance') == 'on'
        settings.notify_schedule_change = request.POST.get('notify_schedule_change') == 'on'
        settings.notify_announcements = request.POST.get('notify_announcements') == 'on'
        settings.notify_sanctions = request.POST.get('notify_sanctions') == 'on'
        settings.notify_messages = request.POST.get('notify_messages') == 'on'
        
        settings.email_notifications = request.POST.get('email_notifications') == 'on'
        settings.email_digest = request.POST.get('email_digest') == 'on'
        settings.email_digest_frequency = request.POST.get('email_digest_frequency', 'daily')
        
        settings.save()
        
        messages.success(request, 'Настройки уведомлений сохранены.')
        return redirect('notifications:notification_settings')
    
    context = {
        'settings': settings,
    }
    
    return render(request, 'notifications/notification_settings.html', context)


@login_required
@admin_required
def edit_announcement_view(request, announcement_id):
    """Редактирование объявления"""
    announcement = get_object_or_404(Announcement, id=announcement_id)
    
    if request.method == 'POST':
        announcement.title = request.POST.get('title')
        announcement.content = request.POST.get('content')
        announcement.target_audience = request.POST.get('target_audience')
        announcement.is_important = request.POST.get('is_important') == 'on'
        announcement.is_pinned = request.POST.get('is_pinned') == 'on'
        announcement.expires_at = request.POST.get('expires_at') or None
        
        # Обработка файла
        if 'attachment' in request.FILES:
            announcement.attachment = request.FILES['attachment']
        
        announcement.save()
        
        # Обновляем классы для specific_class
        if announcement.target_audience == 'specific_class':
            announcement.specific_classes.clear()
            class_ids = request.POST.getlist('classes')
            for class_id in class_ids:
                from academic.models import SchoolClass
                school_class = SchoolClass.objects.get(id=class_id)
                announcement.specific_classes.add(school_class)
        
        # Обновляем параллель для specific_grade
        if announcement.target_audience == 'specific_grade':
            announcement.specific_grade_number = request.POST.get('grade_number')
            announcement.save()
        
        messages.success(request, 'Объявление успешно обновлено.')
        return redirect('notifications:announcement_detail', announcement_id=announcement.id)
    
    from academic.models import SchoolClass
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    context = {
        'announcement': announcement,
        'classes': classes,
    }
    
    return render(request, 'notifications/edit_announcement.html', context)


@login_required
@admin_required
def delete_announcement_view(request, announcement_id):
    """Удаление объявления"""
    announcement = get_object_or_404(Announcement, id=announcement_id)
    
    if request.method == 'POST':
        announcement.is_active = False
        announcement.save()
        
        messages.success(request, 'Объявление успешно удалено.')
        return redirect('notifications:announcements')
    
    return redirect('notifications:announcements')


# Импорт для фильтрации
from django.db import models
