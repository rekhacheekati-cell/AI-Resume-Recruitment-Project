
import pymupdf
from docx import Document
import io


def extract_text_from_pdf(file):
    text = ""

    pdf_document = pymupdf.open(
        stream=file.read(),
        filetype="pdf"
    )

    for page in pdf_document:
        text += page.get_text()

    pdf_document.close()
    return text


def extract_text_from_docx(file):
    document = Document(io.BytesIO(file.read()))

    text = []

    for paragraph in document.paragraphs:
        text.append(paragraph.text)

    return "\n".join(text)


def extract_resume_text(file):
    if file.name.lower().endswith(".pdf"):
        return extract_text_from_pdf(file)

    elif file.name.lower().endswith(".docx"):
        return extract_text_from_docx(file)

    return ""
