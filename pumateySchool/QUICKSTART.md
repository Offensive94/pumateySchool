# 🚀 Быстрый старт Pumatey School

## Шаг 1: Установка зависимостей

```bash
pip install -r requirements.txt
```

## Шаг 2: Настройка базы данных

Создайте PostgreSQL базу данных:

```sql
CREATE DATABASE pumatey_school;
```

## Шаг 3: Настройка .env

Скопируйте `.env.example` в `.env` и измените параметры:

```bash
cp .env.example .env
```

Минимальная конфигурация в `.env`:

```env
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/pumatey_school
SECRET_KEY=your-secret-key-change-this
SESSION_SECRET_KEY=another-secret-key
DEBUG=True
```

## Шаг 4: Создание директорий

```bash
mkdir uploads
mkdir uploads\homework
```

## Шаг 5: Создание администратора

```bash
python create_admin.py
```

Будет создан администратор:
- **Username**: admin
- **Password**: admin123

## Шаг 6: Запуск приложения

```bash
python -m app.main
```

Или:

```bash
uvicorn app.main:app --reload
```

## Шаг 7: Открыть в браузере

Перейдите по адресу: **http://localhost:8000**

---

## 📝 Тестовые аккаунты

После запуска `create_admin.py` с созданием демо-данных:

### Администратор
- Username: `admin`
- Password: `admin123`

### Учитель
- Username: `teacher1`
- Password: `teacher123`

### Ученик
- Username: `student1`
- Password: `student123`

---

## ⚡ Основные функции

### Для администрации:
- `/users` - Управление пользователями
- `/subjects` - Управление предметами
- `/schedule` - Управление расписанием
- `/sanctions` - Управление санкциями

### Для учителей:
- `/grades` - Оценки
- `/homework` - Домашние задания
- `/subjects` - Мои предметы

### Для учеников:
- `/grades/diary` - Электронный дневник
- `/homework` - Домашние задания
- `/schedule/view` - Расписание

---

## 🔧 Устранение проблем

### Ошибка подключения к БД
Проверьте:
1. PostgreSQL запущен
2. Правильные учетные данные в `.env`
3. База данных создана

### Ошибка импорта модулей
```bash
pip install -r requirements.txt --upgrade
```

### Порт 8000 занят
Измените порт:
```bash
uvicorn app.main:app --reload --port 8001
```

---

## 📚 Документация API

В режиме DEBUG доступна по адресу:
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

---

## 🎓 Структура ролей

1. **Директор** - полный доступ
2. **Заместитель директора** - почти полный доступ
3. **Завуч** - управление учебным процессом
4. **Бухгалтер** - просмотр информации
5. **Учитель** - управление своими предметами
6. **Ученик** - просмотр своих данных

---

## 🔒 Безопасность

Система включает:
- ✅ JWT аутентификацию
- ✅ Bcrypt хеширование паролей
- ✅ CSRF защиту
- ✅ XSS защиту
- ✅ Rate limiting (60 req/min)
- ✅ Полный аудит действий

---

## 📞 Поддержка

При возникновении проблем проверьте:
1. Логи приложения в консоли
2. Подключение к базе данных
3. Правильность настроек в `.env`

---

**Разработано с ❤️ для Pumatey School**
