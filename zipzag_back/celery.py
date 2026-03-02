from celery import Celery
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zipzag_back.settings')

app = Celery('zipzag_back')

app.config_from_object('django.conf:settings', namespace='CELERY')

app.autodiscover_tasks()

# для beat
from celery.schedules import crontab

app.conf.beat_schedule = {
    'sync-gift-conditions-daily': {
        'task': 'product.tasks.sync_gift_conditions_task',
        'schedule': crontab(hour=0, minute=0),
    },
    'generate-vendor-invoices-monthly': {
        'task': 'sell.tasks.generate_monthly_invoices',
        'schedule': crontab(hour=1, minute=0, day_of_month='25'),
    },
}

app.conf.timezone = 'Asia/Almaty'