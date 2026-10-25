from fastapi import APIRouter, Depends, Request, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from typing import Optional
from datetime import date

from app.database import get_db
from app.models import User, RoleEnum
from app.utils.auth import (
    get_current_active_user,
    get_password_hash,
    can_manage_users,
    can_create_students,
    require_head_teacher
)
from app.services.notification_service import NotificationService
from app.services.audit_service import AuditService

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def users_list(
    request: Request,
    role: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Список пользователей"""
    
    query = select(User)
    
    # Фильтр по роли
    if role:
        try:
            role_enum = RoleEnum(role)
            query = query.where(User.role == role_enum)
        except ValueError:
            pass
    
    # Поиск
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            or_(
                User.username.ilike(search_pattern),
                User.email.ilike(search_pattern),
                User.first_name.ilike(search_pattern),
                User.last_name.ilike(search_pattern),
                User.student_id.ilike(search_pattern)
            )
        )
    
    query = query.order_by(User.role, User.last_name, User.first_name)
    
    result = await db.execute(query)
    users = result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "users/list.html",
        {
            "request": request,
            "title": "Управление пользователями",
            "user": current_user,
            "users": users,
            "selected_role": role,
            "search_query": search,
            "roles": RoleEnum,
            "unread_notifications": unread_count
        }
    )


@router.get("/create", response_class=HTMLResponse)
async def create_user_form(
    request: Request,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Форма создания пользователя"""
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "users/create.html",
        {
            "request": request,
            "title": "Создать пользователя",
            "user": current_user,
            "roles": RoleEnum,
            "unread_notifications": unread_count
        }
    )


@router.post("/create")
async def create_user(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    middle_name: Optional[str] = Form(None),
    phone: Optional[str] = Form(None),
    role: str = Form(...),
    class_name: Optional[str] = Form(None),
    student_id: Optional[str] = Form(None),
    date_of_birth: Optional[str] = Form(None),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Создание пользователя"""
    
    # Проверяем права на создание учеников
    try:
        role_enum = RoleEnum(role)
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверная роль")
    
    if role_enum == RoleEnum.STUDENT and not can_create_students(current_user):
        raise HTTPException(status_code=403, detail="Недостаточно прав для создания учеников")
    
    # Проверяем уникальность username
    existing_user = await db.execute(select(User).where(User.username == username))
    if existing_user.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Пользователь с таким именем уже существует")
    
    # Проверяем уникальность email
    existing_email = await db.execute(select(User).where(User.email == email))
    if existing_email.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email уже используется")
    
    # Проверяем уникальность student_id для учеников
    if student_id:
        existing_student_id = await db.execute(select(User).where(User.student_id == student_id))
        if existing_student_id.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="ID ученика уже используется")
    
    # Парсим дату рождения
    parsed_date = None
    if date_of_birth:
        try:
            parsed_date = date.fromisoformat(date_of_birth)
        except ValueError:
            pass
    
    # Создаем пользователя
    new_user = User(
        username=username,
        email=email,
        hashed_password=get_password_hash(password),
        first_name=first_name,
        last_name=last_name,
        middle_name=middle_name,
        phone=phone,
        role=role_enum,
        class_name=class_name if role_enum == RoleEnum.STUDENT else None,
        student_id=student_id if role_enum == RoleEnum.STUDENT else None,
        date_of_birth=parsed_date,
        is_active=True,
        is_verified=True
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    # Логируем создание
    await AuditService.log_user_created(
        db=db,
        creator_id=current_user.id,
        new_user_id=new_user.id,
        new_user_role=role,
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/users?success=created", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{user_id}/edit", response_class=HTMLResponse)
async def edit_user_form(
    request: Request,
    user_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Форма редактирования пользователя"""
    
    # Получаем пользователя
    user_result = await db.execute(select(User).where(User.id == user_id))
    user_to_edit = user_result.scalar_one_or_none()
    
    if not user_to_edit:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "users/edit.html",
        {
            "request": request,
            "title": "Редактировать пользователя",
            "user": current_user,
            "user_to_edit": user_to_edit,
            "roles": RoleEnum,
            "unread_notifications": unread_count
        }
    )


