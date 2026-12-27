import re

# Only repair likely OCR/PDF currency glyph substitutions immediately before an amount.
_CURRENCY_AMOUNT = re.compile(r"(?<!\w)(?:■|▮|\u25a0|\u25a1|\u25cf|\u25cb|I|l)\s*(?=(?:\d|,))")


def clean_extracted_text(text: str) -> str:
    """Normalize common PDF extraction artifacts while preserving layout and values."""
    text = text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = _CURRENCY_AMOUNT.sub("₹ ", text)
    # Remove control characters but retain newlines, tabs, table pipes and punctuation.
    text = "".join(char for char in text if char in "\n\t" or ord(char) >= 32)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def detect_section(text: str, fallback: str = "General") -> str:
    """Return the most recent short heading suitable for chunk metadata."""
    candidates = []
    for raw_line in text.splitlines():
        line = raw_line.strip(" #*\t")
        if not line or len(line) > 100 or len(line.split()) > 12:
            continue
        looks_heading = (
            raw_line.strip().startswith(("#", "##", "###"))
            or (line.isupper() and any(char.isalpha() for char in line))
            or line.endswith(":")
        )
        if looks_heading:
            candidates.append(line.rstrip(":"))
    return candidates[-1] if candidates else fallback
