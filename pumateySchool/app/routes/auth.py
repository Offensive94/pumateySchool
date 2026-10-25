from fastapi import APIRouter, Depends, HTTPException, status, Request, Response, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import timedelta, datetime
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models import User
from app.utils.auth import (
    authenticate_user,
    create_access_token,
    get_current_active_user,
    get_password_hash,
    get_user_by_username,
    get_user_by_email
)
from app.services.audit_service import AuditService
from app.config import settings

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Страница входа"""
    return templates.TemplateResponse(
        "auth/login.html",
        {"request": request, "title": "Вход в систему"}
    )


@router.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Аутентификация пользователя"""
    # Проверяем учетные данные
    user = authenticate_user(db, username, password)
    
    if not user:
        # Логируем неудачную попытку входа
        AuditService.log_action(
            db=db,
            user_id=None,
            action="login_failed",
            entity_type="auth",
            details={"username": username},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent", "")
        )
        
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Вход в систему",
                "error": "Неверное имя пользователя или пароль"
            },
            status_code=400
        )
    
    if not user.is_active:
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "title": "Вход в систему",
                "error": "Ваш аккаунт деактивирован"
            },
            status_code=403
        )
    
    # Создаем токен доступа
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )
    
    # Обновляем время последнего входа
    user.last_login = datetime.utcnow()
    db.commit()
    
    # Логируем успешный вход
    AuditService.log_login(
        db=db,
        user_id=user.id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent", "")
    )
    
    # Создаем ответ с редиректом
    response = RedirectResponse(url="/dashboard", status_code=status.HTTP_303_SEE_OTHER)
    
    # Устанавливаем токен в cookie
    response.set_cookie(
        key="access_token",
        value=f"Bearer {access_token}",
        httponly=True,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax",
        secure=not settings.DEBUG  # True в production
    )
    
    return response


@router.get("/logout")
def logout(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Выход из системы"""
    # Логируем выход
    AuditService.log_logout(
        db=db,
        user_id=current_user.id,
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent", "")
    )
    
    # Создаем ответ с редиректом
    response = RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    
    # Удаляем cookie с токеном
    response.delete_cookie(key="access_token")
    
    return response


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    """Страница регистрации (только для демонстрации, в реальности регистрацию делают админы)"""
    return templates.TemplateResponse(
        "auth/register.html",
        {"request": request, "title": "Регистрация"}
    )


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    current_user: User = Depends(get_current_active_user)
):
    """Страница профиля пользователя"""
    return templates.TemplateResponse(
        "auth/profile.html",
        {
            "request": request,
            "title": "Мой профиль",
            "user": current_user
        }
    )


@router.post("/profile/update")
def update_profile(
    request: Request,
    first_name: str = Form(...),
    last_name: str = Form(...),
    middle_name: str = Form(None),
    phone: str = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновление профиля пользователя"""
    # Сохраняем старые значения для аудита
    old_values = {
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "middle_name": current_user.middle_name,
        "phone": current_user.phone
    }
    
    # Обновляем данные
    current_user.first_name = first_name
    current_user.last_name = last_name
    current_user.middle_name = middle_name
    current_user.phone = phone
    
    db.commit()
    
    # Логируем изменение
    AuditService.log_user_updated(
        db=db,
        updater_id=current_user.id,
        updated_user_id=current_user.id,
        changes={
            "old": old_values,
            "new": {
                "first_name": first_name,
                "last_name": last_name,
                "middle_name": middle_name,
                "phone": phone
            }
        },
        ip_address=request.client.host
    )
    
    return RedirectResponse(url="/auth/profile?success=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/profile/change-password")
def change_password(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Смена пароля"""
    from app.utils.auth import verify_password
    
    # Проверяем текущий пароль
    if not verify_password(current_password, current_user.hashed_password):
        return templates.TemplateResponse(
            "auth/profile.html",
            {
                "request": request,
                "title": "Мой профиль",
                "user": current_user,
                "error": "Неверный текущий пароль"
            },
            status_code=400
        )
    
    # Проверяем совпадение новых паролей
    if new_password != confirm_password:
        return templates.TemplateResponse(
            "auth/profile.html",
            {
                "request": request,
                "title": "Мой профиль",
                "user": current_user,
                "error": "Новые пароли не совпадают"
            },
            status_code=400
        )
    
    # Проверяем длину пароля
    if len(new_password) < 8:
        return templates.TemplateResponse(
            "auth/profile.html",
            {
                "request": request,
                "title": "Мой профиль",
                "user": current_user,
                "error": "Пароль должен содержать минимум 8 символов"
            },
            status_code=400
        )
    
    # Обновляем пароль
    current_user.hashed_password = get_password_hash(new_password)
    db.commit()
    
    # Логируем смену пароля
    AuditService.log_action(
        db=db,
        user_id=current_user.id,
        action="change_password",
        entity_type="user",
        entity_id=current_user.id,
        ip_address=request.client.host
    )
    
    return RedirectResponse(
        url="/auth/profile?password_changed=1",
        status_code=status.HTTP_303_SEE_OTHER
    )
