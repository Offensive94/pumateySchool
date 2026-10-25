from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from app.config import settings
from urllib.parse import quote_plus

# Изменяем URL для синхронного драйвера с psycopg2
database_url = settings.DATABASE_URL
if "postgresql+asyncpg://" in database_url:
    database_url = database_url.replace("postgresql+asyncpg://", "postgresql://")
elif not database_url.startswith("postgresql://"):
    database_url = "postgresql://" + database_url

# Добавляем параметр client_encoding в URL если его нет
if "?" not in database_url:
    database_url += "?client_encoding=utf8"
elif "client_encoding" not in database_url:
    database_url += "&client_encoding=utf8"

# Создаем синхронный движок базы данных
engine = create_engine(
    database_url,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# Создаем фабрику сессий
SessionLocal = sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Для совместимости со старым кодом
AsyncSessionLocal = SessionLocal

# Базовый класс для моделей
Base = declarative_base()


# Dependency для получения сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
