from app.document_loader import PDF_CATEGORIES
from app.preprocessing import clean_extracted_text, detect_section


def test_repairs_currency_markers_without_changing_amount():
    assert clean_extracted_text("Deposit ■ 1,25,000") == "Deposit ₹ 1,25,000"
    assert clean_extracted_text("Fee I 500") == "Fee ₹ 500"


def test_preserves_table_and_heading_lines():
    text = "RATES AND CHARGES\nProduct | Rate\nSavings | 4.00%"
    assert clean_extracted_text(text) == text
    assert detect_section(text) == "RATES AND CHARGES"


def test_pdf_category_mapping_covers_all_six_documents():
    assert len(PDF_CATEGORIES) == 6
    assert PDF_CATEGORIES["sample_6.pdf"] == "kyc_security"
