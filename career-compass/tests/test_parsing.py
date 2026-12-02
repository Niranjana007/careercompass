import io

import pytest

from career_compass.parsing import ParsingError, extract_text, extract_text_from_path, normalize_text


def test_normalize_bullets_ligatures_whitespace():
    raw = "Skills\r\n•  Python\t and  SQL\n\n\n\n● ﬁnance data"
    out = normalize_text(raw)
    assert "- Python and SQL" in out
    assert "- finance data" in out
    assert "\n\n\n" not in out


@pytest.mark.parametrize("ext", ["txt", "pdf", "docx"])
def test_synthetic_formats_extract_same_content(resume_dir, ext):
    path = resume_dir / f"R01_data_scientist_mid.{ext}"
    text = extract_text_from_path(path)
    assert "EXPERIENCE" in text.upper()
    assert "Present" in text


def test_pdf_roundtrip_in_memory():
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, "Experienced engineer skilled in Python, Docker and Kubernetes. " * 3)
    text = extract_text(bytes(pdf.output()), "cv.pdf")
    assert "Kubernetes" in text


def test_docx_tables_are_included():
    import docx

    d = docx.Document()
    d.add_paragraph("Profile of a candidate with many skills in data work")
    table = d.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Skills"
    table.rows[0].cells[1].text = "Python, Airflow"
    buf = io.BytesIO()
    d.save(buf)
    text = extract_text(buf.getvalue(), "cv.docx")
    assert "Airflow" in text


def test_utf16_text_file():
    data = "Résumé of a candidate who knows Python and SQL very well".encode("utf-16")
    assert "Résumé" in extract_text(data, "cv.txt")


@pytest.mark.parametrize("data,name,msg", [
    (b"", "cv.pdf", "empty"),
    (b"hello", "cv.xlsx", "Unsupported"),
    (b"hello", "cv.doc", "Legacy"),
    (b"too short", "cv.txt", "Very little text"),
    (b"not a pdf at all, just some bytes that are long enough", "cv.pdf", "could not be opened"),
])
def test_parsing_errors_are_friendly(data, name, msg):
    with pytest.raises(ParsingError, match=msg):
        extract_text(data, name)
