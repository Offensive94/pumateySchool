from fastapi import APIRouter, Depends, Request, Form, HTTPException, status, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, delete
from typing import Optional
import openpyxl
import os

from app.database import get_db
from app.models import User, Schedule, ScheduleEntry, Subject, RoleEnum
from app.utils.auth import get_current_active_user, can_manage_schedule, require_head_teacher
from app.services.notification_service import NotificationService
from app.services.audit_service import AuditService

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

DAYS_OF_WEEK = {
    0: "Понедельник",
    1: "Вторник",
    2: "Среда",
    3: "Четверг",
    4: "Пятница",
    5: "Суббота",
    6: "Воскресенье"
}


@router.get("/", response_class=HTMLResponse)
async def schedule_list(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Список расписаний"""
    
    query = select(Schedule).order_by(Schedule.created_at.desc())
    result = await db.execute(query)
    schedules = result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "schedule/list.html",
        {
            "request": request,
            "title": "Расписание",
            "user": current_user,
            "schedules": schedules,
            "unread_notifications": unread_count
        }
    )


@router.get("/view", response_class=HTMLResponse)
async def view_schedule(
    request: Request,
    class_name: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Просмотр расписания"""
    
    # Если ученик, показываем расписание его класса
    if current_user.role == RoleEnum.STUDENT:
        class_name = current_user.class_name
    
    # Получаем активное расписание
    schedule_result = await db.execute(
        select(Schedule).where(Schedule.is_active == True).order_by(Schedule.created_at.desc()).limit(1)
    )
    schedule = schedule_result.scalar_one_or_none()
    
    if not schedule:
        unread_count = NotificationService.get_unread_count(db, current_user.id)
        return templates.TemplateResponse(
            "schedule/view.html",
            {
                "request": request,
                "title": "Расписание",
                "user": current_user,
                "schedule": None,
                "entries_by_day": {},
                "class_name": class_name,
                "unread_notifications": unread_count
            }
        )
    
    # Получаем записи расписания
    query = select(ScheduleEntry).where(ScheduleEntry.schedule_id == schedule.id)
    
    if class_name:
        query = query.where(ScheduleEntry.class_name == class_name)
    
    query = query.order_by(ScheduleEntry.day_of_week, ScheduleEntry.lesson_number)
    
    result = await db.execute(query)
    entries = result.scalars().all()
    
    # Группируем по дням недели
    entries_by_day = {}
    for entry in entries:
        if entry.day_of_week not in entries_by_day:
            entries_by_day[entry.day_of_week] = []
        entries_by_day[entry.day_of_week].append(entry)
    
    # Получаем список классов для фильтра
    classes = []
    if current_user.role != RoleEnum.STUDENT:
        classes_query = select(User.class_name).where(
            and_(
                User.role == RoleEnum.STUDENT,
                User.class_name.isnot(None)
            )
        ).distinct()
        classes_result = await db.execute(classes_query)
        classes = [c[0] for c in classes_result.all()]
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "schedule/view.html",
        {
            "request": request,
            "title": "Расписание",
            "user": current_user,
            "schedule": schedule,
            "entries_by_day": entries_by_day,
            "days_of_week": DAYS_OF_WEEK,
            "class_name": class_name,
            "classes": classes,
            "unread_notifications": unread_count
        }
    )


