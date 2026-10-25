from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import User, TeacherProfile, StudentProfile
from academic.models import SchoolClass, Subject, TeacherSubject, StudentClass, Grade
from datetime import date


class Command(BaseCommand):
    help = 'Создает тестовые данные для школы'

    def handle(self, *args, **kwargs):
        self.stdout.write('Создание тестовых данных...')
        
        # 1. Создаем предметы
        subjects_data = [
            ('Математика', 'MATH'),
            ('Русский язык', 'RUSS'),
            ('Литература', 'LIT'),
            ('Английский язык', 'ENG'),
            ('История', 'HIST'),
            ('Физика', 'PHYS'),
            ('Химия', 'CHEM'),
            ('Биология', 'BIO'),
            ('География', 'GEO'),
            ('Физкультура', 'PE'),
        ]
        
        subjects = []
        for name, code in subjects_data:
            subject, created = Subject.objects.get_or_create(
                code=code,
                defaults={'name': name, 'hours_per_week': 2}
            )
            subjects.append(subject)
            if created:
                self.stdout.write(f'✓ Создан предмет: {name}')
        
        # 2. Создаем классы
        classes = []
        for grade in range(1, 12):
            for letter in ['А', 'Б']:
                school_class, created = SchoolClass.objects.get_or_create(
                    grade_number=grade,
                    letter=letter,
                    academic_year='2025-2026',
                    defaults={'max_students': 30}
                )
                classes.append(school_class)
                if created:
                    self.stdout.write(f'✓ Создан класс: {grade}{letter}')
        
        # 3. Создаем учителей
        teachers_data = [
            ('Иванова', 'Мария', 'Петровна', 'math.teacher@pumateyschool.com', 'MATH'),
            ('Петров', 'Алексей', 'Иванович', 'russian.teacher@pumateyschool.com', 'RUSS'),
            ('Сидорова', 'Елена', 'Александровна', 'english.teacher@pumateyschool.com', 'ENG'),
            ('Козлов', 'Дмитрий', 'Сергеевич', 'physics.teacher@pumateyschool.com', 'PHYS'),
            ('Новикова', 'Ольга', 'Викторовна', 'chemistry.teacher@pumateyschool.com', 'CHEM'),
        ]
        
        teachers = []
        for last_name, first_name, middle_name, email, subject_code in teachers_data:
            teacher, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'middle_name': middle_name,
                    'role': 'teacher',
                    'is_active': True,
                }
            )
            if created:
                teacher.set_password('teacher123')
                teacher.save()
                
                # Создаем профиль учителя
                TeacherProfile.objects.create(
                    user=teacher,
                    employee_id=f'T{len(teachers)+1:04d}',
                    hire_date=date(2020, 9, 1),
                    specialization=subject_code,
                    experience_years=5
                )
                
                # Назначаем предмет
                subject = Subject.objects.get(code=subject_code)
                ts = TeacherSubject.objects.create(
                    teacher=teacher,
                    subject=subject
                )
                # Назначаем на несколько классов
                ts.classes.set(classes[:5])
                
                teachers.append(teacher)
                self.stdout.write(f'✓ Создан учитель: {teacher.get_full_name()}')
        
        # 4. Создаем учеников
        students_names = [
            ('Смирнов', 'Иван', 'Александрович'),
            ('Кузнецова', 'Анна', 'Дмитриевна'),
            ('Попов', 'Михаил', 'Сергеевич'),
            ('Васильева', 'Екатерина', 'Игоревна'),
            ('Соколов', 'Артем', 'Владимирович'),
            ('Морозова', 'Дарья', 'Андреевна'),
            ('Волков', 'Максим', 'Петрович'),
            ('Лебедева', 'София', 'Алексеевна'),
            ('Козлов', 'Даниил', 'Николаевич'),
            ('Новикова', 'Полина', 'Викторовна'),
        ]
        
        students = []
        for idx, (last_name, first_name, middle_name) in enumerate(students_names):
            email = f'student{idx+1}@pumateyschool.com'
            student, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'middle_name': middle_name,
                    'role': 'student',
                    'is_active': True,
                    'date_of_birth': date(2010, 1, 1),
                }
            )
            if created:
                student.set_password('student123')
                student.save()
                
                # Создаем профиль ученика
                StudentProfile.objects.create(
                    user=student,
                    student_id=f'S{idx+1:04d}',
                    enrollment_date=date(2020, 9, 1)
                )
                
                # Прикрепляем к классу (5А)
                school_class = SchoolClass.objects.get(grade_number=5, letter='А', academic_year='2025-2026')
                StudentClass.objects.create(
                    student=student,
                    school_class=school_class
                )
                
                students.append(student)
                self.stdout.write(f'✓ Создан ученик: {student.get_full_name()}')
        
        # 5. Создаем несколько оценок
        if students and teachers:
            math_subject = Subject.objects.get(code='MATH')
            math_teacher = teachers[0]
            
            for student in students[:5]:
                for i in range(5):
                    Grade.objects.create(
                        student=student,
                        subject=math_subject,
                        teacher=math_teacher,
                        grade_value=[3, 4, 4, 5, 5][i],
                        grade_type='classwork',
                        topic='Тестовая тема',
                        date=timezone.now().date()
                    )
            
            self.stdout.write('✓ Созданы тестовые оценки')
        
        self.stdout.write(self.style.SUCCESS('\n✅ Тестовые данные успешно созданы!'))
        self.stdout.write('\nДанные для входа:')
        self.stdout.write('Учитель: math.teacher@pumateyschool.com / teacher123')
        self.stdout.write('Ученик: student1@pumateyschool.com / student123')
