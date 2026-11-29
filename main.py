from pathlib import Path
from datetime import datetime, timezone
import json
import pymupdf
from docx import Document
from openpyxl import load_workbook

from hashing import needs_reindex, update_registry

INPUT_DIR = Path("input")
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def extract_pdf(path):
    chunks = []

    pdf = pymupdf.open(path)

    for page_number, page in enumerate(pdf, start=1):
        text = page.get_text().strip()

        if text:
            chunks.append({
                "text": text,
                "metadata": {
                    "source": path.name,
                    "page": page_number,
                    "section_heading": "PDF Content",
                    "creation_date": datetime.now(timezone.utc).isoformat()
                }
            })

    pdf.close()
    return chunks, len(chunks)


def extract_docx(path):
    doc = Document(path)
    chunks = []
    current_heading = "General"

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()

        if not text:
            continue

        if paragraph.style.name.startswith("Heading"):
            current_heading = text

        chunks.append({
            "text": text,
            "metadata": {
                "source": path.name,
                "page": None,
                "section_heading": current_heading,
                "creation_date": datetime.now(timezone.utc).isoformat()
            }
        })

    return chunks, len(chunks)


def extract_excel(path):
    workbook = load_workbook(path, data_only=True)
    chunks = []

    for sheet in workbook.worksheets:
        rows = list(sheet.iter_rows(values_only=True))

        if not rows:
            continue

        headers = [
            str(value).strip() if value is not None else f"Column_{i + 1}"
            for i, value in enumerate(rows[0])
        ]

        for row_number, row in enumerate(rows[1:], start=2):
            fields = []

            for header, value in zip(headers, row):
                if value is not None and str(value).strip():
                    fields.append(f"{header}: {value}")

            if not fields:
                continue

            chunks.append({
                "text": f"Sheet {sheet.title}: " + ", ".join(fields),
                "metadata": {
                    "source": path.name,
                    "page": None,
                    "section_heading": sheet.title,
                    "creation_date": datetime.now(timezone.utc).isoformat()
                }
            })

    workbook.close()
    return chunks, len(workbook.sheetnames)


def ingest_file(path):
    path = Path(path)

    if not path.exists():
        print(f"{path.name} not found.")
        return

    if not needs_reindex(path):
        print(f"{path.name} unchanged -> skipped")
        return

    extension = path.suffix.lower()

    if extension == ".pdf":
        chunks, pages = extract_pdf(path)

    elif extension == ".docx":
        chunks, pages = extract_docx(path)

    elif extension == ".xlsx":
        chunks, pages = extract_excel(path)

    else:
        print(f"Unsupported file type: {extension}")
        return

    output_file = OUTPUT_DIR / f"{path.stem}_chunks.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(chunks, file, indent=4, ensure_ascii=False)

    update_registry(path, pages, len(chunks))

    print(f"{path.name} new/changed -> re-indexed ({len(chunks)} chunks)")


def run_ingestion():
    for path in sorted(INPUT_DIR.iterdir()):
        if path.is_file():
            ingest_file(path)


if __name__ == "__main__":
    run_ingestion()