@router.post("/{user_id}/edit")
async def edit_user(
    request: Request,
    user_id: int,
    email: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    middle_name: Optional[str] = Form(None),
    phone: Optional[str] = Form(None),
    role: str = Form(...),
    class_name: Optional[str] = Form(None),
    student_id: Optional[str] = Form(None),
    date_of_birth: Optional[str] = Form(None),
    is_active: bool = Form(False),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Редактирование пользователя"""
    
    # Получаем пользователя
    user_result = await db.execute(select(User).where(User.id == user_id))
    user_to_edit = user_result.scalar_one_or_none()
    
    if not user_to_edit:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Проверяем роль
    try:
        role_enum = RoleEnum(role)
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверная роль")
    
    # Сохраняем старые значения для аудита
    old_values = {
        "email": user_to_edit.email,
        "first_name": user_to_edit.first_name,
        "last_name": user_to_edit.last_name,
        "middle_name": user_to_edit.middle_name,
        "phone": user_to_edit.phone,
        "role": user_to_edit.role.value,
        "class_name": user_to_edit.class_name,
        "student_id": user_to_edit.student_id,
        "is_active": user_to_edit.is_active
    }
    
    # Проверяем уникальность email
    if email != user_to_edit.email:
        existing_email = await db.execute(select(User).where(User.email == email))
        if existing_email.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email уже используется")
    
    # Проверяем уникальность student_id
    if student_id and student_id != user_to_edit.student_id:
        existing_student_id = await db.execute(select(User).where(User.student_id == student_id))
        if existing_student_id.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="ID ученика уже используется")
    
    # Парсим дату рождения
    parsed_date = user_to_edit.date_of_birth
    if date_of_birth:
        try:
            parsed_date = date.fromisoformat(date_of_birth)
        except ValueError:
            pass
    
    # Обновляем данные
    user_to_edit.email = email
    user_to_edit.first_name = first_name
    user_to_edit.last_name = last_name
    user_to_edit.middle_name = middle_name
    user_to_edit.phone = phone
    user_to_edit.role = role_enum
    user_to_edit.class_name = class_name if role_enum == RoleEnum.STUDENT else None
    user_to_edit.student_id = student_id if role_enum == RoleEnum.STUDENT else None
    user_to_edit.date_of_birth = parsed_date
    user_to_edit.is_active = is_active
    
    await db.commit()
    
    # Логируем изменение
    new_values = {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "middle_name": middle_name,
        "phone": phone,
        "role": role,
        "class_name": class_name,
        "student_id": student_id,
        "is_active": is_active
    }
    
    await AuditService.log_user_updated(
        db=db,
        updater_id=current_user.id,
        updated_user_id=user_id,
        changes={"old": old_values, "new": new_values},
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/users?success=updated", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{user_id}/delete")
async def delete_user(
    request: Request,
    user_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Удаление пользователя"""
    
    # Получаем пользователя
    user_result = await db.execute(select(User).where(User.id == user_id))
    user_to_delete = user_result.scalar_one_or_none()
    
    if not user_to_delete:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Нельзя удалить самого себя
    if user_to_delete.id == current_user.id:
        raise HTTPException(status_code=400, detail="Нельзя удалить самого себя")
    
    # Логируем удаление
    await AuditService.log_user_deleted(
        db=db,
        deleter_id=current_user.id,
        deleted_user_id=user_id,
        ip_address=request.client.host
    )
    
    # Удаляем пользователя
    await db.delete(user_to_delete)
    await db.commit()
    
    return RedirectResponse(url="/users?success=deleted", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{user_id}/view", response_class=HTMLResponse)
async def view_user(
    request: Request,
    user_id: int,
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Просмотр информации о пользователе"""
    
    # Получаем пользователя
    user_result = await db.execute(select(User).where(User.id == user_id))
    user_to_view = user_result.scalar_one_or_none()
    
    if not user_to_view:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Получаем историю активности
    activity_logs = await AuditService.get_user_activity(db, user_id, days=30)
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "users/view.html",
        {
            "request": request,
            "title": f"Пользователь: {user_to_view.last_name} {user_to_view.first_name}",
            "user": current_user,
            "user_to_view": user_to_view,
            "activity_logs": activity_logs,
            "unread_notifications": unread_count
        }
    )


@router.post("/{user_id}/reset-password")
async def reset_user_password(
    request: Request,
    user_id: int,
    new_password: str = Form(...),
    current_user: User = Depends(require_head_teacher),
    db: AsyncSession = Depends(get_db)
):
    """Сброс пароля пользователя"""
    
    # Получаем пользователя
    user_result = await db.execute(select(User).where(User.id == user_id))
    user_to_update = user_result.scalar_one_or_none()
    
    if not user_to_update:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Проверяем длину пароля
    if len(new_password) < 8:
        raise HTTPException(status_code=400, detail="Пароль должен содержать минимум 8 символов")
    
    # Обновляем пароль
    user_to_update.hashed_password = get_password_hash(new_password)
    await db.commit()
    
    # Логируем сброс пароля
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="reset_password",
        entity_type="user",
        entity_id=user_id,
        details={"reset_by": current_user.id},
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/users/{user_id}/view?password_reset=1",
        status_code=status.HTTP_303_SEE_OTHER
    )
