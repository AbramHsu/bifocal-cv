import pytest
from app.services.uploads import validate_upload


def test_rejects_extension_mismatch():
    with pytest.raises(ValueError):
        validate_upload("a.pdf", 10, b"PK\x03\x04", 100)


def test_rejects_oversize():
    with pytest.raises(ValueError):
        validate_upload("a.txt", 101, b"", 100)


def test_accepts_pdf_and_docx_magic():
    assert validate_upload("a.pdf", 10, b"%PDF-1.7", 100) == ".pdf"
    assert validate_upload("a.docx", 10, b"PK\x03\x04", 100) == ".docx"
