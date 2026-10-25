from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count, Q
from accounts.decorators import admin_required
from accounts.models import User
from academic.models import SchoolClass, Grade, Subject, StudentClass
from notifications.models import Notification


@login_required
@admin_required
def admin_dashboard_view(request):
    """Главная страница админ-панели"""
    # Статистика
    total_students = User.objects.filter(role='student', is_active=True).count()
    total_teachers = User.objects.filter(role='teacher', is_active=True).count()
    total_classes = SchoolClass.objects.filter(is_active=True).count()
    total_users = User.objects.filter(is_active=True).count()
    
    # Классы с сортировкой
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    # Последние добавленные ученики
    recent_students = User.objects.filter(role='student', is_active=True).order_by('-date_joined')[:10]
    
    # Учителя
    teachers = User.objects.filter(
        role__in=['teacher', 'director', 'deputy_director', 'head_teacher'],
        is_active=True
    ).order_by('last_name', 'first_name')
    
    context = {
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_classes': total_classes,
        'total_users': total_users,
        'classes': classes,
        'recent_students': recent_students,
        'teachers': teachers,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)


@login_required
@admin_required
def create_user_view(request):
    """Единая форма создания пользователя"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        middle_name = request.POST.get('middle_name', '')
        password = request.POST.get('password')
        phone_number = request.POST.get('phone_number', '')
        role = request.POST.get('role')
        class_id = request.POST.get('class_id')  # Для учеников
        
        # Проверяем, не существует ли уже такой email
        if User.objects.filter(email=email).exists():
            messages.error(request, f'Пользователь с email {email} уже существует')
            return redirect('accounts:create_user')
        
        try:
            user = User.objects.create_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                middle_name=middle_name,
                phone_number=phone_number,
                role=role,
                is_active=True
            )
            
            # Если это ученик и выбран класс
            if role == 'student' and class_id:
                try:
                    school_class = SchoolClass.objects.get(id=class_id)
                    if school_class.has_space():
                        StudentClass.objects.create(
                            student=user,
                            school_class=school_class
                        )
                        messages.success(request, f'{user.get_role_display()} {user.get_full_name()} создан и добавлен в класс {school_class}')
                    else:
                        messages.warning(request, f'{user.get_role_display()} {user.get_full_name()} создан, но в классе нет свободных мест')
                except SchoolClass.DoesNotExist:
                    messages.warning(request, f'{user.get_role_display()} {user.get_full_name()} создан, но класс не найден')
            else:
                messages.success(request, f'{user.get_role_display()} {user.get_full_name()} успешно создан')
            
            return redirect('accounts:admin_dashboard')
        except Exception as e:
            messages.error(request, f'Ошибка при создании пользователя: {str(e)}')
    
    # GET запрос - показываем форму
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    context = {
        'classes': classes,
    }
    
    return render(request, 'admin_panel/create_user.html', context)


@login_required
@admin_required
def create_teacher_view(request):
    """Создание учителя"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        middle_name = request.POST.get('middle_name', '')
        password = request.POST.get('password')
        phone_number = request.POST.get('phone_number', '')
        
        # Проверяем, не существует ли уже такой email
        if User.objects.filter(email=email).exists():
            messages.error(request, f'Пользователь с email {email} уже существует')
            return redirect('accounts:create_teacher')
        
        try:
            user = User.objects.create_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                middle_name=middle_name,
                phone_number=phone_number,
                role='teacher',
                is_active=True
            )
            messages.success(request, f'Учитель {user.get_full_name()} успешно создан')
            return redirect('accounts:admin_dashboard')
        except Exception as e:
            messages.error(request, f'Ошибка при создании учителя: {str(e)}')
    
    return render(request, 'admin_panel/create_teacher.html')


