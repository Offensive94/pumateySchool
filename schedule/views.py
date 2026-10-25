from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from accounts.decorators import admin_required, teacher_required
from .models import Schedule, ScheduleChange, Bell
from academic.models import SchoolClass, Subject
from accounts.models import User
import openpyxl
from io import BytesIO


@login_required
def schedule_view(request):
    """Просмотр расписания"""
    user = request.user
    
    # Получаем день недели (1-7)
    today = timezone.now()
    current_weekday = today.isoweekday()
    
    # Выбранный день (по умолчанию - текущий)
    selected_weekday = int(request.GET.get('weekday', current_weekday))
    
    if user.is_student_role():
        # Расписание для ученика
        student_class = user.student_classes.filter(is_active=True).first()
        
        if not student_class:
            messages.error(request, 'Вы не прикреплены ни к одному классу.')
            return redirect('dashboard')
        
        schedules = Schedule.objects.filter(
            school_class=student_class.school_class,
            weekday=selected_weekday,
            is_active=True
        ).select_related('subject', 'teacher').order_by('lesson_number')
        
        # Проверяем изменения в расписании на сегодня
        schedule_changes = ScheduleChange.objects.filter(
            schedule__school_class=student_class.school_class,
            date=today.date(),
            is_active=True
        ).select_related('schedule', 'substitute_teacher')
        
        context = {
            'student_class': student_class.school_class,
            'schedules': schedules,
            'schedule_changes': schedule_changes,
            'selected_weekday': selected_weekday,
            'weekdays': Schedule.WEEKDAY_CHOICES,
        }
        
        return render(request, 'schedule/schedule_student.html', context)
    
    elif user.is_teacher_role():
        # Расписание для учителя
        schedules = Schedule.objects.filter(
            teacher=user,
            weekday=selected_weekday,
            is_active=True
        ).select_related('school_class', 'subject').order_by('lesson_number')
        
        # Изменения в расписании
        schedule_changes = ScheduleChange.objects.filter(
            schedule__teacher=user,
            date=today.date(),
            is_active=True
        ).select_related('schedule', 'substitute_teacher')
        
        context = {
            'schedules': schedules,
            'schedule_changes': schedule_changes,
            'selected_weekday': selected_weekday,
            'weekdays': Schedule.WEEKDAY_CHOICES,
        }
        
        return render(request, 'schedule/schedule_teacher.html', context)
    
    elif user.is_parent_role():
        # Расписание для родителя (выбор ребенка)
        parent_profile = getattr(user, 'parent_profile', None)
        if not parent_profile:
            messages.error(request, 'Профиль родителя не найден.')
            return redirect('dashboard')
        
        children = parent_profile.children.all()
        
        selected_child_id = request.GET.get('child')
        if selected_child_id:
            selected_child = get_object_or_404(User, id=selected_child_id, role='student')
            
            if selected_child not in children:
                messages.error(request, 'Доступ запрещен.')
                return redirect('schedule:schedule')
            
            student_class = selected_child.student_classes.filter(is_active=True).first()
            
            if student_class:
                schedules = Schedule.objects.filter(
                    school_class=student_class.school_class,
                    weekday=selected_weekday,
                    is_active=True
                ).select_related('subject', 'teacher').order_by('lesson_number')
                
                schedule_changes = ScheduleChange.objects.filter(
                    schedule__school_class=student_class.school_class,
                    date=today.date(),
                    is_active=True
                ).select_related('schedule', 'substitute_teacher')
            else:
                schedules = []
                schedule_changes = []
            
            context = {
                'children': children,
                'selected_child': selected_child,
                'student_class': student_class.school_class if student_class else None,
                'schedules': schedules,
                'schedule_changes': schedule_changes,
                'selected_weekday': selected_weekday,
                'weekdays': Schedule.WEEKDAY_CHOICES,
            }
            
            return render(request, 'schedule/schedule_parent.html', context)
        else:
            context = {
                'children': children,
                'selected_weekday': selected_weekday,
                'weekdays': Schedule.WEEKDAY_CHOICES,
            }
            return render(request, 'schedule/schedule_parent.html', context)
    
    else:
        messages.error(request, 'Доступ к расписанию недоступен для вашей роли.')
        return redirect('dashboard')


@login_required
@admin_required
def manage_schedule_view(request):
    """Управление расписанием (только для администраторов)"""
    classes = SchoolClass.objects.filter(is_active=True).order_by('grade_number', 'letter')
    
    selected_class_id = request.GET.get('class')
    selected_weekday = int(request.GET.get('weekday', 1))
    
    if selected_class_id:
        selected_class = get_object_or_404(SchoolClass, id=selected_class_id)
        schedules = Schedule.objects.filter(
            school_class=selected_class,
            weekday=selected_weekday,
            is_active=True
        ).select_related('subject', 'teacher').order_by('lesson_number')
    else:
        selected_class = None
        schedules = []
    
    # Получаем все предметы и учителей для формы добавления
    all_subjects = Subject.objects.filter(is_active=True).order_by('name')
    all_teachers = User.objects.filter(
        role__in=['teacher', 'director', 'deputy_director', 'head_teacher'],
        is_active=True
    ).order_by('last_name', 'first_name')
    
    context = {
        'classes': classes,
        'selected_class': selected_class,
        'schedules': schedules,
        'selected_weekday': selected_weekday,
        'weekdays': Schedule.WEEKDAY_CHOICES,
        'all_subjects': all_subjects,
        'all_teachers': all_teachers,
    }
    
    return render(request, 'schedule/manage_schedule.html', context)