@router.get("/create", response_class=HTMLResponse)
async def create_schedule_form(
    request: Request,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Форма создания расписания"""
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "schedule/create.html",
        {
            "request": request,
            "title": "Создать расписание",
            "user": current_user,
            "unread_notifications": unread_count
        }
    )


@router.post("/create")
async def create_schedule(
    request: Request,
    name: str = Form(...),
    is_active: bool = Form(False),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Создание расписания"""
    
    # Если новое расписание активное, деактивируем все остальные
    if is_active:
        all_schedules = await db.execute(select(Schedule))
        for schedule in all_schedules.scalars().all():
            schedule.is_active = False
    
    # Создаем расписание
    new_schedule = Schedule(
        name=name,
        is_active=is_active
    )
    
    db.add(new_schedule)
    await db.commit()
    await db.refresh(new_schedule)
    
    # Логируем создание
    await AuditService.log_schedule_updated(
        db=db,
        updater_id=current_user.id,
        schedule_id=new_schedule.id,
        action_type="create",
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/schedule/{new_schedule.id}/edit",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/{schedule_id}/edit", response_class=HTMLResponse)
async def edit_schedule_form(
    request: Request,
    schedule_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Форма редактирования расписания"""
    
    # Получаем расписание
    schedule_result = await db.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = schedule_result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="Расписание не найдено")
    
    # Получаем записи расписания
    entries_query = select(ScheduleEntry).where(
        ScheduleEntry.schedule_id == schedule_id
    ).order_by(ScheduleEntry.day_of_week, ScheduleEntry.lesson_number)
    
    entries_result = await db.execute(entries_query)
    entries = entries_result.scalars().all()
    
    # Группируем по классам и дням
    entries_by_class = {}
    for entry in entries:
        if entry.class_name not in entries_by_class:
            entries_by_class[entry.class_name] = {}
        if entry.day_of_week not in entries_by_class[entry.class_name]:
            entries_by_class[entry.class_name][entry.day_of_week] = []
        entries_by_class[entry.class_name][entry.day_of_week].append(entry)
    
    # Получаем предметы
    subjects_query = select(Subject).order_by(Subject.name)
    subjects_result = await db.execute(subjects_query)
    subjects = subjects_result.scalars().all()
    
    # Получаем классы
    classes_query = select(User.class_name).where(
        and_(
            User.role == RoleEnum.STUDENT,
            User.class_name.isnot(None)
        )
    ).distinct()
    classes_result = await db.execute(classes_query)
    classes = sorted([c[0] for c in classes_result.all()])
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "schedule/edit.html",
        {
            "request": request,
            "title": f"Редактировать расписание: {schedule.name}",
            "user": current_user,
            "schedule": schedule,
            "entries_by_class": entries_by_class,
            "subjects": subjects,
            "classes": classes,
            "days_of_week": DAYS_OF_WEEK,
            "unread_notifications": unread_count
        }
    )


@router.post("/{schedule_id}/add-entry")
async def add_schedule_entry(
    request: Request,
    schedule_id: int,
    class_name: str = Form(...),
    day_of_week: int = Form(...),
    lesson_number: int = Form(...),
    subject_id: int = Form(...),
    room: Optional[str] = Form(None),
    start_time: Optional[str] = Form(None),
    end_time: Optional[str] = Form(None),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Добавление записи в расписание"""
    
    # Проверяем расписание
    schedule_result = await db.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = schedule_result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="Расписание не найдено")
    
    # Проверяем предмет
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Создаем запись
    new_entry = ScheduleEntry(
        schedule_id=schedule_id,
        subject_id=subject_id,
        class_name=class_name,
        day_of_week=day_of_week,
        lesson_number=lesson_number,
        room=room,
        start_time=start_time,
        end_time=end_time
    )
    
    db.add(new_entry)
    await db.commit()
    
    # Логируем
    await AuditService.log_schedule_updated(
        db=db,
        updater_id=current_user.id,
        schedule_id=schedule_id,
        action_type="add_entry",
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/schedule/{schedule_id}/edit?success=entry_added",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/entry/{entry_id}/delete")
async def delete_schedule_entry(
    request: Request,
    entry_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Удаление записи из расписания"""
    
    # Получаем запись
    entry_result = await db.execute(select(ScheduleEntry).where(ScheduleEntry.id == entry_id))
    entry = entry_result.scalar_one_or_none()
    
    if not entry:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    
    schedule_id = entry.schedule_id
    
    # Удаляем запись
    await db.delete(entry)
    await db.commit()
    
    # Логируем
    await AuditService.log_schedule_updated(
        db=db,
        updater_id=current_user.id,
        schedule_id=schedule_id,
        action_type="delete_entry",
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/schedule/{schedule_id}/edit?success=entry_deleted",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/{schedule_id}/upload")
async def upload_schedule(
    request: Request,
    schedule_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Загрузка расписания из Excel файла"""
    
    # Проверяем расписание
    schedule_result = await db.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = schedule_result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="Расписание не найдено")
    
    # Проверяем формат файла
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Файл должен быть в формате Excel (.xlsx или .xls)")
    
    try:
        # Читаем файл
        content = await file.read()
        
        # Сохраняем временно
        temp_path = f"temp_{file.filename}"
        with open(temp_path, "wb") as f:
            f.write(content)
        
        # Парсим Excel
        workbook = openpyxl.load_workbook(temp_path)
        sheet = workbook.active
        
        # Удаляем старые записи
        await db.execute(delete(ScheduleEntry).where(ScheduleEntry.schedule_id == schedule_id))
        
        # Получаем все предметы для поиска
        subjects_result = await db.execute(select(Subject))
        subjects = {s.name.lower(): s for s in subjects_result.scalars().all()}
        
        # Парсим данные (предполагаем формат: Класс | День | Урок | Предмет | Кабинет | Время)
        entries_created = 0
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row[0]:  # Пропускаем пустые строки
                continue
            
            class_name = str(row[0]).strip()
            day_name = str(row[1]).strip().lower()
            lesson_number = int(row[2]) if row[2] else 1
            subject_name = str(row[3]).strip()
            room = str(row[4]).strip() if row[4] else None
            time_range = str(row[5]).strip() if row[5] else None
            
            # Определяем день недели
            day_mapping = {
                "понедельник": 0, "пн": 0,
                "вторник": 1, "вт": 1,
                "среда": 2, "ср": 2,
                "четверг": 3, "чт": 3,
                "пятница": 4, "пт": 4,
                "суббота": 5, "сб": 5,
                "воскресенье": 6, "вс": 6
            }
            
            day_of_week = day_mapping.get(day_name)
            if day_of_week is None:
                continue
            
            # Ищем предмет
            subject = subjects.get(subject_name.lower())
            if not subject:
                # Создаем новый предмет, если не найден
                subject = Subject(name=subject_name)
                db.add(subject)
                await db.flush()
                subjects[subject_name.lower()] = subject
            
            # Парсим время
            start_time = None
            end_time = None
            if time_range and '-' in time_range:
                times = time_range.split('-')
                start_time = times[0].strip()
                end_time = times[1].strip() if len(times) > 1 else None
            
            # Создаем запись
            entry = ScheduleEntry(
                schedule_id=schedule_id,
                subject_id=subject.id,
                class_name=class_name,
                day_of_week=day_of_week,
                lesson_number=lesson_number,
                room=room,
                start_time=start_time,
                end_time=end_time
            )
            db.add(entry)
            entries_created += 1
        
        await db.commit()
        
        # Удаляем временный файл
        os.remove(temp_path)
        
        # Логируем
        await AuditService.log_schedule_updated(
            db=db,
            updater_id=current_user.id,
            schedule_id=schedule_id,
            action_type="upload",
            ip_address=request.client.host
        )
        
        # Уведомляем всех о новом расписании
        if schedule.is_active:
            classes_query = select(User.class_name).where(
                and_(
                    User.role == RoleEnum.STUDENT,
                    User.class_name.isnot(None)
                )
            ).distinct()
            classes_result = await db.execute(classes_query)
            classes = [c[0] for c in classes_result.all()]
            
            for class_name in classes:
                await NotificationService.notify_schedule_update(
                    db=db,
                    class_name=class_name,
                    message=f"Загружено новое расписание: {schedule.name}"
                )
        
        return RedirectResponse(
            url=f"/schedule/{schedule_id}/edit?success=uploaded&count={entries_created}",
            status_code=status.HTTP_303_SEE_OTHER
        )
        
    except Exception as e:
        # Удаляем временный файл в случае ошибки
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(status_code=400, detail=f"Ошибка при обработке файла: {str(e)}")


@router.post("/{schedule_id}/activate")
async def activate_schedule(
    request: Request,
    schedule_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Активация расписания"""
    
    # Деактивируем все расписания
    all_schedules = await db.execute(select(Schedule))
    for schedule in all_schedules.scalars().all():
        schedule.is_active = False
    
    # Активируем выбранное
    schedule_result = await db.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = schedule_result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="Расписание не найдено")
    
    schedule.is_active = True
    await db.commit()
    
    # Логируем
    await AuditService.log_schedule_updated(
        db=db,
        updater_id=current_user.id,
        schedule_id=schedule_id,
        action_type="activate",
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/schedule?success=activated", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{schedule_id}/delete")
async def delete_schedule(
    request: Request,
    schedule_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Удаление расписания"""
    
    # Получаем расписание
    schedule_result = await db.execute(select(Schedule).where(Schedule.id == schedule_id))
    schedule = schedule_result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="Расписание не найдено")
    
    # Логируем удаление
    await AuditService.log_schedule_updated(
        db=db,
        updater_id=current_user.id,
        schedule_id=schedule_id,
        action_type="delete",
        ip_address=request.client.host
    )
    
    # Удаляем расписание (записи удалятся каскадно, если настроено)
    await db.delete(schedule)
    await db.commit()
    
    return RedirectResponse(url="/schedule?success=deleted", status_code=status.HTTP_303_SEE_OTHER)
