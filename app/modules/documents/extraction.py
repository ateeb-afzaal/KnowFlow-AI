from io import BytesIO

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

MAX_PDF_PAGES = 50
MAX_EXTRACTED_CHARS = 500_000

def extract_text(filename: str, content: bytes) -> str:
    extension = filename.rsplit(".", 1)[-1].lower()

    if extension == "txt":
        text = content.decode("utf-8")

    elif extension == "pdf":
        reader = PdfReader(BytesIO(content))

        if len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError("PDF exceeds the 50-page limit")

        pages = []
        total_chars = 0

        for page in reader.pages:
            page_text = page.extract_text() or ""
            total_chars += len(page_text)

            if total_chars > MAX_EXTRACTED_CHARS:
                raise ValueError("PDF exceeds the extracted-text limit")

            pages.append(page_text)

        text = "\n".join(pages)

    else:
        raise ValueError("Unsupported file type")

    if not text.strip():
        raise ValueError("Document contains no extractable text")

    return text.strip()

def split_text(text: str) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    return splitter.split_text(text)