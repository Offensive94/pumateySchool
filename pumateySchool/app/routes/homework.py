from fastapi import APIRouter, Depends, Request, Form, HTTPException, status, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime
from typing import Optional
import os
import uuid

from app.database import get_db
from app.models import User, Homework, HomeworkSubmission, Subject, RoleEnum
from app.utils.auth import get_current_active_user
from app.services.notification_service import NotificationService
from app.services.audit_service import AuditService
from app.config import settings

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def homework_list(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Список домашних заданий"""
    
    query = select(Homework)
    
    if current_user.role == RoleEnum.STUDENT:
        # Ученик видит задания для своего класса
        query = query.where(Homework.class_name == current_user.class_name)
    elif current_user.role == RoleEnum.TEACHER:
        # Учитель видит свои задания
        query = query.where(Homework.teacher_id == current_user.id)
    
    query = query.order_by(Homework.created_at.desc())
    
    result = db.execute(query)
    homework_list = result.scalars().all()
    
    # Для ученика получаем информацию о сдаче
    submissions_dict = {}
    if current_user.role == RoleEnum.STUDENT:
        submissions_query = select(HomeworkSubmission).where(
            HomeworkSubmission.student_id == current_user.id
        )
        submissions_result = db.execute(submissions_query)
        submissions = submissions_result.scalars().all()
        submissions_dict = {s.homework_id: s for s in submissions}
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "homework/list.html",
        {
            "request": request,
            "title": "Домашние задания",
            "user": current_user,
            "homework_list": homework_list,
            "submissions": submissions_dict,
            "unread_notifications": unread_count
        }
    )


@router.get("/create", response_class=HTMLResponse)
async def create_homework_form(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Форма создания домашнего задания"""
    
    # Только учителя и администрация могут создавать ДЗ
    if current_user.role not in [RoleEnum.TEACHER, RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Получаем предметы
    subjects_query = select(Subject)
    if current_user.role == RoleEnum.TEACHER:
        subject_ids = [s.id for s in current_user.subjects_teaching]
        subjects_query = subjects_query.where(Subject.id.in_(subject_ids))
    
    subjects_result = await db.execute(subjects_query)
    subjects = subjects_result.scalars().all()
    
    # Получаем список классов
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
        "homework/create.html",
        {
            "request": request,
            "title": "Создать домашнее задание",
            "user": current_user,
            "subjects": subjects,
            "classes": classes,
            "unread_notifications": unread_count
        }
    )


@router.post("/create")
async def create_homework(
    request: Request,
    subject_id: int = Form(...),
    class_name: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    deadline: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Создание домашнего задания"""
    
    # Проверяем права
    if current_user.role not in [RoleEnum.TEACHER, RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Проверяем предмет
    subject_result = await db.execute(select(Subject).where(Subject.id == subject_id))
    subject = subject_result.scalar_one_or_none()
    if not subject:
        raise HTTPException(status_code=404, detail="Предмет не найден")
    
    # Если учитель, проверяем что это его предмет
    if current_user.role == RoleEnum.TEACHER:
        if subject.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Вы не можете создавать задания по этому предмету")
    
    # Парсим дедлайн
    parsed_deadline = None
    if deadline:
        try:
            parsed_deadline = datetime.fromisoformat(deadline)
        except ValueError:
            pass
    
    # Создаем домашнее задание
    new_homework = Homework(
        subject_id=subject_id,
        teacher_id=current_user.id,
        title=title,
        description=description,
        deadline=parsed_deadline,
        class_name=class_name
    )
    
    db.add(new_homework)
    await db.commit()
    await db.refresh(new_homework)
    
    # Логируем создание
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="create_homework",
        entity_type="homework",
        entity_id=new_homework.id,
        details={"subject_id": subject_id, "class_name": class_name},
        ip_address=request.client.host
    )
    
    # Получаем учеников класса для уведомлений
    students_query = select(User).where(
        and_(
            User.role == RoleEnum.STUDENT,
            User.class_name == class_name
        )
    )
    students_result = await db.execute(students_query)
    students = students_result.scalars().all()
    student_ids = [s.id for s in students]
    
    # Отправляем уведомления
    await NotificationService.notify_new_homework(
        db=db,
        student_ids=student_ids,
        subject_name=subject.name,
        homework_title=title,
        deadline=parsed_deadline
    )
    
    return RedirectResponse(url="/homework?success=created", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{homework_id}", response_class=HTMLResponse)
async def view_homework(
    request: Request,
    homework_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Просмотр домашнего задания"""
    
    # Получаем задание
    homework_result = await db.execute(select(Homework).where(Homework.id == homework_id))
    homework = homework_result.scalar_one_or_none()
    
    if not homework:
        raise HTTPException(status_code=404, detail="Домашнее задание не найдено")
    
    # Проверяем доступ
    if current_user.role == RoleEnum.STUDENT:
        if homework.class_name != current_user.class_name:
            raise HTTPException(status_code=403, detail="Доступ запрещен")
    
    # Получаем информацию о сдаче (для ученика)
    submission = None
    if current_user.role == RoleEnum.STUDENT:
        submission_result = await db.execute(
            select(HomeworkSubmission).where(
                and_(
                    HomeworkSubmission.homework_id == homework_id,
                    HomeworkSubmission.student_id == current_user.id
                )
            )
        )
        submission = submission_result.scalar_one_or_none()
    
    # Получаем все сдачи (для учителя)
    submissions = []
    if current_user.role in [RoleEnum.TEACHER, RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        submissions_result = await db.execute(
            select(HomeworkSubmission).where(
                HomeworkSubmission.homework_id == homework_id
            )
        )
        submissions = submissions_result.scalars().all()
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "homework/view.html",
        {
            "request": request,
            "title": homework.title,
            "user": current_user,
            "homework": homework,
            "submission": submission,
            "submissions": submissions,
            "unread_notifications": unread_count
        }
    )


@router.post("/{homework_id}/submit")
async def submit_homework(
    request: Request,
    homework_id: int,
    text_answer: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Сдача домашнего задания"""
    
    # Только ученики могут сдавать ДЗ
    if current_user.role != RoleEnum.STUDENT:
        raise HTTPException(status_code=403, detail="Только ученики могут сдавать домашние задания")
    
    # Получаем задание
    homework_result = await db.execute(select(Homework).where(Homework.id == homework_id))
    homework = homework_result.scalar_one_or_none()
    
    if not homework:
        raise HTTPException(status_code=404, detail="Домашнее задание не найдено")
    
    # Проверяем класс
    if homework.class_name != current_user.class_name:
        raise HTTPException(status_code=403, detail="Это задание не для вашего класса")
    
    # Проверяем, не сдано ли уже
    existing_submission = await db.execute(
        select(HomeworkSubmission).where(
            and_(
                HomeworkSubmission.homework_id == homework_id,
                HomeworkSubmission.student_id == current_user.id
            )
        )
    )
    if existing_submission.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Вы уже сдали это задание")
    
    # Проверяем наличие ответа
    if not text_answer and not file:
        raise HTTPException(status_code=400, detail="Необходимо предоставить текстовый ответ или файл")
    
    # Сохраняем файл, если есть
    file_path = None
    if file and file.filename:
        # Создаем директорию для загрузок, если её нет
        upload_dir = os.path.join(settings.UPLOAD_DIR, "homework")
        os.makedirs(upload_dir, exist_ok=True)
        
        # Генерируем уникальное имя файла
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        # Сохраняем файл
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
    
    # Проверяем дедлайн
    is_late = False
    if homework.deadline:
        is_late = datetime.utcnow() > homework.deadline
    
    # Создаем сдачу
    submission = HomeworkSubmission(
        homework_id=homework_id,
        student_id=current_user.id,
        text_answer=text_answer,
        file_path=file_path,
        is_late=is_late
    )
    
    db.add(submission)
    await db.commit()
    
    # Логируем
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="submit_homework",
        entity_type="homework_submission",
        entity_id=submission.id,
        details={"homework_id": homework_id, "is_late": is_late},
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/homework/{homework_id}?success=submitted",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/{homework_id}/delete")
async def delete_homework(
    request: Request,
    homework_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Удаление домашнего задания"""
    
    # Получаем задание
    homework_result = await db.execute(select(Homework).where(Homework.id == homework_id))
    homework = homework_result.scalar_one_or_none()
    
    if not homework:
        raise HTTPException(status_code=404, detail="Домашнее задание не найдено")
    
    # Проверяем права
    if current_user.role == RoleEnum.TEACHER:
        if homework.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Вы можете удалять только свои задания")
    elif current_user.role not in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Логируем удаление
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="delete_homework",
        entity_type="homework",
        entity_id=homework_id,
        ip_address=request.client.host
    )
    
    # Удаляем задание
    await db.delete(homework)
    await db.commit()
    
    return RedirectResponse(url="/homework?success=deleted", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/{homework_id}/edit", response_class=HTMLResponse)
async def edit_homework_form(
    request: Request,
    homework_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Форма редактирования домашнего задания"""
    
    # Получаем задание
    homework_result = await db.execute(select(Homework).where(Homework.id == homework_id))
    homework = homework_result.scalar_one_or_none()
    
    if not homework:
        raise HTTPException(status_code=404, detail="Домашнее задание не найдено")
    
    # Проверяем права
    if current_user.role == RoleEnum.TEACHER:
        if homework.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Вы можете редактировать только свои задания")
    elif current_user.role not in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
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
        "homework/edit.html",
        {
            "request": request,
            "title": "Редактировать задание",
            "user": current_user,
            "homework": homework,
            "subjects": subjects,
            "unread_notifications": unread_count
        }
    )


@router.post("/{homework_id}/edit")
async def edit_homework(
    request: Request,
    homework_id: int,
    title: str = Form(...),
    description: str = Form(...),
    deadline: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Редактирование домашнего задания"""
    
    # Получаем задание
    homework_result = await db.execute(select(Homework).where(Homework.id == homework_id))
    homework = homework_result.scalar_one_or_none()
    
    if not homework:
        raise HTTPException(status_code=404, detail="Домашнее задание не найдено")
    
    # Проверяем права
    if current_user.role == RoleEnum.TEACHER:
        if homework.teacher_id != current_user.id:
            raise HTTPException(status_code=403, detail="Вы можете редактировать только свои задания")
    elif current_user.role not in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    # Парсим дедлайн
    parsed_deadline = None
    if deadline:
        try:
            parsed_deadline = datetime.fromisoformat(deadline)
        except ValueError:
            pass
    
    # Обновляем
    homework.title = title
    homework.description = description
    homework.deadline = parsed_deadline
    
    await db.commit()
    
    # Логируем
    await AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="update_homework",
        entity_type="homework",
        entity_id=homework_id,
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url=f"/homework/{homework_id}?success=updated",
        status_code=status.HTTP_303_SEE_OTHER
    )
