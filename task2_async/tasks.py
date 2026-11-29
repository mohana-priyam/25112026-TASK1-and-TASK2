import json
from pathlib import Path

import pymupdf
from docx import Document
from openpyxl import load_workbook
from celery.utils.log import get_task_logger

from .celery_app import celery_app

logger = get_task_logger(__name__)

OUTPUT_DIR = Path("output/async")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_document(path):
    """Extract content from PDF, DOCX and XLSX files."""

    path = Path(path)
    extension = path.suffix.lower()
    chunks = []

    if extension == ".pdf":
        pdf = pymupdf.open(path)

        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text().strip()

            if text:
                chunks.append({
                    "text": text,
                    "page": page_number,
                    "section": "PDF Content",
                    "source": path.name
                })

        pdf.close()

    elif extension == ".docx":
        doc = Document(path)
        heading = "General"

        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()

            if not text:
                continue

            if paragraph.style.name.startswith("Heading"):
                heading = text

            chunks.append({
                "text": text,
                "page": None,
                "section": heading,
                "source": path.name
            })

    elif extension == ".xlsx":
        workbook = load_workbook(path, data_only=True)

        for sheet in workbook.worksheets:
            rows = list(sheet.iter_rows(values_only=True))

            if not rows:
                continue

            headers = [
                str(value) if value is not None else f"Column_{i+1}"
                for i, value in enumerate(rows[0])
            ]

            for row in rows[1:]:
                values = [
                    f"{headers[i]}: {value}"
                    for i, value in enumerate(row)
                    if value is not None
                ]

                if values:
                    chunks.append({
                        "text": f"Sheet {sheet.title}: " + ", ".join(values),
                        "page": None,
                        "section": sheet.title,
                        "source": path.name
                    })

        workbook.close()

    else:
        raise ValueError(f"Unsupported file type: {extension}")

    return chunks


def chunk_document(items, chunk_size=500):
    """Split document text into smaller chunks."""

    result = []

    for item in items:
        text = item["text"]

        for start in range(0, len(text), chunk_size):
            result.append({
                "text": text[start:start + chunk_size],
                "metadata": {
                    "source": item["source"],
                    "page": item["page"],
                    "section": item["section"]
                }
            })

    return result


def embed_chunks(chunks):
    """Placeholder for the embedding stage."""

    return [
        {
            **chunk,
            "embedding": None
        }
        for chunk in chunks
    ]


def store_chunks(path, chunks):
    """Save processed chunks as JSON."""

    output_path = OUTPUT_DIR / f"{Path(path).stem}_async.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(chunks, file, indent=4, ensure_ascii=False)

    return str(output_path)


@celery_app.task(
    bind=True,
    name="task2_async.tasks.ingest_document",
    max_retries=3
)
def ingest_document(self, path):
    """Background document ingestion with automatic retries."""

    from .status_store import update_status

    task_id = self.request.id

    try:
        update_status(task_id, "STARTED", "Ingestion started")

        logger.info("Loading document: %s", path)

        loaded = load_document(path)
        chunks = chunk_document(loaded)
        embedded = embed_chunks(chunks)
        output_path = store_chunks(path, embedded)

        result = {
            "file": Path(path).name,
            "chunks": len(embedded),
            "output": output_path
        }

        update_status(task_id, "SUCCESS", result)

        logger.info("Ingestion completed: %s", path)

        return result

    except Exception as error:

        if self.request.retries < self.max_retries:
            update_status(
                task_id,
                "PENDING",
                f"Retrying after error: {error}"
            )

            raise self.retry(
                exc=error,
                countdown=2 ** self.request.retries,
                max_retries=3
            )

        update_status(task_id, "FAILURE", str(error))
        raise
