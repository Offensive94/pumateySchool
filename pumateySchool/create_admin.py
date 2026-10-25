import sys
import os

# Устанавливаем UTF-8 для Windows консоли
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from app.database import SessionLocal, engine, Base
from app.models import User, RoleEnum
from app.utils.auth import get_password_hash
from sqlalchemy import select


def create_admin():
    """Создание первого администратора системы"""
    # Создаем все таблицы
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Проверяем, есть ли уже администратор
        result = db.execute(
            select(User).where(User.role == RoleEnum.DIRECTOR)
        )
        existing_admin = result.scalar_one_or_none()
        
        if existing_admin:
            print("❌ Администратор уже существует!")
            print(f"   Username: {existing_admin.username}")
            print(f"   Email: {existing_admin.email}")
            return
        
        # Создаем администратора
        admin = User(
            username="admin",
            email="admin@pumateyschool.com",
            hashed_password=get_password_hash("admin123"),
            first_name="Администратор",
            last_name="Системы",
            middle_name="",
            role=RoleEnum.DIRECTOR,
            is_active=True,
            is_verified=True
        )
        
        db.add(admin)
        db.commit()
        db.refresh(admin)
        
        print("✅ Администратор успешно создан!")
        print("=" * 50)
        print(f"📧 Email: {admin.email}")
        print(f"👤 Username: {admin.username}")
        print(f"🔑 Password: admin123")
        print(f"👑 Роль: Директор")
        print("=" * 50)
        print("\n⚠️  ВАЖНО: Не забудьте изменить пароль после первого входа!")
        print(f"\n🌐 Войдите в систему: http://localhost:8000/auth/login")
    finally:
        db.close()


def create_demo_data():
    """Создание демонстрационных данных для тестирования"""
    from app.models import Subject
    
    db = SessionLocal()
    try:
        print("\n📚 Создание демонстрационных данных...")
        
        # Создаем учителя
        teacher = User(
            username="teacher1",
            email="teacher@pumateyschool.com",
            hashed_password=get_password_hash("teacher123"),
            first_name="Иван",
            last_name="Петров",
            middle_name="Сергеевич",
            role=RoleEnum.TEACHER,
            is_active=True,
            is_verified=True
        )
        db.add(teacher)
        db.flush()
        
        # Создаем ученика
        student = User(
            username="student1",
            email="student@pumateyschool.com",
            hashed_password=get_password_hash("student123"),
            first_name="Мария",
            last_name="Иванова",
            middle_name="Александровна",
            role=RoleEnum.STUDENT,
            class_name="10А",
            student_id="2024001",
            is_active=True,
            is_verified=True
        )
        db.add(student)
        db.flush()
        
        # Создаем предметы
        subjects_data = [
            {"name": "Математика", "description": "Алгебра и геометрия"},
            {"name": "Русский язык", "description": "Грамматика и литература"},
            {"name": "Физика", "description": "Механика и электродинамика"},
            {"name": "Химия", "description": "Органическая и неорганическая химия"},
            {"name": "История", "description": "История России и мира"},
            {"name": "Английский язык", "description": "Грамматика и разговорная практика"},
        ]
        
        for subject_data in subjects_data:
            subject = Subject(
                name=subject_data["name"],
                description=subject_data["description"],
                teacher_id=teacher.id
            )
            db.add(subject)
        
        db.commit()
        
        print("✅ Демонстрационные данные созданы!")
        print("\n👨‍🏫 Учитель:")
        print(f"   Username: teacher1")
        print(f"   Password: teacher123")
        print("\n👨‍🎓 Ученик:")
        print(f"   Username: student1")
        print(f"   Password: student123")
        print(f"   Класс: 10А")
        print("\n📚 Создано 6 предметов")
    finally:
        db.close()


def main():
    """Главная функция"""
    print("=" * 50)
    print("🎓 Pumatey School - Инициализация системы")
    print("=" * 50)
    
    try:
        # Создаем администратора
        create_admin()
        
        # Спрашиваем, нужно ли создать демо-данные
        print("\n" + "=" * 50)
        try:
            response = input("\n❓ Создать демонстрационные данные? (y/n): ").lower()
            
            if response == 'y':
                create_demo_data()
        except EOFError:
            print("\nПропуск создания демонстрационных данных (неинтерактивный режим)")
        
        print("\n" + "=" * 50)
        print("✅ Инициализация завершена!")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