@login_required
@admin_required
def create_student_view(request):
    """Создание ученика"""
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        middle_name = request.POST.get('middle_name', '')
        password = request.POST.get('password')
        phone_number = request.POST.get('phone_number', '')
        class_id = request.POST.get('class_id')
        
        # Проверяем, не существует ли уже такой email
        if User.objects.filter(email=email).exists():
            messages.error(request, f'Пользователь с email {email} уже существует')
            return redirect('accounts:create_student')
        
        try:
            user = User.objects.create_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                middle_name=middle_name,
                phone_number=phone_number,
                role='student',
                is_active=True
            )
            
            # Добавляем ученика в класс, если выбран
            if class_id:
                try:
                    school_class = SchoolClass.objects.get(id=class_id)
                    if school_class.has_space():
                        StudentClass.objects.create(
                            student=user,
                            school_class=school_class
                        )
                        messages.success(request, f'Ученик {user.get_full_name()} создан и добавлен в класс {school_class}')
                    else:
                        messages.warning(request, f'Ученик {user.get_full_name()} создан, но в классе нет свободных мест')
                except SchoolClass.DoesNotExist:
                    messages.warning(request, f'Ученик {user.get_full_name()} создан, но класс не найден')
            else:
                messages.success(request, f'Ученик {user.get_full_name()} успешно создан')
            
            return redirect('accounts:admin_dashboard')
        except Exception as e:
            messages.error(request, f'Ошибка при создании ученика: {str(e)}')
    
    # GET запрос - показываем форму
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    context = {
        'classes': classes,
    }
    
    return render(request, 'admin_panel/create_student.html', context)


@login_required
@admin_required
def class_detail_view(request, class_id):
    """Детальная информация о классе"""
    school_class = get_object_or_404(SchoolClass, id=class_id)
    
    # Получаем учеников класса
    students = User.objects.filter(
        student_classes__school_class=school_class,
        student_classes__is_active=True,
        role='student'
    ).distinct()
    
    # Поиск
    search_query = request.GET.get('search', '').strip()
    if search_query:
        students = students.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Сортировка
    sort_by = request.GET.get('sort', 'name')
    if sort_by == 'name':
        students = students.order_by('last_name', 'first_name')
    elif sort_by == 'name_desc':
        students = students.order_by('-last_name', '-first_name')
    elif sort_by == 'date_joined':
        students = students.order_by('-date_joined')
    elif sort_by == 'date_joined_old':
        students = students.order_by('date_joined')
    elif sort_by == 'email':
        students = students.order_by('email')
    else:
        students = students.order_by('last_name', 'first_name')
    
    # Статистика по классу
    total_students = User.objects.filter(
        student_classes__school_class=school_class,
        student_classes__is_active=True,
        role='student'
    ).distinct().count()
    
    # Средний балл по классу
    avg_grade = Grade.objects.filter(
        student__in=User.objects.filter(
            student_classes__school_class=school_class,
            student_classes__is_active=True,
            role='student'
        ).distinct()
    ).aggregate(avg=Avg('grade_value'))['avg']
    
    context = {
        'school_class': school_class,
        'students': students,
        'total_students': total_students,
        'avg_grade': round(avg_grade, 2) if avg_grade else None,
    }
    
    return render(request, 'admin_panel/class_detail.html', context)


@login_required
@admin_required
def add_student_to_class_view(request, class_id):
    """Добавление ученика к классу"""
    school_class = get_object_or_404(SchoolClass, id=class_id)
    
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        
        if not student_id:
            messages.error(request, 'Выберите ученика')
            return redirect('accounts:class_detail', class_id=class_id)
        
        try:
            student = User.objects.get(id=student_id, role='student')
            
            # Проверяем, не добавлен ли уже ученик в этот класс
            existing = StudentClass.objects.filter(
                student=student,
                school_class=school_class,
                is_active=True
            ).exists()
            
            if existing:
                messages.warning(request, f'{student.get_full_name()} уже в этом классе')
            else:
                # Проверяем, есть ли место в классе
                if not school_class.has_space():
                    messages.error(request, f'В классе нет свободных мест (максимум {school_class.max_students})')
                else:
                    StudentClass.objects.create(
                        student=student,
                        school_class=school_class
                    )
                    messages.success(request, f'{student.get_full_name()} добавлен в класс {school_class}')
        except User.DoesNotExist:
            messages.error(request, 'Ученик не найден')
        
        return redirect('accounts:class_detail', class_id=class_id)
    
    # GET запрос - показываем форму
    # Получаем учеников, которые еще не в этом классе
    students_in_class = User.objects.filter(
        student_classes__school_class=school_class,
        student_classes__is_active=True,
        role='student'
    ).values_list('id', flat=True)
    
    available_students = User.objects.filter(
        role='student',
        is_active=True
    ).exclude(id__in=students_in_class).order_by('last_name', 'first_name')
    
    context = {
        'school_class': school_class,
        'available_students': available_students,
    }
    
    return render(request, 'admin_panel/add_student_to_class.html', context)


