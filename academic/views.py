from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count, Q
from django.db import models
from django.utils import timezone
from accounts.decorators import admin_required, teacher_required, student_required
from accounts.models import User, AuditLog
from .models import (
    SchoolClass, Subject, TeacherSubject, StudentClass,
    Grade, Homework, HomeworkSubmission, Attendance
)
from notifications.models import Notification
import logging

logger = logging.getLogger('academic')


@login_required
@admin_required
def manage_classes_view(request):
    """Управление классами (только для администраторов)"""
    classes = SchoolClass.objects.all().select_related('class_teacher').order_by('grade_number', 'letter')
    
    context = {
        'classes': classes,
    }
    
    return render(request, 'academic/manage_classes.html', context)


@login_required
@admin_required
def manage_subjects_view(request):
    """Управление предметами (только для администраторов)"""
    subjects = Subject.objects.all().order_by('name')
    
    context = {
        'subjects': subjects,
    }
    
    return render(request, 'academic/manage_subjects.html', context)


@login_required
@teacher_required
def my_subjects_view(request):
    """Мои предметы (для учителей)"""
    teacher_subjects = request.user.teaching_subjects.filter(is_active=True).select_related('subject')
    
    context = {
        'teacher_subjects': teacher_subjects,
    }
    
    return render(request, 'academic/my_subjects.html', context)


@login_required
@teacher_required
def subject_grades_view(request, subject_id):
    """Просмотр и управление оценками по предмету"""
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Проверяем, что учитель ведет этот предмет
    if not request.user.is_admin():
        teacher_subject = request.user.teaching_subjects.filter(subject=subject, is_active=True).first()
        if not teacher_subject:
            messages.error(request, 'У вас нет доступа к этому предмету.')
            return redirect('academic:my_subjects')
    
    # Получаем классы, в которых ведется этот предмет
    if request.user.is_admin():
        classes = SchoolClass.objects.filter(is_active=True)
    else:
        teacher_subject = request.user.teaching_subjects.filter(subject=subject, is_active=True).first()
        classes = teacher_subject.classes.filter(is_active=True) if teacher_subject else []
    
    # Фильтр по классу
    selected_class_id = request.GET.get('class')
    if selected_class_id:
        selected_class = get_object_or_404(SchoolClass, id=selected_class_id)
        students = User.objects.filter(
            student_classes__school_class=selected_class,
            student_classes__is_active=True,
            role='student'
        ).distinct()
        
        # Получаем оценки
        grades = Grade.objects.filter(
            subject=subject,
            student__in=students
        ).select_related('student', 'teacher').order_by('-date')
    else:
        selected_class = None
        students = []
        grades = []
    
    context = {
        'subject': subject,
        'classes': classes,
        'selected_class': selected_class,
        'students': students,
        'grades': grades,
    }
    
    return render(request, 'academic/subject_grades.html', context)


