# Pumatey School - Система управления школой

Современная веб-платформа для управления школой с полным функционалом электронного дневника, системой домашних заданий, расписанием и многоуровневой ролевой системой.

## 🎓 Возможности

### Для учеников
- 📚 Электронный дневник с оценками
- 📝 Просмотр и сдача домашних заданий
- 📅 Актуальное расписание уроков
- 🔔 Уведомления о новых оценках и заданиях
- 📊 Статистика успеваемости

### Для учителей
- ✏️ Выставление оценок по своим предметам
- 📋 Создание домашних заданий
- 👥 Просмотр списка учеников
- 📈 Статистика по предметам

### Для администрации
- 👤 Управление пользователями (создание, редактирование, удаление)
- 📚 Управление предметами и назначение учителей
- ⚠️ Система санкций с полной историей
- 📅 Управление расписанием (загрузка из Excel + ручное редактирование)
- 📊 Полный аудит всех действий в системе
- 🔍 Детальная статистика и отчеты

## 🛠 Технологии

- **Backend**: FastAPI (Python 3.10+)
- **Database**: PostgreSQL + SQLAlchemy (async)
- **Frontend**: Jinja2 Templates + HTMX + Alpine.js
- **Styling**: Custom CSS (премиальный дизайн)
- **Security**: JWT, bcrypt, rate limiting, CSRF protection

## 📋 Требования

- Python 3.10 или выше
- PostgreSQL 14 или выше
- Redis (опционально, для rate limiting)

## 🚀 Установка и запуск

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd pumateySchool
```

### 2. Создание виртуального окружения

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка базы данных

Создайте базу данных PostgreSQL:

```sql
CREATE DATABASE pumatey_school;
CREATE USER pumatey_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE pumatey_school TO pumatey_user;
```

### 5. Настройка переменных окружения

Скопируйте `.env.example` в `.env` и настройте параметры:

```bash
cp .env.example .env
```

Отредактируйте `.env`:

```env
DATABASE_URL=postgresql+asyncpg://pumatey_user:your_password@localhost:5432/pumatey_school
SECRET_KEY=your-super-secret-key-change-this-in-production
SESSION_SECRET_KEY=another-secret-key-for-sessions
DEBUG=True
```

### 6. Создание директории для загрузок

```bash
mkdir uploads
mkdir uploads/homework
```

### 7. Запуск приложения

```bash
python -m app.main
```

Или через uvicorn:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Приложение будет доступно по адресу: http://localhost:8000

## 👥 Создание первого пользователя

После запуска приложения базы данных будут созданы автоматически. Для создания первого администратора используйте Python shell:

```python
import asyncio
from app.database import AsyncSessionLocal
from app.models import User, RoleEnum
from app.utils.auth import get_password_hash

async def create_admin():
    async with AsyncSessionLocal() as db:
        admin = User(
            username="admin",
            email="admin@pumateyschool.com",
            hashed_password=get_password_hash("admin123"),
            first_name="Администратор",
            last_name="Системы",
            role=RoleEnum.DIRECTOR,
            is_active=True,
            is_verified=True
        )
        db.add(admin)
        await db.commit()
        print("Администратор создан!")
        print("Username: admin")
        print("Password: admin123")

asyncio.run(create_admin())
```

Или создайте скрипт `create_admin.py` в корне проекта:

```python
import asyncio
from app.database import AsyncSessionLocal
from app.models import User, RoleEnum
from app.utils.auth import get_password_hash

async def main():
    async with AsyncSessionLocal() as db:
        # Проверяем, есть ли уже администратор
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.role == RoleEnum.DIRECTOR))
        if result.scalar_one_or_none():
            print("Администратор уже существует!")
            return
        
        admin = User(
            username="admin",
            email="admin@pumateyschool.com",
            hashed_password=get_password_hash("admin123"),
            first_name="Администратор",
            last_name="Системы",
            role=RoleEnum.DIRECTOR,
            is_active=True,
            is_verified=True
        )
        db.add(admin)
        await db.commit()
        print("✅ Администратор успешно создан!")
        print("📧 Email: admin@pumateyschool.com")
        print("👤 Username: admin")
        print("🔑 Password: admin123")
        print("\n⚠️  Не забудьте изменить пароль после первого входа!")

if __name__ == "__main__":
    asyncio.run(main())
