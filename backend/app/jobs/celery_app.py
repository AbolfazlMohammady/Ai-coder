"""Optional Celery app; import does not connect to Redis."""
from celery import Celery
from app.config import settings

celery_app = Celery("ai_coder", broker=settings.celery_broker_url, backend=None,
    include=["app.jobs.tasks"])
celery_app.conf.update(
    task_serializer="json", result_serializer="json", accept_content=["json"],
    task_ignore_result=True, task_track_started=True, task_acks_late=True,
    task_reject_on_worker_lost=True, task_acks_on_failure_or_timeout=False,
    worker_prefetch_multiplier=1, task_default_delivery_mode="persistent",
    broker_connection_retry_on_startup=True, broker_transport_options={"visibility_timeout": 360},
    task_soft_time_limit=240, task_time_limit=300,
    task_routes={"app.jobs.tasks.execute_job": {"queue": "knowledge"}},
)
