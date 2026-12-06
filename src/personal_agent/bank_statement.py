"""Bank statements read into plain rows the accountant agent can post: 1C exchange files and bank Excel reports.

Ported from the owner's Ascent Assistant (bank/statement.js, bank/rows.js). Reading is deterministic and local; each
statement carries a totals check so a misread row is caught before anything is proposed for posting.
"""
import argparse
import re
from pathlib import Path

ACCOUNT_CURRENCY = {'000': 'UZS', '840': 'USD', '978': 'EUR', '643': 'RUB', '156': 'CNY'}  # account digits 6-8


def currency(account):
    return ACCOUNT_CURRENCY.get(str(account or '')[5:8], 'UZS')


def _number(value):
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r'[\s\xa0]', '', str(value or '')).replace(',', '.')
    return float(text) if re.fullmatch(r'-?\d+(\.\d+)?', text) else None


def _date(value):
    found = re.match(r'(\d{2})\.(\d{2})\.(\d{4})', str(value or '').strip())
    return f'{found[3]}-{found[2]}-{found[1]}' if found else str(value or '')


def _check(opening, debit, credit, closing):
    ok = None if opening is None or closing is None else round(opening - debit + credit, 2) == round(closing, 2)
    return {'debit': round(debit, 2), 'credit': round(credit, 2), 'opening': opening, 'closing': closing, 'ok': ok}


def decode(raw):
    if raw.startswith(b'\xef\xbb\xbf'):
        return raw[3:].decode('utf-8')
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        return raw.decode('cp1251')  # 1C and Uzbek bank clients write Windows-1251 by default


def parse_exchange(text):
    header, documents, document = {}, [], None
    for line in text.splitlines():
        key, equals, value = line.strip().partition('=')
        if key == 'СекцияДокумент':
            document = {'kind': value}
        elif key == 'КонецДокумента' and document is not None:
            documents.append(document)
            document = None
        elif equals:
            (document if document is not None else header)[key] = value
    return {'header': header, 'documents': documents}


def rows(statement):
    own = {statement['header'].get('РасчСчет')} - {None, ''}
    result = []
    for index, document in enumerate(statement['documents'], 1):
        paid = document.get('ПлательщикСчет') in own
        side = 'Получатель' if paid else 'Плательщик'
        result.append({'row': index, 'date': _date(document.get('Дата')), 'kind': document.get('kind', ''),
                       'number': document.get('Номер', ''), 'direction': 'chiqim' if paid else 'kirim',
                       'counterparty': document.get(side, ''), 'counterparty_inn': document.get(side + 'ИНН', ''),
                       'amount': _number(document.get('Сумма')), 'currency': currency(next(iter(own), '')),
                       'purpose': document.get('НазначениеПлатежа', '')})
    return result


def _exchange_check(header, found):
    debit = sum(row['amount'] or 0 for row in found if row['direction'] == 'chiqim')
    credit = sum(row['amount'] or 0 for row in found if row['direction'] == 'kirim')
    check = _check(_number(header.get('НачальныйОстаток')), debit, credit, _number(header.get('КонечныйОстаток')))
    totals = (_number(header.get('ВсегоСписано')), _number(header.get('ВсегоПоступило')))
    if check['ok'] and None not in totals:
        check['ok'] = totals == (check['debit'], check['credit'])
    return check


def read_report(path):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=True)
    try:  # read-only books keep the file open on Windows until closed
        lines = [list(line) for line in book.worksheets[0].iter_rows(values_only=True)]
    finally:
        book.close()
    head = next((i for i, line in enumerate(lines) if 'Дата' in line and 'Оборот дебет' in line), None)
    if head is None:
        return None
    columns = {name: lines[head].index(name) for name in lines[head] if name}
    top = ' '.join(str(cell) for line in lines[:head] for cell in line if cell is not None)
    account = re.search(r'Сч[её]т:\s*(\d{20})', top)
    balance = lambda word: next((_number(cell) for line in lines[:head] if any(word in str(c) for c in line if c)
                                 for cell in line if _number(cell) is not None), None)
    found = []
    for line in lines[head + 1:]:
        first = str(line[0] or '')
        if first.startswith('Итог'):
            break
        debit, credit = (_number(line[columns[name]]) or 0 for name in ('Оборот дебет', 'Оборот кредит'))
        if not first or not (debit or credit):
            continue
        party = (str(line[columns['Счет']] or '').split('/') + ['', '', ''])[:3]
        found.append({'row': len(found) + 1, 'date': _date(first), 'kind': str(line[columns.get('Оп', 0)] or ''),
                      'number': str(line[columns['№']] or ''), 'direction': 'chiqim' if debit else 'kirim',
                      'counterparty': party[2], 'counterparty_inn': party[1], 'amount': debit or credit,
                      'currency': currency(account[1] if account else ''),
                      'purpose': str(line[columns['Назначение']] or '')})
    inn = re.search(r'ИНН:?\s*(\d{9})', top)
    debit = sum(row['amount'] for row in found if row['direction'] == 'chiqim')
    credit = sum(row['amount'] for row in found if row['direction'] == 'kirim')
    return {'account': account[1] if account else None, 'inn': inn[1] if inn else None, 'rows': found,
            'check': _check(balance('на начало'), debit, credit, balance('на конец'))}


def read(path):
    path = Path(path)
    if path.suffix.lower() == '.xlsx':
        return read_report(path)
    text = decode(path.read_bytes())
    if not text.lstrip().startswith('1CClientBankExchange'):
        return None
    statement = parse_exchange(text)
    found = rows(statement)
    return {'account': statement['header'].get('РасчСчет'), 'inn': None, 'rows': found,
            'check': _exchange_check(statement['header'], found)}


def command(argv):
    parser = argparse.ArgumentParser(prog='a01 bank')
    parser.add_subparsers(dest='action', required=True).add_parser('read').add_argument('file')
    options = parser.parse_args(argv)
    statement = read(options.file)
    if statement is None:
        raise ValueError('Bu bank koʻchirmasi emas: 1CClientBankExchange fayli yoki bankning Excel '
                         '«Сведения о работе счета» hisobotini bering.')
    return {'ok': True, **statement}
