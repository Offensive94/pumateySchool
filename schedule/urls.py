from django.urls import path
from . import views

app_name = 'schedule'

urlpatterns = [
    path('', views.schedule_view, name='schedule'),
    path('manage/', views.manage_schedule_view, name='manage_schedule'),
    path('upload/', views.upload_schedule_view, name='upload_schedule'),
    path('bells/', views.bells_view, name='bells'),
    path('add/', views.add_schedule_view, name='add_schedule'),
    path('delete/<uuid:schedule_id>/', views.delete_schedule_view, name='delete_schedule'),
]
