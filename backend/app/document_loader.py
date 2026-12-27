from pathlib import Path

import fitz

from app.preprocessing import clean_extracted_text

PDF_CATEGORIES = {
    "sample_1.pdf": "fixed_deposits_wealth",
    "sample_2.pdf": "payments_upi",
    "sample_3.pdf": "credit_cards",
    "sample_4.pdf": "savings_banking",
    "sample_5.pdf": "personal_loans",
    "sample_6.pdf": "kyc_security",
}


def load_pdf_pages(data_dir: Path) -> list[dict]:
    """Extract each PDF page into a text record while preserving reading order."""
    records: list[dict] = []
    present_files = [filename for filename in PDF_CATEGORIES if (data_dir / filename).is_file()]
    missing_files = [filename for filename in PDF_CATEGORIES if filename not in present_files]
    if present_files and missing_files:
        raise FileNotFoundError(
            "The PDF knowledge base must be complete before indexing; missing: "
            + ", ".join(missing_files)
        )
    for filename, category in PDF_CATEGORIES.items():
        pdf_path = data_dir / filename
        if not pdf_path.is_file():
            continue
        try:
            with fitz.open(pdf_path) as document:
                for page_index, page in enumerate(document):
                    # Text blocks preserve visual ordering better than a flattened raw stream.
                    blocks = sorted(page.get_text("blocks"), key=lambda block: (round(block[1], 1), block[0]))
                    page_text = "\n".join(str(block[4]) for block in blocks if len(block) > 4)
                    cleaned = clean_extracted_text(page_text)
                    if cleaned:
                        records.append({
                            "text": cleaned,
                            "metadata": {
                                "source": filename,
                                "page": page_index + 1,
                                "category": category,
                            },
                        })
        except (fitz.FileDataError, OSError) as exc:
            raise ValueError(f"Could not read {pdf_path.name}: {exc}") from exc
    return records
