from django.urls import path
from . import views

app_name = 'academic'

urlpatterns = [
    # Управление классами и предметами
    path('classes/', views.manage_classes_view, name='manage_classes'),
    path('subjects/', views.manage_subjects_view, name='manage_subjects'),
    
    # Предметы учителя
    path('my-subjects/', views.my_subjects_view, name='my_subjects'),
    path('subject/<uuid:subject_id>/grades/', views.subject_grades_view, name='subject_grades'),
    
    # Оценки
    path('grade/add/<uuid:student_id>/<uuid:subject_id>/', views.add_grade_view, name='add_grade'),
    path('grade/<uuid:grade_id>/edit/', views.edit_grade_view, name='edit_grade'),
    path('grade/<uuid:grade_id>/delete/', views.delete_grade_view, name='delete_grade'),
    
    # Зачётная система - разделы и темы
    path('subject/<uuid:subject_id>/class/<uuid:class_id>/sections/', views.manage_sections_view, name='manage_sections'),
    path('section/create/', views.create_section_view, name='create_section'),
    path('section/<uuid:section_id>/edit/', views.edit_section_view, name='edit_section'),
    path('section/<uuid:section_id>/delete/', views.delete_section_view, name='delete_section'),
    path('section/<uuid:section_id>/topics/', views.manage_topics_view, name='manage_topics'),
    path('topic/create/', views.create_topic_view, name='create_topic'),
    path('topic/<uuid:topic_id>/edit/', views.edit_topic_view, name='edit_topic'),
    path('topic/<uuid:topic_id>/delete/', views.delete_topic_view, name='delete_topic'),
    
    # Зачётная ведомость
    path('gradebook/<uuid:subject_id>/class/<uuid:class_id>/', views.gradebook_view, name='gradebook'),
    path('my-gradebook/', views.student_gradebook_view, name='student_gradebook'),
    
    # Электронный дневник
    path('diary/', views.diary_view, name='diary'),
    
    # Домашние задания
    path('homeworks/', views.my_homeworks_view, name='my_homeworks'),
    path('homework/create/', views.create_homework_view, name='create_homework'),
    path('homework/<uuid:homework_id>/', views.homework_detail_view, name='homework_detail'),
    
    #тест бля
    path('subject/grades/', views.subject_grades_select_view, name='subject_grades_select'),
]
