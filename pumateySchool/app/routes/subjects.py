from fastapi import APIRouter, Depends, Request, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.database import get_db
from app.models import User, Subject, RoleEnum
from app.utils.auth import get_current_active_user, can_manage_subjects, require_head_teacher
from app.services.notification_service import NotificationService
from app.services.audit_service import AuditService

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def subjects_list(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Список предметов"""
    
    query = select(Subject).order_by(Subject.name)
    result = await db.execute(query)
    subjects = result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "subjects/list.html",
        {
            "request": request,
            "title": "Предметы",
            "user": current_user,
            "subjects": subjects,
            "unread_notifications": unread_count
        }
    )


@router.get("/create", response_class=HTMLResponse)
async def create_subject_form(
    request: Request,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Форма создания предмета"""
    
    # Получаем список учителей
    teachers_query = select(User).where(User.role == RoleEnum.TEACHER).order_by(User.last_name, User.first_name)
    teachers_result = await db.execute(teachers_query)
    teachers = teachers_result.scalars().all()
    
    # Также добавляем администраторов, которые могут быть учителями
    admins_query = select(User).where(
        User.role.in_([RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER])
    ).order_by(User.last_name, User.first_name)
    admins_result = await db.execute(admins_query)
    admins = admins_result.scalars().all()
    
    all_teachers = list(teachers) + list(admins)
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "subjects/create.html",
        {
            "request": request,
            "title": "Создать предмет",
            "user": current_user,
            "teachers": all_teachers,
            "unread_notifications": unread_count
        }
    )


@router.post("/create")
async def create_subject(
    request: Request,
    name: str = Form(...),
    description: Optional[str] = Form(None),
    teacher_id: Optional[int] = Form(None),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Создание предмета"""
    
    # Проверяем уникальность названия
    existing_subject = await db.execute(select(Subject).where(Subject.name == name))
    if existing_subject.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Предмет с таким названием уже существует")
    
    # Проверяем существование учителя
    if teacher_id:
        teacher_result = await db.execute(select(User).where(User.id == teacher_id))
        teacher = teacher_result.scalar_one_or_none()
        if not teacher:
            raise HTTPException(status_code=404, detail="Учитель не найден")
    
    # Создаем предмет
    new_subject = Subject(
        name=name,
        description=description,
        teacher_id=teacher_id
    )
    
    db.add(new_subject)
    await db.commit()
    await db.refresh(new_subject)
    
    # Логируем создание
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="create_subject",
        entity_type="subject",
        entity_id=new_subject.id,
        details={"name": name, "teacher_id": teacher_id},
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/subjects?success=created", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{subject_id}/edit", response_class=HTMLResponse)
async def edit_subject_form(
    request: Request,
    subject_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Форма редактирования предмета"""
    
    # Получаем предмет
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Получаем список учителей
    teachers_query = select(User).where(User.role == RoleEnum.TEACHER).order_by(User.last_name, User.first_name)
    teachers_result = await db.execute(teachers_query)
    teachers = teachers_result.scalars().all()
    
    # Также добавляем администраторов
    admins_query = select(User).where(
        User.role.in_([RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER])
    ).order_by(User.last_name, User.first_name)
    admins_result = await db.execute(admins_query)
    admins = admins_result.scalars().all()
    
    all_teachers = list(teachers) + list(admins)
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "subjects/edit.html",
        {
            "request": request,
            "title": "Редактировать предмет",
            "user": current_user,
            "subject": subject,
            "teachers": all_teachers,
            "unread_notifications": unread_count
        }
    )


@router.post("/{subject_id}/edit")
async def edit_subject(
    request: Request,
    subject_id: int,
    name: str = Form(...),
    description: Optional[str] = Form(None),
    teacher_id: Optional[int] = Form(None),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Редактирование предмета"""
    
    # Получаем предмет
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Проверяем уникальность названия
    if name != subject.name:
        existing_subject = await db.execute(select(Subject).where(Subject.name == name))
        if existing_subject.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Предмет с таким названием уже существует")
    
    # Проверяем существование учителя
    if teacher_id:
        teacher_result = await db.execute(select(User).where(User.id == teacher_id))
        teacher = teacher_result.scalar_one_or_none()
        if not teacher:
            raise HTTPException(status_code=404, detail="Учитель не найден")
    
    # Сохраняем старые значения для аудита
    old_values = {
        "name": subject.name,
        "description": subject.description,
        "teacher_id": subject.teacher_id
    }
    
    # Обновляем предмет
    subject.name = name
    subject.description = description
    subject.teacher_id = teacher_id
    
    await db.commit()
    
    # Логируем изменение
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="update_subject",
        entity_type="subject",
        entity_id=subject_id,
        details={
            "old": old_values,
            "new": {"name": name, "description": description, "teacher_id": teacher_id}
        },
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/subjects?success=updated", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{subject_id}/delete")
async def delete_subject(
    request: Request,
    subject_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Удаление предмета"""
    
    # Получаем предмет
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Логируем удаление
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="delete_subject",
        entity_type="subject",
        entity_id=subject_id,
        details={"name": subject.name},
        ip_address=request.client.host
    )
    
    # Удаляем предмет
    await db.delete(subject)
    await db.commit()
    
    return RedirectResponse(url="/subjects?success=deleted", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{subject_id}/view", response_class=HTMLResponse)
async def view_subject(
    request: Request,
    subject_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Просмотр информации о предмете"""
    
    # Получаем предмет
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Получаем статистику по оценкам
    from app.models import Grade
    from sqlalchemy import func
    
    total_grades_query = select(func.count(Grade.id)).where(Grade.subject_id == subject_id)
    total_grades_result = await db.execute(total_grades_query)
    total_grades = total_grades_result.scalar() or 0
    
    avg_grade_query = select(func.avg(Grade.grade)).where(Grade.subject_id == subject_id)
    avg_grade_result = await db.execute(avg_grade_query)
    avg_grade = avg_grade_result.scalar() or 0
    
    # Получаем последние оценки
    recent_grades_query = select(Grade).where(
        Grade.subject_id == subject_id
    ).order_by(Grade.created_at.desc()).limit(10)
    recent_grades_result = await db.execute(recent_grades_query)
    recent_grades = recent_grades_result.scalars().all()
    
    # Получаем домашние задания
    from app.models import Homework
    homework_query = select(Homework).where(
        Homework.subject_id == subject_id
    ).order_by(Homework.created_at.desc()).limit(5)
    homework_result = await db.execute(homework_query)
    homework_list = homework_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "subjects/view.html",
        {
            "request": request,
            "title": f"Предмет: {subject.name}",
            "user": current_user,
            "subject": subject,
            "total_grades": total_grades,
            "avg_grade": round(avg_grade, 2),
            "recent_grades": recent_grades,
            "homework_list": homework_list,
            "unread_notifications": unread_count
        }
    )