@login_required
@admin_required
def remove_student_from_class_view(request, class_id, student_id):
    """Удаление ученика из класса"""
    school_class = get_object_or_404(SchoolClass, id=class_id)
    student = get_object_or_404(User, id=student_id, role='student')
    
    student_class = get_object_or_404(
        StudentClass,
        student=student,
        school_class=school_class,
        is_active=True
    )
    
    student_class.is_active = False
    student_class.save()
    
    messages.success(request, f'{student.get_full_name()} удален из класса {school_class}')
    return redirect('accounts:class_detail', class_id=class_id)


@login_required
@admin_required
def student_detail_view(request, student_id):
    """Детальная информация об ученике"""
    student = get_object_or_404(User, id=student_id, role='student')
    
    # Класс ученика
    student_class = student.student_classes.filter(is_active=True).first()
    
    # Оценки ученика
    grades = student.grades.select_related('subject', 'teacher').order_by('-date')
    
    # Группируем по предметам
    subjects_grades = {}
    subjects_avg_list = []
    
    for grade in grades:
        if grade.subject not in subjects_grades:
            subjects_grades[grade.subject] = []
        subjects_grades[grade.subject].append(grade)
    
    # Вычисляем средний балл по предметам
    for subject, subject_grades in subjects_grades.items():
        total_weighted = sum(g.grade_value * float(g.weight) for g in subject_grades)
        total_weight = sum(float(g.weight) for g in subject_grades)
        avg = total_weighted / total_weight if total_weight > 0 else 0
        avg_rounded = round(avg, 2)
        subjects_avg_list.append({
            'subject': subject,
            'subject_id': str(subject.id),
            'avg': avg_rounded
        })
    
    # Общий средний балл
    overall_avg = sum(item['avg'] for item in subjects_avg_list) / len(subjects_avg_list) if subjects_avg_list else 0
    
    context = {
        'student': student,
        'student_class': student_class,
        'subjects_grades': subjects_grades,
        'subjects_avg_list': subjects_avg_list,
        'overall_avg': round(overall_avg, 2),
        'recent_grades': grades[:20],
    }
    
    return render(request, 'admin_panel/student_detail.html', context)


