import json

import pytest

from personal_agent import lexuz

ROW = ('<tr class="dd-table__main-item"><td><a href="/uz/docs/-{id}?query=x#sr-1" target="_blank">{title}</a>'
       '<span class="badge">Kodeks, 30.12.2019</span><i class="status_code_{code}"></i></td></tr>')


def search_page(*rows):
    return "<table>" + "".join(ROW.format(id=i, title=t, code=c) for i, t, c in rows) + "</table>"


def test_search_rows_keep_the_signed_id_and_mark_acts_not_in_force():
    found = lexuz.parse_search(search_page(("4674902", "Soliq kodeksi", "y"), ("111", "Eski qaror", "r")))
    assert found[0] == {"id": "-4674902", "title": "Soliq kodeksi", "info": "Kodeks, 30.12.2019", "status": "amalda"}
    assert found[1]["status"].startswith("amalda emas")


def test_key_acts_come_first_when_the_query_names_them():
    ranked = lexuz.rank("soliq kodeksi", [{"id": "-9", "title": "Soliq kodeksiga o'zgartirish", "info": "", "status": "amalda"}])
    assert ranked[0]["id"] == "-4674902"


def test_excerpt_returns_the_text_around_each_match_and_none_when_absent():
    text = "kirish " * 100 + "462-modda. Aylanmadan olinadigan soliq " + "matn " * 100
    part = lexuz.excerpt(text, "462-modda")
    assert part.index("462-modda") == 200 and "Aylanmadan" in part  # 200 characters of context before the match
    assert lexuz.excerpt(text, "999-modda") is None


def test_html_to_text_drops_scripts_and_keeps_paragraphs():
    assert lexuz.html_to_text("<script>x()</script><p>Birinchi&nbsp;qism</p><p>Ikkinchi</p>") == "Birinchi qism\nIkkinchi"


def test_read_rejects_anything_but_a_document_number():
    with pytest.raises(ValueError):
        lexuz.read("../etc/passwd")


def test_cbu_rate_is_parsed_from_the_bank_answer():
    answer = json.dumps([{"Ccy": "USD", "Rate": "12650.31", "Nominal": "1", "Date": "05.12.2026"}])
    assert lexuz.parse_cbu(json.loads(answer), "USD") == {
        "currency": "USD", "rate": 12650.31, "nominal": 1, "date": "05.12.2026", "source": "cbu.uz"}
    with pytest.raises(ValueError):
        lexuz.parse_cbu([], "USD")


def test_command_runs_search_with_the_owner_language(monkeypatch):
    seen = {}
    monkeypatch.setattr(lexuz, "search", lambda query, lang, kind: seen.update(q=query, lang=lang, kind=kind) or [])
    lexuz.command(["search", "soliq kodeksi", "--type", "kodeks"])
    assert seen == {"q": "soliq kodeksi", "lang": "uz", "kind": "kodeks"}
