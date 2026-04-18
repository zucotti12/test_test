from celery import Celery

from app.core.config import get_settings

_s = get_settings()

celery_app = Celery(
    "autoflow",
    broker=_s.celery_broker_url,
    backend=_s.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    task_time_limit=60 * 30,
    task_soft_time_limit=60 * 25,
    timezone="UTC",
)