@login_required
@admin_required
def upload_schedule_view(request):
    """Загрузка расписания из Excel файла"""
    if request.method == 'POST':
        if 'schedule_file' not in request.FILES:
            messages.error(request, 'Файл не выбран.')
            return redirect('schedule:manage_schedule')
        
        excel_file = request.FILES['schedule_file']
        
        try:
            # Читаем Excel файл
            wb = openpyxl.load_workbook(excel_file)
            ws = wb.active
            
            # Предполагаем структуру:
            # Строка 1: Заголовки (Класс, День недели, Номер урока, Предмет, Учитель, Время начала, Время окончания, Кабинет)
            # Строки 2+: Данные
            
            created_count = 0
            errors = []
            
            for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                try:
                    if not row[0]:  # Пропускаем пустые строки
                        continue
                    
                    class_name = str(row[0]).strip()  # Например: "1А"
                    weekday = int(row[1])
                    lesson_number = int(row[2])
                    subject_name = str(row[3]).strip()
                    teacher_name = str(row[4]).strip() if row[4] else None
                    start_time = row[5]
                    end_time = row[6]
                    room_number = str(row[7]).strip() if row[7] else ''
                    
                    # Парсим класс (например "1А" -> grade=1, letter="А")
                    grade_number = int(''.join(filter(str.isdigit, class_name)))
                    letter = ''.join(filter(str.isalpha, class_name))
                    
                    # Находим класс
                    school_class = SchoolClass.objects.filter(
                        grade_number=grade_number,
                        letter=letter,
                        is_active=True
                    ).first()
                    
                    if not school_class:
                        errors.append(f'Строка {row_idx}: Класс {class_name} не найден')
                        continue
                    
                    # Находим предмет
                    subject = Subject.objects.filter(name=subject_name, is_active=True).first()
                    if not subject:
                        errors.append(f'Строка {row_idx}: Предмет {subject_name} не найден')
                        continue
                    
                    # Находим учителя (опционально)
                    teacher = None
                    if teacher_name:
                        # Парсим ФИО учителя
                        name_parts = teacher_name.split()
                        if len(name_parts) >= 2:
                            teacher = User.objects.filter(
                                last_name=name_parts[0],
                                first_name=name_parts[1],
                                role__in=['teacher', 'head_teacher', 'deputy_director', 'director'],
                                is_active=True
                            ).first()
                    
                    # Создаем или обновляем расписание
                    schedule, created = Schedule.objects.update_or_create(
                        school_class=school_class,
                        weekday=weekday,
                        lesson_number=lesson_number,
                        defaults={
                            'subject': subject,
                            'teacher': teacher,
                            'start_time': start_time,
                            'end_time': end_time,
                            'room_number': room_number,
                            'is_active': True,
                        }
                    )
                    
                    if created:
                        created_count += 1
                
                except Exception as e:
                    errors.append(f'Строка {row_idx}: {str(e)}')
            
            if errors:
                messages.warning(request, f'Загружено {created_count} записей. Ошибки: {"; ".join(errors[:5])}')
            else:
                messages.success(request, f'Успешно загружено {created_count} записей расписания.')
        
        except Exception as e:
            messages.error(request, f'Ошибка при обработке файла: {str(e)}')
        
        return redirect('schedule:manage_schedule')
    
    return render(request, 'schedule/upload_schedule.html')


@login_required
def bells_view(request):
    """Просмотр расписания звонков"""
    bells = Bell.objects.filter(is_active=True).order_by('lesson_number')
    
    context = {
        'bells': bells,
    }
    
    return render(request, 'schedule/bells.html', context)


@login_required
@admin_required
def add_schedule_view(request):
    """Добавление урока в расписание"""
    if request.method == 'POST':
        class_id = request.POST.get('class_id')
        weekday = int(request.POST.get('weekday'))
        lesson_number = int(request.POST.get('lesson_number'))
        subject_id = request.POST.get('subject_id')
        teacher_id = request.POST.get('teacher_id')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        room_number = request.POST.get('room_number', '')
        
        try:
            school_class = SchoolClass.objects.get(id=class_id)
            subject = Subject.objects.get(id=subject_id)
            teacher = User.objects.get(id=teacher_id) if teacher_id else None
            
            # Проверяем, не существует ли уже урок в это время
            existing = Schedule.objects.filter(
                school_class=school_class,
                weekday=weekday,
                lesson_number=lesson_number,
                is_active=True
            ).exists()
            
            if existing:
                messages.error(request, f'Урок №{lesson_number} уже существует для этого класса в этот день')
            else:
                Schedule.objects.create(
                    school_class=school_class,
                    subject=subject,
                    teacher=teacher,
                    weekday=weekday,
                    lesson_number=lesson_number,
                    start_time=start_time,
                    end_time=end_time,
                    room_number=room_number,
                    is_active=True
                )
                messages.success(request, f'Урок {subject.name} успешно добавлен')
        except Exception as e:
            messages.error(request, f'Ошибка при добавлении урока: {str(e)}')
        
        return redirect(f"{request.META.get('HTTP_REFERER', '/schedule/manage/')}?class={class_id}&weekday={weekday}")
    
    return redirect('schedule:manage_schedule')


@login_required
@admin_required
def delete_schedule_view(request, schedule_id):
    """Удаление урока из расписания"""
    if request.method == 'POST':
        schedule = get_object_or_404(Schedule, id=schedule_id)
        class_id = schedule.school_class.id
        weekday = schedule.weekday
        
        schedule.is_active = False
        schedule.save()
        
        messages.success(request, 'Урок удален из расписания')
        return redirect(f'/schedule/manage/?class={class_id}&weekday={weekday}')
    
    return redirect('schedule:manage_schedule')
