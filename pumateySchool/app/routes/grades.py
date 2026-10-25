from fastapi import APIRouter, Depends, Request, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from datetime import date, datetime
from typing import Optional

from app.database import get_db
from app.models import User, Grade, Subject, RoleEnum
from app.utils.auth import get_current_active_user, can_manage_grades
from app.services.notification_service import NotificationService
from app.services.audit_service import AuditService

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def grades_list(
    request: Request,
    subject_id: Optional[int] = None,
    student_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Список оценок"""
    
    # Формируем запрос в зависимости от роли
    query = select(Grade)
    
    if current_user.role == RoleEnum.STUDENT:
        # Ученик видит только свои оценки
        query = query.where(Grade.student_id == current_user.id)
    elif current_user.role == RoleEnum.TEACHER:
        # Учитель видит оценки по своим предметам
        subject_ids = [s.id for s in current_user.subjects_teaching]
        query = query.where(Grade.subject_id.in_(subject_ids))
    
    # Применяем фильтры
    if subject_id:
        query = query.where(Grade.subject_id == subject_id)
    if student_id and current_user.role != RoleEnum.STUDENT:
        query = query.where(Grade.student_id == student_id)
    
    query = query.order_by(Grade.date.desc(), Grade.created_at.desc())
    
    result = db.execute(query)
    grades = result.scalars().all()
    
    # Получаем список предметов для фильтра
    subjects_query = select(Subject)
    if current_user.role == RoleEnum.TEACHER:
        subject_ids = [s.id for s in current_user.subjects_teaching]
        subjects_query = subjects_query.where(Subject.id.in_(subject_ids))
    
    subjects_result = db.execute(subjects_query)
    subjects = subjects_result.scalars().all()
    
    # Получаем список учеников для фильтра (только для учителей и админов)
    students = []
    if current_user.role != RoleEnum.STUDENT:
        students_query = select(User).where(User.role == RoleEnum.STUDENT).order_by(User.last_name, User.first_name)
        students_result = await db.execute(students_query)
        students = students_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "grades/list.html",
        {
            "request": request,
            "title": "Оценки",
            "user": current_user,
            "grades": grades,
            "subjects": subjects,
            "students": students,
            "selected_subject_id": subject_id,
            "selected_student_id": student_id,
            "unread_notifications": unread_count
        }
    )


@router.get("/create", response_class=HTMLResponse)
async def create_grade_form(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Форма создания оценки"""
    
    # Проверяем права
    if current_user.role not in [RoleEnum.TEACHER, RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем предметы
    subjects_query = select(Subject)
    if current_user.role == RoleEnum.TEACHER:
        subject_ids = [s.id for s in current_user.subjects_teaching]
        subjects_query = subjects_query.where(Subject.id.in_(subject_ids))
    
    subjects_result = await db.execute(subjects_query)
    subjects = subjects_result.scalars().all()
    
    # Получаем учеников
    students_query = select(User).where(User.role == RoleEnum.STUDENT).order_by(User.class_name, User.last_name, User.first_name)
    students_result = await db.execute(students_query)
    students = students_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "grades/create.html",
        {
            "request": request,
            "title": "Выставить оценку",
            "user": current_user,
            "subjects": subjects,
            "students": students,
            "unread_notifications": unread_count
        }
    )


@router.post("/create")
async def create_grade(
    request: Request,
    student_id: int = Form(...),
    subject_id: int = Form(...),
    grade: int = Form(...),
    comment: Optional[str] = Form(None),
    grade_date: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Создание оценки"""
    
    # Проверяем права
    if not can_manage_grades(current_user, subject_id):
        raise HTTPException(status_code=403, detail="Недостаточно прав для выставления оценок по этому предмету")
    
    # Проверяем валидность оценки (1-5)
    if grade < 1 or grade > 5:
        raise HTTPException(status_code=400, detail="Оценка должна быть от 1 до 5")
    
    # Проверяем существование ученика
    student_result = await db.execute(select(User).where(User.id == student_id))
    student = student_result.scalar_one_or_none()
    if not student or student.role != RoleEnum.STUDENT:
        raise HTTPException(status_code=404, detail="Ученик не найден")
    
    # Проверяем существование предмета
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Парсим дату
    if grade_date:
        try:
            parsed_date = datetime.strptime(grade_date, "%Y-%m-%d").date()
        except ValueError:
            parsed_date = date.today()
    else:
        parsed_date = date.today()
    
    # Создаем оценку
    new_grade = Grade(
        student_id=student_id,
        subject_id=subject_id,
        teacher_id=current_user.id,
        grade=grade,
        comment=comment,
        date=parsed_date
    )
    
    db.add(new_grade)
    await db.commit()
    await db.refresh(new_grade)
    
    # Логируем создание оценки
    await AuditService.log_grade_created(
        db=db,
        teacher_id=current_user.id,
        grade_id=new_grade.id,
        student_id=student_id,
        subject_id=subject_id,
        grade_value=grade,
        ip_address=request.client.host
    )
    
    # Отправляем уведомление ученику
    teacher_name = f"{current_user.last_name} {current_user.first_name}"
    await NotificationService.notify_new_grade(
        db=db,
        student_id=student_id,
        subject_name=subject.name,
        grade=grade,
        teacher_name=teacher_name
    )
    
    return RedirectResponse(url="/grades?success=created", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{grade_id}/edit", response_class=HTMLResponse)
async def edit_grade_form(
    request: Request,
    grade_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Форма редактирования оценки"""
    
    # Получаем оценку
    grade_result = await db.execute(select(Grade).where(Grade.id == grade_id))
    grade_obj = grade_result.scalar_one_or_none()
    
    if not grade_obj:
        raise HTTPException(status_code=404, detail="Оценка не найдена")
    
    # Проверяем права
    if not can_manage_grades(current_user, grade_obj.subject_id):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем предметы
    subjects_query = select(Subject)
    if current_user.role == RoleEnum.TEACHER:
        subject_ids = [s.id for s in current_user.subjects_teaching]
        subjects_query = subjects_query.where(Subject.id.in_(subject_ids))
    
    subjects_result = await db.execute(subjects_query)
    subjects = subjects_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "grades/edit.html",
        {
            "request": request,
            "title": "Редактировать оценку",
            "user": current_user,
            "grade": grade_obj,
            "subjects": subjects,
            "unread_notifications": unread_count
        }
    )


@router.post("/{grade_id}/edit")
async def edit_grade(
    request: Request,
    grade_id: int,
    grade: int = Form(...),
    comment: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Редактирование оценки"""
    
    # Получаем оценку
    grade_result = await db.execute(select(Grade).where(Grade.id == grade_id))
    grade_obj = grade_result.scalar_one_or_none()
    
    if not grade_obj:
        raise HTTPException(status_code=404, detail="Оценка не найдена")
    
    # Проверяем права
    if not can_manage_grades(current_user, grade_obj.subject_id):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Проверяем валидность оценки
    if grade < 1 or grade > 5:
        raise HTTPException(status_code=400, detail="Оценка должна быть от 1 до 5")
    
    # Сохраняем старое значение для аудита
    old_grade = grade_obj.grade
    
    # Обновляем оценку
    grade_obj.grade = grade
    grade_obj.comment = comment
    
    await db.commit()
    
    # Логируем изменение
    await AuditService.log_grade_updated(
        db=db,
        teacher_id=current_user.id,
        grade_id=grade_id,
        old_value=old_grade,
        new_value=grade,
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/grades?success=updated", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/{grade_id}/delete")
async def delete_grade(
    request: Request,
    grade_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Удаление оценки"""
    
    # Получаем оценку
    grade_result = await db.execute(select(Grade).where(Grade.id == grade_id))
    grade_obj = grade_result.scalar_one_or_none()
    
    if not grade_obj:
        raise HTTPException(status_code=404, detail="Оценка не найдена")
    
    # Проверяем права
    if not can_manage_grades(current_user, grade_obj.subject_id):
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Логируем удаление
    await AuditService.log_grade_deleted(
        db=db,
        teacher_id=current_user.id,
        grade_id=grade_id,
        ip_address=request.client.host
    )
    
    # Удаляем оценку
    await db.delete(grade_obj)
    await db.commit()
    
    return RedirectResponse(url="/grades?success=deleted", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/diary", response_class=HTMLResponse)
async def diary(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Электронный дневник"""
    
    student_id = current_user.id if current_user.role == RoleEnum.STUDENT else None
    
    if not student_id:
        raise HTTPException(status_code=403, detail="Дневник доступен только ученикам")
    
    # Получаем все оценки ученика, сгруппированные по предметам
    grades_query = select(Grade).where(
        Grade.student_id == student_id
    ).order_by(Grade.date.desc())
    
    grades_result = await db.execute(grades_query)
    all_grades = grades_result.scalars().all()
    
    # Группируем по предметам
    grades_by_subject = {}
    for grade in all_grades:
        if grade.subject_id not in grades_by_subject:
            grades_by_subject[grade.subject_id] = {
                "subject": grade.subject,
                "grades": []
            }
        grades_by_subject[grade.subject_id]["grades"].append(grade)
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "grades/diary.html",
        {
            "request": request,
            "title": "Электронный дневник",
            "user": current_user,
            "grades_by_subject": grades_by_subject,
            "unread_notifications": unread_count
        }
    )