```

Запустите:

```bash
python create_admin.py
```

## 🔐 Роли и права доступа

### Иерархия ролей

1. **Директор** (`director`) - полный доступ ко всем функциям
2. **Заместитель директора** (`deputy_director`) - почти полный доступ
3. **Завуч** (`head_teacher`) - управление учебным процессом
4. **Бухгалтер** (`accountant`) - доступ к финансовой информации
5. **Учитель** (`teacher`) - управление своими предметами
6. **Ученик** (`student`) - просмотр своих данных

### Права доступа

| Функция | Директор | Зам. директора | Завуч | Учитель | Ученик |
|---------|----------|----------------|-------|---------|--------|
| Создание пользователей | ✅ | ✅ | ✅ | ❌ | ❌ |
| Управление предметами | ✅ | ✅ | ✅ | ❌ | ❌ |
| Выставление оценок | ✅ | ✅ | ✅ | ✅* | ❌ |
| Создание ДЗ | ✅ | ✅ | ✅ | ✅* | ❌ |
| Управление расписанием | ✅ | ✅ | ✅ | ❌ | ❌ |
| Выдача санкций | ✅ | ✅ | ✅ | ✅ | ❌ |
| Просмотр аудита | ✅ | ✅ | ✅ | ❌ | ❌ |

*Только по своим предметам

## 📁 Структура проекта

```
pumateySchool/
├── app/
│   ├── models/           # Модели базы данных
│   │   └── __init__.py
│   ├── routes/           # Маршруты (endpoints)
│   │   ├── auth.py
│   │   ├── dashboard.py
│   │   ├── grades.py
│   │   ├── homework.py
│   │   ├── schedule.py
│   │   ├── subjects.py
│   │   ├── sanctions.py
│   │   └── users.py
│   ├── services/         # Бизнес-логика
│   │   ├── notification_service.py
│   │   └── audit_service.py
│   ├── middleware/       # Middleware
│   │   ├── security.py
│   │   └── audit.py
│   ├── utils/           # Утилиты
│   │   └── auth.py
│   ├── templates/       # HTML шаблоны
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── auth/
│   │   ├── dashboard/
│   │   └── ...
│   ├── static/          # Статические файлы
│   │   ├── css/
│   │   ├── js/
│   │   └── images/
│   ├── config.py        # Конфигурация
│   ├── database.py      # Настройка БД
│   └── main.py          # Точка входа
├── uploads/             # Загруженные файлы
├── requirements.txt     # Зависимости
├── .env.example        # Пример конфигурации
├── .gitignore
└── README.md
```

## 🔒 Безопасность

Система включает следующие меры безопасности:

- ✅ JWT токены для аутентификации
- ✅ Bcrypt для хеширования паролей
- ✅ CSRF защита
- ✅ XSS защита через Content Security Policy
- ✅ Rate limiting (60 запросов/минуту, 1000/час)
- ✅ Базовая защита от DDoS
- ✅ Защита от SQL-инъекций (ORM)
- ✅ Полный аудит всех действий
- ✅ Безопасные HTTP заголовки

## 📊 Загрузка расписания из Excel

Формат файла Excel для загрузки расписания:

| Класс | День | Урок | Предмет | Кабинет | Время |
|-------|------|------|---------|---------|-------|
| 10А | Понедельник | 1 | Математика | 201 | 08:00-08:45 |
| 10А | Понедельник | 2 | Русский язык | 105 | 09:00-09:45 |

## 🐛 Отладка

Для включения режима отладки установите в `.env`:

```env
DEBUG=True
```

В режиме отладки доступна документация API:
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

## 📝 Логирование

Все действия пользователей логируются в таблицу `audit_logs`:
- Вход/выход из системы
- Создание/изменение/удаление пользователей
- Выставление/изменение/удаление оценок
- Выдача санкций
- Изменение расписания

## 🚀 Production deployment

### Рекомендации для production:

1. **Измените секретные ключи** в `.env`
2. **Отключите DEBUG**: `DEBUG=False`
3. **Используйте HTTPS**
4. **Настройте PostgreSQL** для production
5. **Настройте Redis** для кеширования
6. **Используйте Gunicorn** или **Uvicorn** с несколькими workers:

```bash
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

7. **Настройте Nginx** как reverse proxy
8. **Настройте регулярные бэкапы** базы данных
9. **Мониторинг** и логирование

## 📞 Поддержка

При возникновении проблем:
1. Проверьте логи приложения
2. Убедитесь, что все зависимости установлены
3. Проверьте подключение к базе данных
4. Проверьте настройки в `.env`

## 📄 Лицензия

© 2026 Pumatey School. Все права защищены.

---

**Разработано с ❤️ для современного образования**
