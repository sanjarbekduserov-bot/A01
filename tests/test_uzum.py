import pytest

from personal_agent import uzum


def sku(sku_id, title, active, fbs=0, daily=0.0, price=100_000):
    return {"skuId": sku_id, "skuFullTitle": title, "quantityActive": active, "quantityFbs": fbs,
            "avgdsales": daily, "price": price, "archived": False, "blocked": False}


PRODUCTS = [
    {"productId": 1, "title": "Bodi", "skuList": [sku(11, "Bodi S", 4, daily=2.0), sku(12, "Bodi M", 300, daily=1.0)]},
    {"productId": 2, "title": "Korset", "skuList": [sku(21, "Korset L", 0, daily=0.5), sku(22, "Korset XL", 0, daily=0),
                                                    {**sku(23, "Eski", 0, daily=3), "archived": True}]},
]
ORDERS = [
    {"status": "TO_WITHDRAW", "productTitle": "Bodi", "skuTitle": "Bodi S", "amount": 2, "amountReturns": 0,
     "cancelled": 0, "sellerPrice": 300_000, "sellerProfit": 440_000, "date": 1_765_100_000_000},
    {"status": "PROCESSING", "productTitle": "Bodi", "skuTitle": "Bodi M", "amount": 1, "amountReturns": 0,
     "cancelled": 0, "sellerPrice": 310_000, "sellerProfit": 230_000, "date": 1_765_100_000_000},
    {"status": "CANCELED", "productTitle": "Korset", "skuTitle": "Korset L", "amount": 1, "amountReturns": 0,
     "cancelled": 1, "sellerPrice": 150_000, "sellerProfit": 0, "date": 1_765_100_000_000},
]


@pytest.fixture
def api(monkeypatch):
    calls = []

    def get(path, params=None):
        calls.append((path, params))
        if path == "v1/shops":
            return [{"id": 77, "name": "QOMATIM"}]
        if path == "v1/product/shop/77":
            return {"productList": PRODUCTS, "totalProductsAmount": 2}
        if path == "v1/finance/orders":
            return {"orderItems": ORDERS, "totalElements": 3}
        raise AssertionError(path)

    monkeypatch.setattr(uzum, "get", get)
    return calls


def test_stock_lists_skus_that_run_out_soon_first(api):
    result = uzum.command(["stock", "--days", "7"])
    assert result["shop"] == {"id": 77, "name": "QOMATIM"}
    assert [(item["sku"], item["days_left"]) for item in result["low"]] == [(21, 0), (11, 2)]
    assert result["low"][1]["stock"] == 4 and result["low"][1]["daily_sales"] == 2.0


def test_sales_sums_today_without_cancelled_orders(api):
    result = uzum.command(["sales", "--days", "1"])
    assert result["orders"] == 2 and result["units"] == 3
    assert result["revenue"] == 2 * 300_000 + 310_000
    assert result["profit"] == 440_000 + 230_000
    assert result["cancelled"] == 1
    assert result["top"][0] == {"title": "Bodi", "units": 3, "revenue": 910_000}
    path, params = api[-1]
    assert params["shopIds"] == 77 and params["dateTo"] - params["dateFrom"] == 86_400_000


def test_shop_must_be_named_when_the_key_has_several(api, monkeypatch):
    monkeypatch.setattr(uzum, "get", lambda path, params=None: [{"id": 1, "name": "A"}, {"id": 2, "name": "B"}])
    with pytest.raises(ValueError, match="--shop"):
        uzum.command(["stock"])


def test_missing_token_explains_how_the_owner_adds_it(monkeypatch):
    monkeypatch.setattr(uzum, "configured_secret", lambda name: None)
    with pytest.raises(ValueError, match="uzum token"):
        uzum.get("v1/shops")


def test_more_pages_follow_the_reported_total_and_too_many_fail_loudly(monkeypatch):
    rows = [{"status": "TO_WITHDRAW", "productTitle": "X", "amount": 1, "sellerPrice": 10, "sellerProfit": 8}]
    pages = []
    monkeypatch.setattr(uzum, "get", lambda path, params=None: pages.append(params["page"]) or
                        {"orderItems": rows, "totalElements": 3})
    assert uzum.sales(1, 1)["orders"] == 3 and pages == [0, 1, 2]
    monkeypatch.setattr(uzum, "get", lambda path, params=None: {"orderItems": rows, "totalElements": 10**9})
    with pytest.raises(ValueError, match="--days"):
        uzum.sales(1, 1)
