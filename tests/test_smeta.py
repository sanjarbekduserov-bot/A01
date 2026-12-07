import json

import pytest
from openpyxl import load_workbook

from personal_agent import smeta

LINES = {
    "object": "Chilonzor 9-kvartal", "client": "Akmal aka", "date": "2026-12-07", "note": "Narxlar QQSsiz",
    "lines": [
        {"section": "Pol", "name": "Laminat (material)", "kind": "material", "unit": "m²", "quantity": 50.4,
         "price": 120000, "source": "pol 48 kvadrat", "price_source": "ro'yxat: P2", "flag": "hisoblangan"},
        {"section": "Pol", "name": "Laminat yotqizish", "kind": "ish", "unit": "m²", "quantity": 48,
         "price": 35000, "source": "pol 48 kvadrat", "price_source": "ro'yxat: P1"},
        {"section": "Elektr", "name": "Rozetka o'rnatish", "kind": "ish", "unit": "dona", "quantity": None,
         "price": 40000, "source": "rozetka ham qo'yamiz", "price_source": "ro'yxat: E1"},
        {"section": "Devor", "name": "Bo'yoq", "kind": "material", "unit": "m²", "quantity": 130,
         "price": None, "source": "keyin bo'yaymiz", "price_source": ""},
    ],
}


def build(tmp_path, data=LINES):
    source = tmp_path / "lines.json"
    source.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return smeta.command(["xlsx", "--input", str(source), "--output", str(tmp_path / "smeta.xlsx")])


def test_sums_are_written_as_numbers_that_any_viewer_shows(tmp_path):
    result = build(tmp_path)
    assert result["total"] == 7728000 and result["sections"] == {"Pol": 7728000, "Elektr": 0, "Devor": 0}
    book = load_workbook(tmp_path / "smeta.xlsx")
    cells = [cell.value for sheet in book for row in sheet.iter_rows() for cell in row]
    assert not any(isinstance(value, str) and value.startswith("=") for value in cells)
    assert 6048000 in cells and 1680000 in cells and 7728000 in cells


def test_missing_quantity_or_price_is_marked_and_left_out_of_the_total(tmp_path):
    result = build(tmp_path)
    assert result["missing_quantity"] == 1 and result["missing_price"] == 1 and result["review"] == 3
    review = load_workbook(tmp_path / "smeta.xlsx")["Tekshirish kerak"]
    text = " ".join(str(cell.value) for row in review.iter_rows() for cell in row)
    assert "hajm kerak" in text and "narx kerak" in text and "hisoblangan" in text


def test_bad_lines_are_refused(tmp_path):
    bad = {**LINES, "lines": [{**LINES["lines"][0], "quantity": -1}]}
    with pytest.raises(ValueError):
        build(tmp_path, bad)
    with pytest.raises(ValueError):
        build(tmp_path, {**LINES, "lines": []})