@login_required
@teacher_required
def add_grade_view(request, student_id, subject_id):
    """Добавление оценки"""
    student = get_object_or_404(User, id=student_id, role='student')
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Проверяем права доступа
    if not request.user.is_admin():
        teacher_subject = request.user.teaching_subjects.filter(subject=subject, is_active=True).first()
        if not teacher_subject:
            messages.error(request, 'У вас нет прав на выставление оценок по этому предмету.')
            return redirect('academic:my_subjects')
    
    if request.method == 'POST':
        grade_value = request.POST.get('grade_value')
        grade_type = request.POST.get('grade_type')
        topic = request.POST.get('topic', '')
        comment = request.POST.get('comment', '')
        date = request.POST.get('date', timezone.now().date())
        weight = request.POST.get('weight', 1.0)
        
        # Создаем оценку
        grade = Grade.objects.create(
            student=student,
            subject=subject,
            teacher=request.user,
            grade_value=grade_value,
            grade_type=grade_type,
            topic=topic,
            comment=comment,
            date=date,
            weight=weight
        )
        
        # Создаем уведомление для ученика
        Notification.objects.create(
            recipient=student,
            sender=request.user,
            notification_type='grade',
            title='Новая оценка',
            message=f'Вы получили оценку {grade_value} по предмету {subject.name}',
            link=f'/academic/diary/',
            related_object_type='Grade',
            related_object_id=str(grade.id)
        )
        
        # Уведомление для родителей
        if hasattr(student, 'parents'):
            for parent in student.parents.all():
                Notification.objects.create(
                    recipient=parent,
                    sender=request.user,
                    notification_type='grade',
                    title='Новая оценка ребенка',
                    message=f'{student.get_full_name()} получил(а) оценку {grade_value} по предмету {subject.name}',
                    link=f'/academic/student/{student.id}/grades/',
                    related_object_type='Grade',
                    related_object_id=str(grade.id)
                )
        
        # Логируем действие
        AuditLog.objects.create(
            user=request.user,
            action='create',
            model_name='Grade',
            object_id=str(grade.id),
            description=f'Выставлена оценка {grade_value} ученику {student.get_full_name()} по предмету {subject.name}',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
        
        messages.success(request, 'Оценка успешно добавлена.')
        return redirect('academic:subject_grades', subject_id=subject.id)
    
    context = {
        'student': student,
        'subject': subject,
    }
    
    return render(request, 'academic/add_grade.html', context)


@login_required
def diary_view(request):
    """Электронный дневник"""
    user = request.user
    
    if user.is_admin():
        # Дневник для администраторов - показываем все оценки
        from django.db.models import Count, Avg
        
        # Получаем статистику по классам
        classes = SchoolClass.objects.filter(is_active=True).annotate(
            students_count=Count('students', filter=models.Q(students__is_active=True))
        ).order_by('grade_number', 'letter')
        
        # Последние оценки по всей школе
        recent_grades = Grade.objects.select_related('student', 'subject', 'teacher').order_by('-date')[:50]
        
        # Статистика по предметам
        subjects = Subject.objects.filter(is_active=True).annotate(
            avg_grade=Avg('grades__grade_value')
        )
        
        context = {
            'classes': classes,
            'recent_grades': recent_grades,
            'subjects': subjects,
        }
        
        return render(request, 'academic/diary_admin.html', context)
    
    elif user.is_student_role():
        # Дневник ученика
        student = user
        
        # Получаем класс ученика
        student_class = user.student_classes.filter(is_active=True).first()
        
        # Получаем оценки
        grades = user.grades.select_related('subject', 'teacher').order_by('-date')
        
        # Группируем оценки по предметам
        subjects_grades = {}
        for grade in grades:
            if grade.subject not in subjects_grades:
                subjects_grades[grade.subject] = []
            subjects_grades[grade.subject].append(grade)
        
        # Вычисляем средний балл по каждому предмету
        subjects_avg = {}
        for subject, subject_grades in subjects_grades.items():
            total_weighted = sum(g.grade_value * float(g.weight) for g in subject_grades)
            total_weight = sum(float(g.weight) for g in subject_grades)
            avg = total_weighted / total_weight if total_weight > 0 else 0
            subjects_avg[subject] = round(avg, 2)
        
        context = {
            'student': student,
            'student_class': student_class,
            'subjects_grades': subjects_grades,
            'subjects_avg': subjects_avg,
            'grades': grades[:20],  # Последние 20 оценок
        }
        
        return render(request, 'academic/diary_student.html', context)
    
    elif user.is_parent_role():
        # Дневник родителя (выбор ребенка)
        parent_profile = getattr(user, 'parent_profile', None)
        if not parent_profile:
            messages.error(request, 'Профиль родителя не найден.')
            return redirect('dashboard')
        
        children = parent_profile.children.all()
        
        # Если выбран конкретный ребенок
        selected_child_id = request.GET.get('child')
        if selected_child_id:
            selected_child = get_object_or_404(User, id=selected_child_id, role='student')
            
            # Проверяем, что это действительно ребенок этого родителя
            if selected_child not in children:
                messages.error(request, 'Доступ запрещен.')
                return redirect('academic:diary')
            
            # Получаем оценки ребенка
            grades = selected_child.grades.select_related('subject', 'teacher').order_by('-date')
            
            # Группируем оценки по предметам
            subjects_grades = {}
            for grade in grades:
                if grade.subject not in subjects_grades:
                    subjects_grades[grade.subject] = []
                subjects_grades[grade.subject].append(grade)
            
            # Вычисляем средний балл
            subjects_avg = {}
            for subject, subject_grades in subjects_grades.items():
                total_weighted = sum(g.grade_value * float(g.weight) for g in subject_grades)
                total_weight = sum(float(g.weight) for g in subject_grades)
                avg = total_weighted / total_weight if total_weight > 0 else 0
                subjects_avg[subject] = round(avg, 2)
            
            context = {
                'children': children,
                'selected_child': selected_child,
                'subjects_grades': subjects_grades,
                'subjects_avg': subjects_avg,
                'grades': grades[:20],
            }
            
            return render(request, 'academic/diary_parent.html', context)
        else:
            context = {
                'children': children,
            }
            return render(request, 'academic/diary_parent.html', context)
    
    else:
        messages.error(request, 'Доступ к дневнику недоступен для вашей роли.')
        return redirect('dashboard')


@login_required
@teacher_required
def my_homeworks_view(request):
    """Мои домашние задания (для учителей)"""
    homeworks = request.user.created_homeworks.filter(is_active=True).select_related('subject').order_by('-due_date')
    
    context = {
        'homeworks': homeworks,
    }
    
    return render(request, 'academic/my_homeworks.html', context)


@login_required
@teacher_required
def create_homework_view(request):
    """Создание домашнего задания"""
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        title = request.POST.get('title')
        description = request.POST.get('description')
        due_date = request.POST.get('due_date')
        class_ids = request.POST.getlist('classes')
        max_grade = request.POST.get('max_grade', 5)
        
        subject = get_object_or_404(Subject, id=subject_id)
        
        # Проверяем права
        if not request.user.is_admin():
            teacher_subject = request.user.teaching_subjects.filter(subject=subject, is_active=True).first()
            if not teacher_subject:
                messages.error(request, 'У вас нет прав на создание заданий по этому предмету.')
                return redirect('academic:my_homeworks')
        
        # Создаем домашнее задание
        homework = Homework.objects.create(
            subject=subject,
            teacher=request.user,
            title=title,
            description=description,
            due_date=due_date,
            max_grade=max_grade
        )
        
        # Добавляем классы
        for class_id in class_ids:
            school_class = SchoolClass.objects.get(id=class_id)
            homework.classes.add(school_class)
        
        # Обработка файла
        if 'attachment' in request.FILES:
            homework.attachment = request.FILES['attachment']
            homework.save()
        
        # Создаем записи о сдаче для всех учеников
        for school_class in homework.classes.all():
            students = User.objects.filter(
                student_classes__school_class=school_class,
                student_classes__is_active=True,
                role='student'
            )
            
            for student in students:
                HomeworkSubmission.objects.create(
                    homework=homework,
                    student=student,
                    status='not_submitted'
                )
                
                # Уведомление ученику
                Notification.objects.create(
                    recipient=student,
                    sender=request.user,
                    notification_type='homework',
                    title='Новое домашнее задание',
                    message=f'Новое задание по предмету {subject.name}: {title}',
                    link=f'/academic/homework/{homework.id}/',
                    related_object_type='Homework',
                    related_object_id=str(homework.id)
                )
        
        messages.success(request, 'Домашнее задание успешно создано.')
        return redirect('academic:my_homeworks')
    
    # GET запрос
    my_subjects = request.user.teaching_subjects.filter(is_active=True).select_related('subject')
    
    # Получаем классы для каждого предмета
    subjects_classes = {}
    for ts in my_subjects:
        subjects_classes[ts.subject] = ts.classes.filter(is_active=True)
    
    context = {
        'my_subjects': my_subjects,
        'subjects_classes': subjects_classes,
    }
    
    return render(request, 'academic/create_homework.html', context)


@login_required
def homework_detail_view(request, homework_id):
    """Детали домашнего задания"""
    homework = get_object_or_404(Homework, id=homework_id)
    
    user = request.user
    
    if user.is_teacher_role():
        # Для учителя - показываем все сдачи
        submissions = homework.submissions.select_related('student').order_by('status', '-submitted_at')
        
        context = {
            'homework': homework,
            'submissions': submissions,
        }
        
        return render(request, 'academic/homework_detail_teacher.html', context)
    
    elif user.is_student_role():
        # Для ученика - показываем его сдачу
        submission = homework.submissions.filter(student=user).first()
        
        context = {
            'homework': homework,
            'submission': submission,
        }
        
        return render(request, 'academic/homework_detail_student.html', context)
    
    else:
        messages.error(request, 'Доступ запрещен.')
        return redirect('dashboard')


def get_client_ip(request):
    """Получает IP адрес клиента"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
    
@login_required
@teacher_required
def subject_grades_select_view(request):
    """Страница выбора предмета для просмотра оценок"""

    teacher_subjects = request.user.teaching_subjects.filter(
        is_active=True
    ).select_related('subject')

    context = {
        'teacher_subjects': teacher_subjects
    }

    return render(request, 'academic/subject_grades_select.html', context)


@login_required
@teacher_required
def edit_grade_view(request, grade_id):
    """Редактирование оценки"""
    grade = get_object_or_404(Grade, id=grade_id)
    
    # Проверяем права доступа
    if not request.user.is_admin() and grade.teacher != request.user:
        messages.error(request, 'У вас нет прав на редактирование этой оценки.')
        return redirect('academic:my_subjects')
    
    if request.method == 'POST':
        grade.grade_value = request.POST.get('grade_value')
        grade.grade_type = request.POST.get('grade_type')
        grade.topic = request.POST.get('topic', '')
        grade.comment = request.POST.get('comment', '')
        grade.date = request.POST.get('date', grade.date)
        grade.weight = request.POST.get('weight', 1.0)
        grade.save()
        
        # Логируем действие
        AuditLog.objects.create(
            user=request.user,
            action='update',
            model_name='Grade',
            object_id=str(grade.id),
            description=f'Изменена оценка для ученика {grade.student.get_full_name()} по предмету {grade.subject.name}',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
        
        messages.success(request, 'Оценка успешно обновлена.')
        return redirect('academic:subject_grades', subject_id=grade.subject.id)
    
    context = {
        'grade': grade,
    }
    
    return render(request, 'academic/edit_grade.html', context)


@login_required
@teacher_required
def delete_grade_view(request, grade_id):
    """Удаление оценки"""
    grade = get_object_or_404(Grade, id=grade_id)
    
    # Проверяем права доступа
    if not request.user.is_admin() and grade.teacher != request.user:
        messages.error(request, 'У вас нет прав на удаление этой оценки.')
        return redirect('academic:my_subjects')
    
    if request.method == 'POST':
        subject_id = grade.subject.id
        student_name = grade.student.get_full_name()
        subject_name = grade.subject.name
        
        # Логируем действие перед удалением
        AuditLog.objects.create(
            user=request.user,
            action='delete',
            model_name='Grade',
            object_id=str(grade.id),
            description=f'Удалена оценка {grade.grade_value} для ученика {student_name} по предмету {subject_name}',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
        )
        
        grade.delete()
        
        messages.success(request, 'Оценка успешно удалена.')
        return redirect('academic:subject_grades', subject_id=subject_id)
    
    return redirect('academic:my_subjects')


@login_required
@teacher_required
def manage_sections_view(request, subject_id, class_id):
    """Управление разделами предмета для класса"""
    subject = get_object_or_404(Subject, id=subject_id)
    school_class = get_object_or_404(SchoolClass, id=class_id)
    
    # Проверяем права доступа
    if not request.user.is_admin():
        teacher_subject = request.user.teaching_subjects.filter(
            subject=subject,
            classes=school_class,
            is_active=True
        ).first()
        if not teacher_subject:
            messages.error(request, 'У вас нет доступа к этому предмету.')
            return redirect('academic:my_subjects')
    
    from .models import SubjectSection
    sections = SubjectSection.objects.filter(
        subject=subject,
        school_class=school_class,
        is_active=True
    ).order_by('order')
    
    context = {
        'subject': subject,
        'school_class': school_class,
        'sections': sections,
    }
    
    return render(request, 'academic/manage_sections.html', context)


@login_required
@teacher_required
def create_section_view(request):
    """Создание раздела предмета"""
    if request.method == 'POST':
        subject_id = request.POST.get('subject_id')
        class_id = request.POST.get('class_id')
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        order = request.POST.get('order', 0)
        
        from .models import SubjectSection
        subject = Subject.objects.get(id=subject_id)
        school_class = SchoolClass.objects.get(id=class_id)
        
        SubjectSection.objects.create(
            subject=subject,
            school_class=school_class,
            name=name,
            description=description,
            order=order
        )
        
        messages.success(request, f'Раздел "{name}" создан')
        return redirect('academic:manage_sections', subject_id=subject_id, class_id=class_id)
    
    return redirect('academic:my_subjects')


@login_required
@teacher_required
def edit_section_view(request, section_id):
    """Редактирование раздела"""
    from .models import SubjectSection
    section = get_object_or_404(SubjectSection, id=section_id)
    
    if request.method == 'POST':
        section.name = request.POST.get('name')
        section.description = request.POST.get('description', '')
        section.order = request.POST.get('order', 0)
        section.save()
        
        messages.success(request, 'Раздел обновлён')
        return redirect('academic:manage_sections', subject_id=section.subject.id, class_id=section.school_class.id)
    
    context = {
        'section': section,
    }
    
    return render(request, 'academic/edit_section.html', context)


@login_required
@teacher_required
def delete_section_view(request, section_id):
    """Удаление раздела"""
    from .models import SubjectSection
    section = get_object_or_404(SubjectSection, id=section_id)
    
    if request.method == 'POST':
        subject_id = section.subject.id
        class_id = section.school_class.id
        section.is_active = False
        section.save()
        
        messages.success(request, 'Раздел удалён')
        return redirect('academic:manage_sections', subject_id=subject_id, class_id=class_id)
    
    return redirect('academic:my_subjects')


@login_required
@teacher_required
def manage_topics_view(request, section_id):
    """Управление темами раздела"""
    from .models import SubjectSection, SubjectTopic
    section = get_object_or_404(SubjectSection, id=section_id)
    
    topics = SubjectTopic.objects.filter(
        section=section,
        is_active=True
    ).order_by('order')
    
    context = {
        'section': section,
        'topics': topics,
    }
    
    return render(request, 'academic/manage_topics.html', context)


@login_required
@teacher_required
def create_topic_view(request):
    """Создание темы"""
    if request.method == 'POST':
        from .models import SubjectSection, SubjectTopic
        section_id = request.POST.get('section_id')
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        control_type = request.POST.get('control_type', 'classwork')
        order = request.POST.get('order', 0)
        
        section = SubjectSection.objects.get(id=section_id)
        
        SubjectTopic.objects.create(
            section=section,
            name=name,
            description=description,
            control_type=control_type,
            order=order
        )
        
        messages.success(request, f'Тема "{name}" создана')
        return redirect('academic:manage_topics', section_id=section_id)
    
    return redirect('academic:my_subjects')


@login_required
@teacher_required
def edit_topic_view(request, topic_id):
    """Редактирование темы"""
    from .models import SubjectTopic
    topic = get_object_or_404(SubjectTopic, id=topic_id)
    
    if request.method == 'POST':
        topic.name = request.POST.get('name')
        topic.description = request.POST.get('description', '')
        topic.control_type = request.POST.get('control_type', 'classwork')
        topic.order = request.POST.get('order', 0)
        topic.save()
        
        messages.success(request, 'Тема обновлена')
        return redirect('academic:manage_topics', section_id=topic.section.id)
    
    context = {
        'topic': topic,
    }
    
    return render(request, 'academic/edit_topic.html', context)


@login_required
@teacher_required
def delete_topic_view(request, topic_id):
    """Удаление темы"""
    from .models import SubjectTopic
    topic = get_object_or_404(SubjectTopic, id=topic_id)
    
    if request.method == 'POST':
        section_id = topic.section.id
        topic.is_active = False
        topic.save()
        
        messages.success(request, 'Тема удалена')
        return redirect('academic:manage_topics', section_id=section_id)
    
    return redirect('academic:my_subjects')


@login_required
@teacher_required
def gradebook_view(request, subject_id, class_id):
    """Зачётная ведомость для учителя"""
    subject = get_object_or_404(Subject, id=subject_id)
    school_class = get_object_or_404(SchoolClass, id=class_id)
    
    # Проверяем права доступа
    if not request.user.is_admin():
        teacher_subject = request.user.teaching_subjects.filter(
            subject=subject,
            classes=school_class,
            is_active=True
        ).first()
        if not teacher_subject:
            messages.error(request, 'У вас нет доступа к этому предмету.')
            return redirect('academic:my_subjects')
    
    from .models import SubjectSection, SectionFinalGrade
    
    # Получаем разделы
    sections = SubjectSection.objects.filter(
        subject=subject,
        school_class=school_class,
        is_active=True
    ).prefetch_related('topics').order_by('order')
    
    # Получаем учеников класса
    students = User.objects.filter(
        student_classes__school_class=school_class,
        student_classes__is_active=True,
        role='student'
    ).distinct().order_by('last_name', 'first_name')
    
    # Формируем данные для таблицы
    gradebook_data = []
    for student in students:
        student_data = {
            'student': student,
            'sections': []
        }
        
        for section in sections:
            section_data = {
                'section': section,
                'topics': []
            }
            
            for topic in section.topics.filter(is_active=True).order_by('order'):
                grade = Grade.objects.filter(
                    student=student,
                    subject=subject,
                    topic_link=topic
                ).first()
                
                section_data['topics'].append({
                    'topic': topic,
                    'grade': grade
                })
            
            # Итоговая оценка за раздел
            final_grade = SectionFinalGrade.objects.filter(
                section=section,
                student=student
            ).first()
            
            if not final_grade and section.final_grade_auto:
                # Автоматический расчёт
                calculated_grade = section.calculate_final_grade(student)
                if calculated_grade:
                    final_grade = SectionFinalGrade.objects.create(
                        section=section,
                        student=student,
                        grade_value=calculated_grade,
                        is_manual=False
                    )
            
            section_data['final_grade'] = final_grade
            student_data['sections'].append(section_data)
        
        gradebook_data.append(student_data)
    
    context = {
        'subject': subject,
        'school_class': school_class,
        'sections': sections,
        'gradebook_data': gradebook_data,
    }
    
    return render(request, 'academic/gradebook.html', context)


@login_required
@student_required
def student_gradebook_view(request):
    """Зачётная ведомость для ученика"""
    student = request.user
    
    # Получаем класс ученика
    student_class = student.student_classes.filter(is_active=True).first()
    if not student_class:
        messages.error(request, 'Вы не прикреплены ни к одному классу.')
        return redirect('dashboard')
    
    from .models import SubjectSection, SectionFinalGrade, TeacherSubject
    
    # Получаем все предметы класса
    teacher_subjects = TeacherSubject.objects.filter(
        classes=student_class.school_class,
        is_active=True
    ).select_related('subject').distinct()
    
    subjects_data = []
    for ts in teacher_subjects:
        subject = ts.subject
        
        # Получаем разделы предмета
        sections = SubjectSection.objects.filter(
            subject=subject,
            school_class=student_class.school_class,
            is_active=True
        ).prefetch_related('topics').order_by('order')
        
        sections_data = []
        for section in sections:
            topics_data = []
            
            for topic in section.topics.filter(is_active=True).order_by('order'):
                grade = Grade.objects.filter(
                    student=student,
                    subject=subject,
                    topic_link=topic
                ).first()
                
                topics_data.append({
                    'topic': topic,
                    'grade': grade
                })
            
            # Итоговая оценка за раздел
            final_grade = SectionFinalGrade.objects.filter(
                section=section,
                student=student
            ).first()
            
            sections_data.append({
                'section': section,
                'topics': topics_data,
                'final_grade': final_grade
            })
        
        subjects_data.append({
            'subject': subject,
            'sections': sections_data
        })
    
    context = {
        'student_class': student_class.school_class,
        'subjects_data': subjects_data,
    }
    
    return render(request, 'academic/student_gradebook.html', context)
