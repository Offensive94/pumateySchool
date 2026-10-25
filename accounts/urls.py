from django.urls import path
from . import views, admin_views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_edit_view, name='profile_edit'),
    path('change-password/', views.change_password_view, name='change_password'),
    
    # Admin panel
    path('admin/', admin_views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/users/', admin_views.users_list_view, name='users_list'),
    path('admin/user/create/', admin_views.create_user_view, name='create_user'),
    path('admin/user/<uuid:user_id>/edit/', admin_views.edit_user_view, name='edit_user'),
    path('admin/create-teacher/', admin_views.create_teacher_view, name='create_teacher'),
    path('admin/create-student/', admin_views.create_student_view, name='create_student'),
    path('admin/teacher/<uuid:teacher_id>/subjects/', admin_views.manage_teacher_subjects_view, name='manage_teacher_subjects'),
    path('admin/teacher-subject/<uuid:teacher_subject_id>/remove/', admin_views.remove_teacher_subject_view, name='remove_teacher_subject'),
    path('admin/class/<uuid:class_id>/', admin_views.class_detail_view, name='class_detail'),
    path('admin/class/<uuid:class_id>/add-student/', admin_views.add_student_to_class_view, name='add_student_to_class'),
    path('admin/class/<uuid:class_id>/remove-student/<uuid:student_id>/', admin_views.remove_student_from_class_view, name='remove_student_from_class'),
    path('admin/class/create/', admin_views.create_class_view, name='create_class'),
    path('admin/class/<uuid:class_id>/edit/', admin_views.edit_class_view, name='edit_class'),
    path('admin/class/<uuid:class_id>/delete/', admin_views.delete_class_view, name='delete_class'),
    path('admin/subject/create/', admin_views.create_subject_view, name='create_subject'),
    path('admin/subjects/', admin_views.subjects_list_view, name='subjects_list'),
    path('admin/student/<uuid:student_id>/', admin_views.student_detail_view, name='student_detail'),
    path('admin/announcement/create/', admin_views.create_announcement_view, name='create_announcement'),
]
