import fitz
import pytest
from docx import Document
from app.services.text_extract import TextExtractError, extract_text


def _docx(tmp_path):
    path = tmp_path / "r.docx"
    doc = Document()
    doc.add_paragraph("张三 后端工程师")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Python"
    table.rows[0].cells[1].text = "Kubernetes"
    doc.save(path)
    return path


def _pdf(tmp_path, text="Zhang San Backend"):
    path = tmp_path / "r.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(path)
    doc.close()
    return path


def test_docx_text_and_tables(tmp_path):
    text = extract_text(_docx(tmp_path))
    assert "张三" in text and "Kubernetes" in text


def test_pdf_with_text_layer(tmp_path):
    assert "Zhang San" in extract_text(_pdf(tmp_path))


def test_scanned_pdf_raises_no_text_layer(tmp_path):
    path = tmp_path / "blank.pdf"
    doc = fitz.open(); doc.new_page(); doc.save(path); doc.close()
    with pytest.raises(TextExtractError) as exc:
        extract_text(path)
    assert exc.value.code == "no_text_layer"


def test_gbk_txt(tmp_path):
    path = tmp_path / "r.txt"
    path.write_bytes("张三".encode("gbk"))
    assert "张三" in extract_text(path)


def test_legacy_doc_rejected(tmp_path):
    path = tmp_path / "r.doc"; path.write_bytes(b"x")
    with pytest.raises(TextExtractError) as exc:
        extract_text(path)
    assert exc.value.code == "unsupported_type"
