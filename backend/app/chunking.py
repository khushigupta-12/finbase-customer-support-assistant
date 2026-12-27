from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.preprocessing import detect_section

_SPLITTER = RecursiveCharacterTextSplitter(
    chunk_size=700,
    chunk_overlap=100,
    length_function=len,
    separators=["\n\n", "\n", " | ", ". ", " ", ""],
)


def chunk_pages(pages: list[dict]) -> list[dict]:
    chunks: list[dict] = []
    for page_record in pages:
        text = page_record["text"]
        metadata = page_record["metadata"]
        fallback_section = metadata["category"].replace("_", " ").title()
        current_section = fallback_section
        for part in _SPLITTER.split_text(text):
            current_section = detect_section(part, fallback=current_section)
            chunks.append({
                "text": part,
                "metadata": {**metadata, "section": current_section},
            })
    return chunks
