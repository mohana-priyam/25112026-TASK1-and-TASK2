from pathlib import Path
from celery import Celery
import os

BASE_DIR = Path(__file__).resolve().parent

QUEUE_DIR = BASE_DIR / "broker" / "queue"
WORKER_DIR = BASE_DIR / "broker" / "worker"
CONTROL_DIR = BASE_DIR / "broker" / "control"
PROCESSED_DIR = BASE_DIR / "broker" / "processed"

for folder in [QUEUE_DIR, WORKER_DIR, CONTROL_DIR, PROCESSED_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# API publishes messages; worker consumes them.
ROLE = os.getenv("CELERY_ROLE", "api").lower()

if ROLE == "worker":
    transport_options = {
        "data_folder_in": str(WORKER_DIR),
        "data_folder_out": str(QUEUE_DIR),
        "control_folder": str(CONTROL_DIR),
        "store_processed": True,
        "processed_folder": str(PROCESSED_DIR)
    }
else:
    transport_options = {
        "data_folder_in": str(QUEUE_DIR),
        "data_folder_out": str(WORKER_DIR),
        "control_folder": str(CONTROL_DIR),
        "store_processed": True,
        "processed_folder": str(PROCESSED_DIR)
    }

celery_app = Celery(
    "document_ingestion",
    broker="filesystem://",
    backend=None
)

celery_app.conf.update(
    broker_transport_options=transport_options,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    task_ignore_result=True,
    timezone="Asia/Kolkata",
    enable_utc=True
)

