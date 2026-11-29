from pathlib import Path
from docx import Document
from openpyxl import Workbook
import pymupdf

INPUT_DIR = Path("input")
INPUT_DIR.mkdir(exist_ok=True)


def create_pdf():
    doc = pymupdf.open()

    for page_number in range(1, 4):
        page = doc.new_page()
        page.insert_text(
            (72, 72),
            f"Company Policy - Page {page_number}\n"
            f"Policy section {page_number}: Employees must follow company rules."
        )

    doc.save(INPUT_DIR / "policy.pdf")
    doc.close()


def create_docx():
    doc = Document()

    doc.add_heading("Employee Leave Policy", level=1)
    doc.add_paragraph("Employees can request annual leave.")

    doc.add_heading("Leave Eligibility", level=2)
    doc.add_paragraph("All permanent employees are eligible.")

    doc.add_heading("Leave Approval", level=2)
    doc.add_paragraph("Manager approval is required.")

    doc.add_heading("Leave Rules", level=2)
    doc.add_paragraph("Leave requests must be submitted in advance.")

    doc.add_heading("Sick Leave", level=2)
    doc.add_paragraph("Employees must inform their manager.")

    doc.add_heading("Public Holidays", level=2)
    doc.add_paragraph("Public holidays follow the company calendar.")

    doc.add_heading("Carry Forward", level=2)
    doc.add_paragraph("Unused leave follows company policy.")

    doc.add_heading("Contact Details", level=2)
    doc.add_paragraph("Contact HR for questions.")

    doc.save(INPUT_DIR / "leave.docx")


def create_excel():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Employees"

    sheet.append(["Employee_ID", "Name", "Department", "Salary"])

    for i in range(1, 31):
        sheet.append([
            i,
            f"Employee_{i}",
            "IT" if i % 2 == 0 else "HR",
            25000 + (i * 1000)
        ])

    workbook.save(INPUT_DIR / "new.xlsx")


if __name__ == "__main__":
    create_pdf()
    create_docx()
    create_excel()

    print("Sample files created successfully!")

    for file in INPUT_DIR.iterdir():
        print(file.name)
