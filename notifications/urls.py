from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    # Уведомления
    path('', views.notifications_view, name='notifications'),
    path('notification/<uuid:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('mark-all-read/', views.mark_all_read, name='mark_all_read'),
    
    # Объявления
    path('announcements/', views.announcements_view, name='announcements'),
    path('announcement/<uuid:announcement_id>/', views.announcement_detail_view, name='announcement_detail'),
    path('announcement/create/', views.create_announcement_view, name='create_announcement'),
    path('announcement/<uuid:announcement_id>/edit/', views.edit_announcement_view, name='edit_announcement'),
    path('announcement/<uuid:announcement_id>/delete/', views.delete_announcement_view, name='delete_announcement'),
    
    # Сообщения
    path('messages/', views.messages_view, name='messages'),
    path('message/<uuid:message_id>/', views.message_detail_view, name='message_detail'),
    path('message/send/', views.send_message_view, name='send_message'),
    
    # Настройки
    path('settings/', views.notification_settings_view, name='notification_settings'),
]
