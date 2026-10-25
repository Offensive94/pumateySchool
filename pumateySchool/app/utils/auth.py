from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.config import settings
from app.database import get_db
from app.models import User, RoleEnum

# Настройка хеширования паролей
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 схема
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_token_from_cookie(request: Request) -> Optional[str]:
    """Извлечение токена из cookie"""
    token = request.cookies.get("access_token")
    if token and token.startswith("Bearer "):
        return token.replace("Bearer ", "")
    return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверка пароля"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Хеширование пароля"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Создание JWT токена"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Получение пользователя по username"""
    result = db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Получение пользователя по email"""
    result = db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Аутентификация пользователя"""
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:
    """Получение текущего пользователя из токена"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось проверить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Пытаемся получить токен из cookie
    token = get_token_from_cookie(request)
    
    if not token:
        raise credentials_exception
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = get_user_by_username(db, username)
    if user is None:
        raise credentials_exception
    
    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Проверка, что пользователь активен"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь неактивен"
        )
    return current_user


# Проверка ролей
class RoleChecker:
    """Класс для проверки ролей пользователя"""
    
    def __init__(self, allowed_roles: list[RoleEnum]):
        self.allowed_roles = allowed_roles
    
    def __call__(self, user: User = Depends(get_current_active_user)) -> User:
        if user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для выполнения этого действия"
            )
        return user


# Предопределенные проверки ролей
require_director = RoleChecker([RoleEnum.DIRECTOR])
require_deputy_director = RoleChecker([RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR])
require_head_teacher = RoleChecker([
    RoleEnum.DIRECTOR,
    RoleEnum.DEPUTY_DIRECTOR,
    RoleEnum.HEAD_TEACHER
])
require_teacher = RoleChecker([
    RoleEnum.DIRECTOR,
    RoleEnum.DEPUTY_DIRECTOR,
    RoleEnum.HEAD_TEACHER,
    RoleEnum.TEACHER
])
require_admin = RoleChecker([
    RoleEnum.DIRECTOR,
    RoleEnum.DEPUTY_DIRECTOR,
    RoleEnum.HEAD_TEACHER,
    RoleEnum.ACCOUNTANT
])


def has_permission(user: User, required_roles: list[RoleEnum]) -> bool:
    """Проверка наличия прав у пользователя"""
    return user.role in required_roles


def can_manage_users(user: User) -> bool:
    """Может ли пользователь управлять другими пользователями"""
    return user.role in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]


def can_manage_grades(user: User, subject_id: int = None) -> bool:
    """Может ли пользователь управлять оценками"""
    if user.role in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
        return True
    
    # Учитель может управлять оценками только по своим предметам
    if user.role == RoleEnum.TEACHER and subject_id:
        return any(subject.id == subject_id for subject in user.subjects_teaching)
    
    return False


def can_create_students(user: User) -> bool:
    """Может ли пользователь создавать учеников"""
    return user.role in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]


def can_manage_subjects(user: User) -> bool:
    """Может ли пользователь управлять предметами"""
    return user.role in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]


def can_manage_schedule(user: User) -> bool:
    """Может ли пользователь управлять расписанием"""
    return user.role in [RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]


def can_issue_sanctions(user: User) -> bool:
    """Может ли пользователь выдавать санкции"""
    return user.role in [
        RoleEnum.DIRECTOR,
        RoleEnum.DEPUTY_DIRECTOR,
        RoleEnum.HEAD_TEACHER,
        RoleEnum.TEACHER
    ]
