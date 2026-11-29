import json
from pathlib import Path
from datetime import datetime, timezone
from threading import Lock

STATUS_FILE = Path(__file__).resolve().parent / "task_status.json"
_lock = Lock()


def update_status(task_id, status, details=None):
    with _lock:
        if STATUS_FILE.exists():
            try:
                data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                data = {}
        else:
            data = {}

        record = data.get(task_id, {})
        record.update({
            "task_id": task_id,
            "status": status,
            "updated_at": datetime.now(timezone.utc).isoformat()
        })

        if details is not None:
            record["details"] = details

        data[task_id] = record

        temp_file = STATUS_FILE.with_suffix(".tmp")
        temp_file.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )
        temp_file.replace(STATUS_FILE)


def get_status(task_id):
    if not STATUS_FILE.exists():
        return None

    try:
        data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        return data.get(task_id)
    except (json.JSONDecodeError, OSError):
        return None

