import pytest

from personal_agent import tenders


def lot(number, name, type_id=1, cost=10_000_000, region="Тошкент шаҳри", end="2026-12-20T18:00:00"):
    return {"id": number, "display_no": f"2611{number}", "name": name, "type_id": type_id, "cost": cost,
            "currency_codeabc": "UZS", "seller_name": "Buyurtmachi", "region_name": region,
            "district_name": "Чилонзор тумани", "end_date": end, "total_count": 0}


PAGES = {
    1: [lot(1, "Автокран хизмати"), lot(2, "Ofis qog'ozi xaridi"), lot(3, "Beton M300 yetkazib berish", region="Бухоро вилояти")],
    2: [lot(4, "Бетон қориш заводи учун кран", type_id=2, cost=900_000_000)],
}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(tenders, "SEEN", tmp_path / "tenders-seen.json")
    calls = []

    def fetch(type_id, start, end):
        calls.append((type_id, start, end))
        rows = PAGES[type_id]
        return [{**row, "total_count": len(rows)} for row in rows][start - 1:end]

    monkeypatch.setattr(tenders, "fetch", fetch)
    return calls


def search(*argv):
    return tenders.command(["search", *argv])


def test_latin_words_find_cyrillic_lots_with_a_link(api):
    found = search("--words", "kran, beton")["lots"]
    assert [item["id"] for item in found] == [1, 3, 4]
    assert found[0]["url"] == "https://etender.uzex.uz/lot/1" and found[0]["type"] == "tanlov"
    assert found[2]["type"] == "tender" and found[2]["cost"] == 900_000_000


def test_region_and_price_narrow_the_list(api):
    assert [item["id"] for item in search("--words", "beton", "--region", "buxoro")["lots"]] == [3]
    assert [item["id"] for item in search("--words", "kran,beton", "--max", "100000000")["lots"]] == [1, 3]


def test_new_only_reports_each_lot_once(api):
    assert len(search("--words", "kran", "--new")["lots"]) == 2
    assert search("--words", "kran", "--new")["lots"] == []
    assert len(search("--words", "kran")["lots"]) == 2  # a plain search still shows everything


def test_paging_stops_at_the_reported_total(api):
    search("--words", "kran")
    assert all(start == 1 for _, start, _ in api)


def test_words_are_required():
    with pytest.raises(ValueError):
        search("--words", " , ")
