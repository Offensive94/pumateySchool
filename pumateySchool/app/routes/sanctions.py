from fastapi import APIRouter, Depends, Request, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime
from typing import Optional

from app.database import get_db
from app.models import User, Sanction, SanctionTypeEnum, RoleEnum
from app.utils.auth import get_current_active_user, can_issue_sanctions
from app.services.notification_service import NotificationService
from app.services.audit_service import AuditService

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def sanctions_list(
    request: Request,
    student_id: Optional[int] = None,
    active_only: bool = True,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Список санкций"""
    
    # Проверяем права
    if current_user.role == RoleEnum.STUDENT:
        # Ученик видит только свои санкции
        student_id = current_user.id
    elif not can_issue_sanctions(current_user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    query = select(Sanction)
    
    if student_id:
        query = query.where(Sanction.student_id == student_id)
    
    if active_only:
        query = query.where(Sanction.is_active == True)
    
    query = query.order_by(Sanction.created_at.desc())
    
    result = await db.execute(query)
    sanctions = result.scalars().all()
    
    # Получаем список учеников для фильтра
    students = []
    if current_user.role != RoleEnum.STUDENT:
        students_query = select(User).where(User.role == RoleEnum.STUDENT).order_by(User.last_name, User.first_name)
        students_result = await db.execute(students_query)
        students = students_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "sanctions/list.html",
        {
            "request": request,
            "title": "Санкции",
            "user": current_user,
            "sanctions": sanctions,
            "students": students,
            "selected_student_id": student_id,
            "active_only": active_only,
            "sanction_types": SanctionTypeEnum,
            "unread_notifications": unread_count
        }
    )


@router.get("/create", response_class=HTMLResponse)
async def create_sanction_form(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Форма создания санкции"""
    
    # Проверяем права
    if not can_issue_sanctions(current_user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем список учеников
    students_query = select(User).where(User.role == RoleEnum.STUDENT).order_by(User.class_name, User.last_name, User.first_name)
    students_result = await db.execute(students_query)
    students = students_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "sanctions/create.html",
        {
            "request": request,
            "title": "Выдать санкцию",
            "user": current_user,
            "students": students,
            "sanction_types": SanctionTypeEnum,
            "unread_notifications": unread_count
        }
    )


@router.post("/create")
async def create_sanction(
    request: Request,
    student_id: int = Form(...),
    sanction_type: str = Form(...),
    reason: str = Form(...),
    description: Optional[str] = Form(None),
    behavior_points: int = Form(0),
    valid_until: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Создание санкции"""
    
    # Проверяем права
    if not can_issue_sanctions(current_user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Проверяем тип санкции
    try:
        sanction_type_enum = SanctionTypeEnum(sanction_type)
    except ValueError:
        raise HTTPException(status_code=400, detail="Неверный тип санкции")
    
    # Проверяем существование ученика
    student_result = await db.execute(select(User).where(User.id == student_id))
    student = student_result.scalar_one_or_none()
    if not student or student.role != RoleEnum.STUDENT:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    
    # Парсим дату окончания
    parsed_valid_until = None
    if valid_until:
        try:
            parsed_valid_until = datetime.fromisoformat(valid_until)
        except ValueError:
            pass
    
    # Создаем санкцию
    new_sanction = Sanction(
        student_id=student_id,
        issued_by=current_user.id,
        sanction_type=sanction_type_enum,
        reason=reason,
        description=description,
        behavior_points=behavior_points,
        valid_until=parsed_valid_until,
        is_active=True
    )
    
    db.add(new_sanction)
    await db.commit()
    await db.refresh(new_sanction)
    
    # Логируем создание
    await AuditService.log_sanction_issued(
        db=db,
        issuer_id=current_user.id,
        sanction_id=new_sanction.id,
        student_id=student_id,
        sanction_type=sanction_type,
        ip_address=request.client.host
    )
    
    # Отправляем уведомление ученику
    issuer_name = f"{current_user.last_name} {current_user.first_name}"
    await NotificationService.notify_sanction(
        db=db,
        student_id=student_id,
        sanction_type=sanction_type,
        reason=reason,
        issued_by_name=issuer_name
    )
    
    return RedirectResponse(url="/sanctions?success=created", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{sanction_id}/view", response_class=HTMLResponse)
async def view_sanction(
    request: Request,
    sanction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Просмотр санкции"""
    
    # Получаем санкцию
    sanction_result = await db.execute(select(Sanction).where(Sanction.id == sanction_id))
    sanction = sanction_result.scalar_one_or_none()
    
    if not sanction:
        raise HTTPException(status_code=404, detail="Санкция не найдена")
    
    # Проверяем доступ
    if current_user.role == RoleEnum.STUDENT:
        if sanction.student_id != current_user.id:
            raise HTTPException(status_code=403, detail="Доступ запрещен")
    elif not can_issue_sanctions(current_user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "sanctions/view.html",
        {
            "request": request,
            "title": "Санкция",
            "user": current_user,
            "sanction": sanction,
            "unread_notifications": unread_count
        }
    )


@router.post("/{sanction_id}/resolve")
async def resolve_sanction(
    request: Request,
    sanction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Снятие санкции"""
    
    # Проверяем права (только администрация может снимать санкции)
    if current_user.role not in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем санкцию
    sanction_result = await db.execute(select(Sanction).where(Sanction.id == sanction_id))
    sanction = sanction_result.scalar_one_or_none()
    
    if not sanction:
        raise HTTPException(status_code=404, detail="Санкция не найдена")
    
    # Снимаем санкцию
    sanction.is_active = False
    sanction.resolved_at = datetime.utcnow()
    
    await db.commit()
    
    # Логируем
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="resolve_sanction",
        entity_type="sanction",
        entity_id=sanction_id,
        details={"student_id": sanction.student_id},
        ip_address=request.client.host
    )
    
    # Уведомляем ученика
    await NotificationService.create_notification(
        db=db,
        user_id=sanction.student_id,
        title="Санкция снята",
        message=f"Санкция '{sanction.sanction_type.value}' была снята администрацией",
        notification_type="sanction"
    )
    
    return RedirectResponse(
        url=f"/sanctions/{sanction_id}/view?success=resolved",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/student/{student_id}/history", response_class=HTMLResponse)
async def student_sanctions_history(
    request: Request,
    student_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """История санкций ученика"""
    
    # Проверяем доступ
    if current_user.role == RoleEnum.STUDENT:
        if student_id != current_user.id:
            raise HTTPException(status_code=403, detail="Доступ запрещен")
    elif not can_issue_sanctions(current_user):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем ученика
    student_result = await db.execute(select(User).where(User.id == student_id))
    student = student_result.scalar_one_or_none()
    
    if not student or student.role != RoleEnum.STUDENT:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    
    # Получаем все санкции ученика
    sanctions_query = select(Sanction).where(
        Sanction.student_id == student_id
    ).order_by(Sanction.created_at.desc())
    
    sanctions_result = await db.execute(sanctions_query)
    sanctions = sanctions_result.scalars().all()
    
    # Статистика
    active_sanctions = [s for s in sanctions if s.is_active]
    total_behavior_points = sum(s.behavior_points for s in active_sanctions)
    
    # Группируем по типам
    sanctions_by_type = {}
    for sanction in sanctions:
        sanction_type = sanction.sanction_type.value
        if sanction_type not in sanctions_by_type:
            sanctions_by_type[sanction_type] = 0
        sanctions_by_type[sanction_type] += 1
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "sanctions/history.html",
        {
            "request": request,
            "title": f"История санкций: {student.last_name} {student.first_name}",
            "user": current_user,
            "student": student,
            "sanctions": sanctions,
            "active_sanctions_count": len(active_sanctions),
            "total_behavior_points": total_behavior_points,
            "sanctions_by_type": sanctions_by_type,
            "unread_notifications": unread_count
        }
    )


@router.get("/{sanction_id}/edit", response_class=HTMLResponse)
async def edit_sanction_form(
    request: Request,
    sanction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Форма редактирования санкции"""
    
    # Только администрация может редактировать санкции
    if current_user.role not in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем санкцию
    sanction_result = await db.execute(select(Sanction).where(Sanction.id == sanction_id))
    sanction = sanction_result.scalar_one_or_none()
    
    if not sanction:
        raise HTTPException(status_code=404, detail="Санкция не найдена")
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "sanctions/edit.html",
        {
            "request": request,
            "title": "Редактировать санкцию",
            "user": current_user,
            "sanction": sanction,
            "sanction_types": SanctionTypeEnum,
            "unread_notifications": unread_count
        }
    )


@router.post("/{sanction_id}/edit")
async def edit_sanction(
    request: Request,
    sanction_id: int,
    reason: str = Form(...),
    description: Optional[str] = Form(None),
    behavior_points: int = Form(0),
    valid_until: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Редактирование санкции"""
    
    # Только администрация может редактировать санкции
    if current_user.role not in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем санкцию
    sanction_result = await db.execute(select(Sanction).where(Sanction.id == sanction_id))
    sanction = sanction_result.scalar_one_or_none()
    
    if not sanction:
        raise HTTPException(status_code=404, detail="Санкция не найдена")
    
    # Парсим дату окончания
    parsed_valid_until = None
    if valid_until:
        try:
            parsed_valid_until = datetime.fromisoformat(valid_until)
        except ValueError:
            pass
    
    # Обновляем санкцию
    sanction.reason = reason
    sanction.description = description
    sanction.behavior_points = behavior_points
    sanction.valid_until = parsed_valid_until
    
    await db.commit()
    
    # Логируем
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="update_sanction",
        entity_type="sanction",
        entity_id=sanction_id,
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/sanctions/{sanction_id}/view?success=updated",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/{sanction_id}/delete")
async def delete_sanction(
    request: Request,
    sanction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Удаление санкции"""
    
    # Только директор может удалять санкции
    if current_user.role != RoleEnum.DIRECTOR:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем санкцию
    sanction_result = await db.execute(select(Sanction).where(Sanction.id == sanction_id))
    sanction = sanction_result.scalar_one_or_none()
    
    if not sanction:
        raise HTTPException(status_code=404, detail="Санкция не найдена")
    
    # Логируем удаление
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="delete_sanction",
        entity_type="sanction",
        entity_id=sanction_id,
        details={"student_id": sanction.student_id, "type": sanction.sanction_type.value},
        ip_address=request.client.host
    )
    
    # Удаляем санкцию
    await db.delete(sanction)
    await db.commit()
    
    return RedirectResponse(url="/sanctions?success=deleted", status_code=status.HTTP_303_SEE_OTHER)
