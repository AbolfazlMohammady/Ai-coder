"""Prometheus metrics with bounded labels only."""
from prometheus_client import Counter, Gauge, Histogram
HTTP_REQUESTS = Counter("ai_coder_http_requests_total", "HTTP requests served.", ("method", "route", "status_class"))
HTTP_DURATION = Histogram("ai_coder_http_request_duration_seconds", "HTTP request duration.", ("method", "route"),
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30))
BACKGROUND_JOB_OUTCOMES = Counter("ai_coder_background_job_outcomes_total", "Background job terminal outcomes.",
    ("task_name", "outcome", "error_code"))
BACKGROUND_JOB_DURATION = Histogram("ai_coder_background_job_duration_seconds", "Background job execution duration.",
    ("task_name",), buckets=(0.1, 0.5, 1, 2, 5, 10, 30, 60, 120, 240))
OUTBOX_PENDING = Gauge("ai_coder_outbox_pending", "Unpublished outbox messages.")
