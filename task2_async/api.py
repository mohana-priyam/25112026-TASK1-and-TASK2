
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

from .tasks import ingest_document
from .status_store import update_status, get_status

app = FastAPI(
    title="Async Document Ingestion API",
    description="Upload documents for background processing",
    version="1.0"
)

UPLOAD_DIR = Path("input/async_uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".xlsx"}


@app.get("/")
def home():
    return {
        "message": "Async Document Ingestion API is running"
    }


@app.post("/ingest", status_code=202)
async def ingest(file: UploadFile = File(...)):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and XLSX files are supported"
        )

    task_id = str(uuid4())
    safe_name = Path(file.filename).name
    file_path = UPLOAD_DIR / f"{task_id}_{safe_name}"

    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    file_path.write_bytes(content)

    update_status(task_id, "PENDING", "Task queued")

    try:
        ingest_document.apply_async(
            args=[str(file_path)],
            task_id=task_id
        )
    except Exception as error:
        update_status(task_id, "FAILURE", str(error))
        raise HTTPException(
            status_code=503,
            detail="Could not queue ingestion task"
        )

    return JSONResponse(
        status_code=202,
        content={"task_id": task_id}
    )


@app.get("/ingest/{task_id}")
def get_ingestion_status(task_id: str):
    result = get_status(task_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Task ID not found"
        )

    return result 