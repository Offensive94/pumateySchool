"""
Celery configuration for background tasks.
"""

from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "pumatey_school",
    broker=settings.CELERY_BROKER_URL or settings.REDIS_URL,
    backend=settings.CELERY_RESULT_BACKEND or settings.REDIS_URL,
    include=[
        "app.tasks.email_tasks",
        "app.tasks.notification_tasks",
        "app.tasks.schedule_tasks",
    ],
)

# Configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Europe/Moscow",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    beat_schedule={
        "send-daily-digest": {
            "task": "app.tasks.notification_tasks.send_daily_digest",
            "schedule": 86400.0,  # 24 hours
        },
        "send-homework-reminders": {
            "task": "app.tasks.notification_tasks.send_homework_reminders",
            "schedule": 3600.0,  # 1 hour
        },
        "cleanup-old-notifications": {
            "task": "app.tasks.notification_tasks.cleanup_old_notifications",
            "schedule": 604800.0,  # 7 days
        },
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks()


@celery_app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")