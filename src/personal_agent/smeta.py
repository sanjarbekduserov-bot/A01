"""Builds the estimate spreadsheet so every sum is computed here, not left to the model or to Excel formulas.

Phone and Telegram viewers do not calculate formulas, so sums are written as plain numbers.
"""
import argparse
import json
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font

MAX_LINES = 500
HEADER = ['№', "Bo'lim", 'Nomi', 'Turi', 'Birlik', 'Miqdor', "Narx (so'm)", "Summa (so'm)", 'Manba (gapdan)',
          'Narx manbasi', 'Izoh']
MONEY = '#,##0'


def number(value, field):
    if value is None or value == '':
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError(f'{field}: son boʻlishi kerak.')
    amount = Decimal(str(value).replace(' ', '').replace(',', '.'))
    if not amount.is_finite() or amount < 0:
        raise ValueError(f'{field}: manfiy yoki notoʻgʻri son.')
    return amount


def plain(amount):
    return int(amount) if amount == amount.to_integral_value() else float(amount)


def priced(lines):
    rows = []
    for index, line in enumerate(lines, 1):
        quantity, price = number(line.get('quantity'), f'{index}-qator miqdori'), number(line.get('price'), f'{index}-qator narxi')
        notes = [note for note, missing in (('hajm kerak', quantity is None), ('narx kerak', price is None)) if missing]
        notes += [str(line['flag'])] if line.get('flag') else []
        total = (quantity * price).quantize(Decimal('0.01')) if quantity is not None and price is not None else None
        rows.append({**line, 'number': index, 'section': str(line.get('section') or 'Boshqa'), 'quantity': quantity, 'price': price,
                     'total': total, 'notes': notes})
    return rows


def write(rows, data, output):
    book = Workbook()
    sheet = book.active
    sheet.title = 'Smeta'
    sheet.append([f"SMETA (loyiha) · {data.get('object', '')} · mijoz: {data.get('client', '')} · {data.get('date', '')}"])
    sheet.append([data.get('note', '')])
    sheet.append(HEADER)
    sheet.freeze_panes = 'A4'
    sections = {}
    for name in dict.fromkeys(row['section'] for row in rows):
        part = [row for row in rows if row['section'] == name]
        for row in part:
            sheet.append([row['number'], name, row.get('name', ''), row.get('kind', ''), row.get('unit', ''),
                          plain(row['quantity']) if row['quantity'] is not None else 'hajm kerak',
                          plain(row['price']) if row['price'] is not None else 'narx kerak',
                          plain(row['total']) if row['total'] is not None else None,
                          row.get('source', ''), row.get('price_source', ''), ', '.join(row['notes'])])
        sections[name] = sum((row['total'] for row in part if row['total'] is not None), Decimal(0))
        sheet.append(['', '', f'{name} — jami', '', '', '', '', plain(sections[name])])
        sheet.cell(sheet.max_row, 3).font = sheet.cell(sheet.max_row, 8).font = Font(bold=True)
    total = sum(sections.values(), Decimal(0))
    sheet.append(['', '', 'JAMI', '', '', '', '', plain(total)])
    sheet.cell(sheet.max_row, 3).font = sheet.cell(sheet.max_row, 8).font = Font(bold=True)
    if any(row['total'] is None for row in rows):
        sheet.append(['', '', "Hajmi yoki narxi yoʻq qatorlar jamiga kirmagan: «Tekshirish kerak» varagʻiga qarang."])
    for cells in sheet.iter_rows(min_row=4, min_col=6, max_col=8):
        for cell in cells:
            cell.number_format = MONEY
    review = book.create_sheet('Tekshirish kerak')
    review.append(['№', 'Nomi', 'Belgi', 'Manba'])
    for index, row in enumerate(rows, 1):
        if row['notes']:
            review.append([index, row.get('name', ''), ', '.join(row['notes']), row.get('source', '')])
    output.parent.mkdir(parents=True, exist_ok=True)
    book.save(output)
    return sections, total


def build(data, output):
    lines = data.get('lines') if isinstance(data, dict) else None
    if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES or not all(isinstance(l, dict) for l in lines):
        raise ValueError(f'Smeta uchun 1–{MAX_LINES} ta qator kerak.')
    rows = priced(lines)
    sections, total = write(rows, data, Path(output))
    return {'ok': True, 'path': str(output), 'total': plain(total),
            'sections': {name: plain(value) for name, value in sections.items()},
            'missing_quantity': sum(row['quantity'] is None for row in rows),
            'missing_price': sum(row['price'] is None for row in rows),
            'review': sum(bool(row['notes']) for row in rows)}


def command(argv):
    parser = argparse.ArgumentParser(prog='a01 smeta')
    action = parser.add_subparsers(dest='action', required=True).add_parser('xlsx')
    action.add_argument('--input', required=True)
    action.add_argument('--output', required=True)
    options = parser.parse_args(argv)
    data = json.loads(Path(options.input).read_text(encoding='utf-8'))
    return build(data, options.output)