@login_required
@admin_required
def create_announcement_view(request):
    """Создание объявления"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        target_audience = request.POST.get('target_audience', 'all')
        is_important = request.POST.get('is_important') == 'on'
        is_pinned = request.POST.get('is_pinned') == 'on'
        
        from notifications.models import Announcement
        
        announcement = Announcement.objects.create(
            author=request.user,
            title=title,
            content=content,
            target_audience=target_audience,
            is_important=is_important,
            is_pinned=is_pinned
        )
        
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
    
    return render(request, 'admin_panel/create_announcement.html', context)


@login_required
@admin_required
def users_list_view(request):
    """Список всех пользователей с фильтрами"""
    # Фильтры
    role_filter = request.GET.get('role', '')
    search_query = request.GET.get('search', '').strip()
    
    users = User.objects.filter(is_active=True)
    
    if role_filter:
        users = users.filter(role=role_filter)
    
    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    users = users.order_by('role', 'last_name', 'first_name')
    
    context = {
        'users': users,
        'role_filter': role_filter,
        'search_query': search_query,
    }
    
    return render(request, 'admin_panel/users_list.html', context)


@login_required
@admin_required
def edit_user_view(request, user_id):
    """Редактирование пользователя"""
    user_to_edit = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        user_to_edit.first_name = request.POST.get('first_name')
        user_to_edit.last_name = request.POST.get('last_name')
        user_to_edit.middle_name = request.POST.get('middle_name', '')
        user_to_edit.email = request.POST.get('email')
        user_to_edit.phone_number = request.POST.get('phone_number', '')
        old_role = user_to_edit.role
        user_to_edit.role = request.POST.get('role')
        
        # Если меняется пароль
        new_password = request.POST.get('new_password')
        if new_password:
            user_to_edit.set_password(new_password)
        
        user_to_edit.save()
        
        # Если это ученик, обрабатываем назначение класса
        if user_to_edit.role == 'student':
            class_id = request.POST.get('class_id')
            if class_id:
                # Деактивируем старые назначения
                StudentClass.objects.filter(student=user_to_edit, is_active=True).update(is_active=False)
                
                # Создаём новое назначение
                school_class = SchoolClass.objects.get(id=class_id)
                StudentClass.objects.create(
                    student=user_to_edit,
                    school_class=school_class,
                    is_active=True
                )
        
        messages.success(request, f'Пользователь {user_to_edit.get_full_name()} обновлен')
        return redirect('accounts:users_list')
    
    # GET запрос
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    # Получаем текущий класс ученика
    current_class = None
    if user_to_edit.role == 'student':
        student_class = user_to_edit.student_classes.filter(is_active=True).first()
        if student_class:
            current_class = student_class.school_class
    
    context = {
        'user_to_edit': user_to_edit,
        'classes': classes,
        'current_class': current_class,
    }
    
    return render(request, 'admin_panel/edit_user.html', context)


@login_required
@admin_required
def manage_teacher_subjects_view(request, teacher_id):
    """Управление предметами учителя"""
    from academic.models import TeacherSubject
    
    teacher = get_object_or_404(User, id=teacher_id, role__in=['teacher', 'director', 'deputy_director', 'head_teacher'])
    
    if request.method == 'POST':
        subject_id = request.POST.get('subject_id')
        class_ids = request.POST.getlist('class_ids')
        
        if subject_id and class_ids:
            subject = get_object_or_404(Subject, id=subject_id)
            
            # Создаем или получаем TeacherSubject
            teacher_subject, created = TeacherSubject.objects.get_or_create(
                teacher=teacher,
                subject=subject,
                defaults={'is_active': True}
            )
            
            # Очищаем старые классы и добавляем новые
            teacher_subject.classes.clear()
            for class_id in class_ids:
                school_class = SchoolClass.objects.get(id=class_id)
                teacher_subject.classes.add(school_class)
            
            messages.success(request, f'Предмет {subject.name} назначен учителю {teacher.get_full_name()}')
            return redirect('accounts:manage_teacher_subjects', teacher_id=teacher_id)
    
    # GET запрос
    teacher_subjects = teacher.teaching_subjects.filter(is_active=True).prefetch_related('classes')
    all_subjects = Subject.objects.filter(is_active=True).order_by('name')
    all_classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    context = {
        'teacher': teacher,
        'teacher_subjects': teacher_subjects,
        'all_subjects': all_subjects,
        'all_classes': all_classes,
    }
    
    return render(request, 'admin_panel/manage_teacher_subjects.html', context)


@login_required
@admin_required
def remove_teacher_subject_view(request, teacher_subject_id):
    """Удаление предмета у учителя"""
    from academic.models import TeacherSubject
    
    teacher_subject = get_object_or_404(TeacherSubject, id=teacher_subject_id)
    teacher_id = teacher_subject.teacher.id
    
    teacher_subject.is_active = False
    teacher_subject.save()
    
    messages.success(request, f'Предмет {teacher_subject.subject.name} удален у учителя {teacher_subject.teacher.get_full_name()}')
    return redirect('accounts:manage_teacher_subjects', teacher_id=teacher_id)


@login_required
@admin_required
def create_class_view(request):
    """Создание нового класса"""
    if request.method == 'POST':
        grade_number = request.POST.get('grade_number')
        letter = request.POST.get('letter')
        academic_year = request.POST.get('academic_year')
        class_teacher_id = request.POST.get('class_teacher_id')
        room_number = request.POST.get('room_number', '')
        max_students = request.POST.get('max_students', 30)
        
        try:
            # Проверяем, не существует ли уже такой класс
            existing = SchoolClass.objects.filter(
                grade_number=grade_number,
                letter=letter,
                academic_year=academic_year,
                is_active=True
            ).exists()
            
            if existing:
                messages.error(request, f'Класс {grade_number}{letter} ({academic_year}) уже существует')
                return redirect('accounts:create_class')
            
            class_teacher = None
            if class_teacher_id:
                class_teacher = User.objects.get(id=class_teacher_id)
            
            school_class = SchoolClass.objects.create(
                grade_number=grade_number,
                letter=letter,
                academic_year=academic_year,
                class_teacher=class_teacher,
                room_number=room_number,
                max_students=max_students,
                is_active=True
            )
            
            messages.success(request, f'Класс {school_class} успешно создан')
            return redirect('accounts:admin_dashboard')
        except Exception as e:
            messages.error(request, f'Ошибка при создании класса: {str(e)}')
    
    # GET запрос
    teachers = User.objects.filter(
        role__in=['teacher', 'director', 'deputy_director', 'head_teacher'],
        is_active=True
    ).order_by('last_name', 'first_name')
    
    context = {
        'teachers': teachers,
    }
    
    return render(request, 'admin_panel/create_class.html', context)


@login_required
@admin_required
def edit_class_view(request, class_id):
    """Редактирование класса"""
    school_class = get_object_or_404(SchoolClass, id=class_id)
    
    if request.method == 'POST':
        school_class.grade_number = request.POST.get('grade_number')
        school_class.letter = request.POST.get('letter')
        school_class.academic_year = request.POST.get('academic_year')
        school_class.room_number = request.POST.get('room_number', '')
        school_class.max_students = request.POST.get('max_students', 30)
        
        class_teacher_id = request.POST.get('class_teacher_id')
        if class_teacher_id:
            school_class.class_teacher = User.objects.get(id=class_teacher_id)
        else:
            school_class.class_teacher = None
        
        school_class.save()
        messages.success(request, f'Класс {school_class} обновлен')
        return redirect('accounts:class_detail', class_id=class_id)
    
    # GET запрос
    teachers = User.objects.filter(
        role__in=['teacher', 'director', 'deputy_director', 'head_teacher'],
        is_active=True
    ).order_by('last_name', 'first_name')
    
    context = {
        'school_class': school_class,
        'teachers': teachers,
    }
    
    return render(request, 'admin_panel/edit_class.html', context)


@login_required
@admin_required
def delete_class_view(request, class_id):
    """Удаление класса (мягкое удаление)"""
    if request.method == 'POST':
        school_class = get_object_or_404(SchoolClass, id=class_id)
        school_class.is_active = False
        school_class.save()
        
        messages.success(request, f'Класс {school_class} удален')
        return redirect('accounts:admin_dashboard')
    
    return redirect('accounts:admin_dashboard')


@login_required
@admin_required
def create_subject_view(request):
    """Создание нового предмета"""
    if request.method == 'POST':
        name = request.POST.get('name')
        code = request.POST.get('code')
        description = request.POST.get('description', '')
        grade_levels = request.POST.get('grade_levels', '')
        hours_per_week = request.POST.get('hours_per_week', 1)
        
        try:
            # Проверяем, не существует ли уже такой предмет
            if Subject.objects.filter(name=name).exists():
                messages.error(request, f'Предмет с названием "{name}" уже существует')
                return redirect('accounts:create_subject')
            
            if Subject.objects.filter(code=code).exists():
                messages.error(request, f'Предмет с кодом "{code}" уже существует')
                return redirect('accounts:create_subject')
            
            subject = Subject.objects.create(
                name=name,
                code=code.upper(),
                description=description,
                grade_levels=grade_levels,
                hours_per_week=hours_per_week,
                is_active=True
            )
            
            messages.success(request, f'Предмет "{subject.name}" успешно создан')
            return redirect('accounts:subjects_list')
        except Exception as e:
            messages.error(request, f'Ошибка при создании предмета: {str(e)}')
    
    return render(request, 'admin_panel/create_subject.html')


@login_required
@admin_required
def subjects_list_view(request):
    """Список всех предметов"""
    search_query = request.GET.get('search', '').strip()
    
    subjects = Subject.objects.filter(is_active=True)
    
    if search_query:
        subjects = subjects.filter(
            Q(name__icontains=search_query) |
            Q(code__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    subjects = subjects.order_by('name')
    
    context = {
        'subjects': subjects,
        'search_query': search_query,
    }
    
    return render(request, 'admin_panel/subjects_list.html', context)
