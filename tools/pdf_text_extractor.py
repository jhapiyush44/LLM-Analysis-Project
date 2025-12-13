from langchain_core.tools import tool
from pypdf import PdfReader
import os

@tool
def extract_pdf_text(filename: str) -> str:
    """
    Extract text from a PDF file using pypdf.
    """
    path = os.path.join("LLMFiles", filename)
    reader = PdfReader(path)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return text.strip()
