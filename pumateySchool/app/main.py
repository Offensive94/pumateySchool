from fastapi import FastAPI, Request, status
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from app.config import settings
from app.database import engine, Base
from app.middleware.security import SecurityHeadersMiddleware, RateLimitMiddleware
from app.middleware.audit import AuditMiddleware

# Настройка логирования
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events для приложения"""
    # Startup
    logger.info("Starting Pumatey School application...")
    
    # Создаем таблицы в БД (в production используйте Alembic)
    Base.metadata.create_all(bind=engine)
    
    logger.info("Database tables created successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Pumatey School application...")
    engine.dispose()


# Создаем FastAPI приложение
app = FastAPI(
    title="Pumatey School",
    description="Современная система управления школой",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
)

# Подключаем статические файлы
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Настраиваем Jinja2 шаблоны
templates = Jinja2Templates(directory="app/templates")

# Добавляем middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS.split(",")
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(AuditMiddleware)


# Главная страница
@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница сайта"""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "title": "Pumatey School - Главная"}
    )


# Обработчик ошибок 404
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return templates.TemplateResponse(
        "errors/404.html",
        {"request": request, "title": "Страница не найдена"},
        status_code=404
    )


# Обработчик ошибок 500
@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    logger.error(f"Internal server error: {exc}")
    return templates.TemplateResponse(
        "errors/500.html",
        {"request": request, "title": "Ошибка сервера"},
        status_code=500
    )


# Импортируем и подключаем роуты
from app.routes import auth, dashboard, grades, homework, schedule, users, subjects, sanctions

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
app.include_router(grades.router, prefix="/grades", tags=["grades"])
app.include_router(homework.router, prefix="/homework", tags=["homework"])
app.include_router(schedule.router, prefix="/schedule", tags=["schedule"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(subjects.router, prefix="/subjects", tags=["subjects"])
app.include_router(sanctions.router, prefix="/sanctions", tags=["sanctions"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
