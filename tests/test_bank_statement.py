from openpyxl import Workbook

from personal_agent import bank_statement

OWN = "20208000900000000001"
EXCHANGE = "\r\n".join([
    "1CClientBankExchange", "СекцияРасчСчет", f"РасчСчет={OWN}", "НачальныйОстаток=100",
    "ВсегоПоступило=900000", "ВсегоСписано=1500000,50", "КонечныйОстаток=-599900,50", "КонецРасчСчет",
    "СекцияДокумент=Платежное поручение", "Номер=12", "Дата=02.09.2026", "Сумма=1500000,50",
    f"ПлательщикСчет={OWN}", "ПлательщикИНН=301234567", "Получатель=OOO Yetkazib beruvchi",
    "ПолучательИНН=302222222", "ПолучательСчет=20208000100000000002", "НазначениеПлатежа=Tovar uchun", "КонецДокумента",
    "СекцияДокумент=Платежное поручение", "Номер=7", "Дата=03.09.2026", "Сумма=900000",
    "Плательщик=Mijoz MChJ", "ПлательщикИНН=303333333", f"ПолучательСчет={OWN}", "НазначениеПлатежа=Xizmat", "КонецДокумента",
])


def test_exchange_file_in_windows_1251_becomes_rows(tmp_path):
    path = tmp_path / "kl_to_1c.txt"
    path.write_bytes(EXCHANGE.encode("cp1251"))
    statement = bank_statement.read(path)
    paid, received = statement["rows"]
    assert paid == {"row": 1, "date": "2026-09-02", "kind": "Платежное поручение", "number": "12",
                    "direction": "chiqim", "counterparty": "OOO Yetkazib beruvchi", "counterparty_inn": "302222222",
                    "amount": 1500000.5, "currency": "UZS", "purpose": "Tovar uchun"}
    assert received["direction"] == "kirim" and received["counterparty"] == "Mijoz MChJ"
    assert statement["check"]["ok"]


def report(tmp_path, closing):
    book = Workbook()
    sheet = book.active
    sheet.append([f"Счет: {OWN}"])
    sheet.append(["ИНН: 301234567"])
    sheet.append(["Остаток на начало периода:", 1000.0])
    sheet.append(["Остаток на конец периода:", closing])
    sheet.append(["Дата", "Счет", "№", "Оп", "МФО", "Оборот дебет", "Оборот кредит", "Назначение"])
    sheet.append(["02.09.2026 12:39", "20208000100000000002/302222222/Yetkazib beruvchi", "12", "01", "00873", 300.0, 0, "Tovar"])
    sheet.append(["03.09.2026 09:00", "20208000100000000003/303333333/Mijoz", "7", "01", "00873", 0, 500.0, "Xizmat"])
    sheet.append(["Итого", None, None, None, None, 300.0, 500.0, None])
    path = tmp_path / "vypiska.xlsx"
    book.save(path)
    return path


def test_excel_report_rows_must_add_up_to_the_bank_totals(tmp_path):
    good = bank_statement.read(report(tmp_path, 1200.0))
    assert good["check"] == {"debit": 300.0, "credit": 500.0, "opening": 1000.0, "closing": 1200.0, "ok": True}
    assert [row["direction"] for row in good["rows"]] == ["chiqim", "kirim"]
    # A misread or missing row shows up as balances that no longer add up.
    assert not bank_statement.read(report(tmp_path, 1100.0))["check"]["ok"]


def test_currency_comes_from_the_account_number():
    statement = {"header": {"РасчСчет": "20208840900000000001"}, "documents": []}
    assert bank_statement.rows(statement) == [] and bank_statement.currency("20208840900000000001") == "USD"


def test_a_file_that_is_not_a_statement_is_refused(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("salom", encoding="utf-8")
    assert bank_statement.read(path) is None
