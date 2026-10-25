from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, func
from datetime import datetime, timedelta

from app.database import get_db
from app.models import User, Grade, Homework, Notification, Sanction, RoleEnum
from app.utils.auth import get_current_active_user
from app.services.notification_service import NotificationService

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Главная страница дашборда (перенаправляет в зависимости от роли)"""
    
    # Получаем количество непрочитанных уведомлений
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    # В зависимости от роли показываем разные дашборды
    if current_user.role == RoleEnum.STUDENT:
        return student_dashboard(request, current_user, db, unread_count)
    elif current_user.role == RoleEnum.TEACHER:
        return teacher_dashboard(request, current_user, db, unread_count)
    elif current_user.role in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        return admin_dashboard(request, current_user, db, unread_count)
    elif current_user.role == RoleEnum.ACCOUNTANT:
        return accountant_dashboard(request, current_user, db, unread_count)
    
    return templates.TemplateResponse(
        "dashboard/default.html",
        {
            "request": request,
            "title": "Личный кабинет",
            "user": current_user,
            "unread_notifications": unread_count
        }
    )


def student_dashboard(
    request: Request,
    current_user: User,
    db: Session,
    unread_count: int
):
    """Дашборд для ученика"""
    
    # Получаем последние оценки
    recent_grades_query = select(Grade).where(
        Grade.student_id == current_user.id
    ).order_by(Grade.created_at.desc()).limit(10)
    recent_grades_result = db.execute(recent_grades_query)
    recent_grades = recent_grades_result.scalars().all()
    
    # Получаем домашние задания для класса ученика
    homework_query = select(Homework).where(
        Homework.class_name == current_user.class_name
    ).order_by(Homework.created_at.desc()).limit(5)
    homework_result = db.execute(homework_query)
    homework_list = homework_result.scalars().all()
    
    # Получаем активные санкции
    sanctions_query = select(Sanction).where(
        and_(
            Sanction.student_id == current_user.id,
            Sanction.is_active == True
        )
    ).order_by(Sanction.created_at.desc())
    sanctions_result = db.execute(sanctions_query)
    active_sanctions = sanctions_result.scalars().all()
    
    # Вычисляем средний балл
    avg_grade_query = select(func.avg(Grade.grade)).where(
        Grade.student_id == current_user.id
    )
    avg_grade_result = db.execute(avg_grade_query)
    average_grade = avg_grade_result.scalar() or 0
    
    return templates.TemplateResponse(
        "dashboard/student.html",
        {
            "request": request,
            "title": "Личный кабинет ученика",
            "user": current_user,
            "recent_grades": recent_grades,
            "homework_list": homework_list,
            "active_sanctions": active_sanctions,
            "average_grade": round(average_grade, 2),
            "unread_notifications": unread_count
        }
    )


def teacher_dashboard(
    request: Request,
    current_user: User,
    db: Session,
    unread_count: int
):
    """Дашборд для учителя"""
    
    # Получаем предметы учителя
    subjects = current_user.subjects_teaching
    
    # Получаем последние выставленные оценки
    recent_grades_query = select(Grade).where(
        Grade.teacher_id == current_user.id
    ).order_by(Grade.created_at.desc()).limit(10)
    recent_grades_result = db.execute(recent_grades_query)
    recent_grades = recent_grades_result.scalars().all()
    
    # Получаем домашние задания учителя
    homework_query = select(Homework).where(
        Homework.teacher_id == current_user.id
    ).order_by(Homework.created_at.desc()).limit(5)
    homework_result = db.execute(homework_query)
    homework_list = homework_result.scalars().all()
    
    # Статистика
    total_grades_query = select(func.count(Grade.id)).where(
        Grade.teacher_id == current_user.id
    )
    total_grades_result = db.execute(total_grades_query)
    total_grades = total_grades_result.scalar() or 0
    
    return templates.TemplateResponse(
        "dashboard/teacher.html",
        {
            "request": request,
            "title": "Личный кабинет учителя",
            "user": current_user,
            "subjects": subjects,
            "recent_grades": recent_grades,
            "homework_list": homework_list,
            "total_grades": total_grades,
            "unread_notifications": unread_count
        }
    )


def admin_dashboard(
    request: Request,
    current_user: User,
    db: Session,
    unread_count: int
):
    """Дашборд для администрации"""
    
    # Статистика по пользователям
    total_students_query = select(func.count(User.id)).where(User.role == RoleEnum.STUDENT)
    total_students_result = db.execute(total_students_query)
    total_students = total_students_result.scalar() or 0
    
    total_teachers_query = select(func.count(User.id)).where(User.role == RoleEnum.TEACHER)
    total_teachers_result = db.execute(total_teachers_query)
    total_teachers = total_teachers_result.scalar() or 0
    
    # Статистика по оценкам за последний месяц
    last_month = datetime.utcnow() - timedelta(days=30)
    recent_grades_query = select(func.count(Grade.id)).where(
        Grade.created_at >= last_month
    )
    recent_grades_result = db.execute(recent_grades_query)
    recent_grades_count = recent_grades_result.scalar() or 0
    
    # Активные санкции
    active_sanctions_query = select(func.count(Sanction.id)).where(
        Sanction.is_active == True
    )
    active_sanctions_result = db.execute(active_sanctions_query)
    active_sanctions_count = active_sanctions_result.scalar() or 0
    
    # Последние санкции
    recent_sanctions_query = select(Sanction).where(
        Sanction.is_active == True
    ).order_by(Sanction.created_at.desc()).limit(5)
    recent_sanctions_result = db.execute(recent_sanctions_query)
    recent_sanctions = recent_sanctions_result.scalars().all()
    
    return templates.TemplateResponse(
        "dashboard/admin.html",
        {
            "request": request,
            "title": "Панель управления",
            "user": current_user,
            "total_students": total_students,
            "total_teachers": total_teachers,
            "recent_grades_count": recent_grades_count,
            "active_sanctions_count": active_sanctions_count,
            "recent_sanctions": recent_sanctions,
            "unread_notifications": unread_count
        }
    )


def accountant_dashboard(
    request: Request,
    current_user: User,
    db: Session,
    unread_count: int
):
    """Дашборд для бухгалтера"""
    
    # Статистика по пользователям
    total_users_query = select(func.count(User.id))
    total_users_result = db.execute(total_users_query)
    total_users = total_users_result.scalar() or 0
    
    return templates.TemplateResponse(
        "dashboard/accountant.html",
        {
            "request": request,
            "title": "Личный кабинет бухгалтера",
            "user": current_user,
            "total_users": total_users,
            "unread_notifications": unread_count
        }
    )


@router.get("/notifications", response_class=HTMLResponse)
def notifications_page(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Страница уведомлений"""
    
    # Получаем все уведомления пользователя
    notifications = NotificationService.get_user_notifications(
        db=db,
        user_id=current_user.id,
        limit=50
    )
    
    unread_count = NotificationService.get_unread_count(db, current_user.id)
    
    return templates.TemplateResponse(
        "dashboard/notifications.html",
        {
            "request": request,
            "title": "Уведомления",
            "user": current_user,
            "notifications": notifications,
            "unread_notifications": unread_count
        }
    )


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Отметить уведомление как прочитанное"""
    NotificationService.mark_as_read(db, notification_id, current_user.id)
    return {"status": "success"}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Отметить все уведомления как прочитанные"""
    count = NotificationService.mark_all_as_read(db, current_user.id)
    return {"status": "success", "count": count}
