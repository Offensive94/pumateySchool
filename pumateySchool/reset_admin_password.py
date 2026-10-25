"""
Скрипт для сброса пароля администратора
"""
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app.models import User
from app.utils.auth import get_password_hash
from app.config import settings

# Создаем подключение к БД
database_url = settings.DATABASE_URL
if "postgresql+asyncpg://" in database_url:
    database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")

engine = create_engine(database_url)
SessionLocal = sessionmaker(bind=engine)

def reset_admin_password():
    """Сброс пароля администратора на 'admin123'"""
    db = SessionLocal()
    try:
        # Находим пользователя admin
        result = db.execute(select(User).where(User.username == "admin"))
        user = result.scalar_one_or_none()
        
        if not user:
            print("Пользователь 'admin' не найден!")
            return
        
        # Устанавливаем новый пароль
        new_password = "admin123"
        user.hashed_password = get_password_hash(new_password)
        db.commit()
        
        print("Пароль успешно сброшен!")
        print(f"   Логин: admin")
        print(f"   Пароль: {new_password}")
        print(f"   Роль: {user.role}")
        
    except Exception as e:
        print(f"Ошибка: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    reset_admin_password()
