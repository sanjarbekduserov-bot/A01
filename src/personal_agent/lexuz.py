"""Current legislation from lex.uz and official Central Bank rates, read live so the agent never quotes a rate from memory.

Ported from the owner's Ascent Assistant (law/lexuz.js, rates/cbu.js). Only lex.uz and cbu.uz are contacted, and only
with the search words, a document number or a currency code.
"""
import argparse
import html
import json
import re
from datetime import date
from urllib.parse import quote
from urllib.request import Request, urlopen

BASE = 'https://lex.uz'
TIMEOUT = 60
MAX_CHARS = 12_000
# lex.uz searches full text newest first, so the code itself can sit below its amendments; key acts are pinned
# (Uzbek-language ids, checked on lex.uz 06.12.2026). Their current wording is still read live.
KEY_ACTS = [
    {'id': '-4674902', 'title': 'Oʻzbekiston Respublikasining Soliq kodeksi', 'info': 'Kodeks, 30.12.2019'},
    {'id': '-6257288', 'title': 'Oʻzbekiston Respublikasining Mehnat kodeksi', 'info': 'Kodeks, 28.10.2022'},
    {'id': '-2931253', 'title': 'Buxgalteriya hisobi toʻgʻrisidagi qonun (OʻRQ-404)', 'info': 'Qonun, 13.04.2016'},
]
ACT_TYPES = {'kodeks': 3964, 'qonun': 3968, 'qaror': 3972, 'farmon': 3973, 'buyruq': 486}
MENU = re.compile(r'(Hujjatga taklif yuborish|Hujjat elementidan havola olish|Audioni tinglash|'
                  r'Предложения по документу|Прослушать аудио|Получить ссылку из элемента документа) ?')
_cache = {}  # a code is several MB: read it once per process


def html_to_text(page):
    page = re.sub(r'<(script|style|noscript)[\s\S]*?</\1>', ' ', page, flags=re.I)
    page = re.sub(r'<(br|/p|/div|/tr|/li|/h\d)[^>]*>', '\n', page, flags=re.I)
    text = html.unescape(re.sub(r'<[^>]+>', ' ', page)).replace('\xa0', ' ')
    text = re.sub(r'[^\S\r\n]+', ' ', text)
    return re.sub(r'\s*\n\s*', '\n', text).strip()


def parse_search(page):
    rows = []
    for row in page.split('<tr class="dd-table__main-item">')[1:]:
        link = re.search(r'href="/(?:ru|uz|oz|en)/docs/(-?\d+)[^"]*"[^>]*>([\s\S]*?)</a>', row)
        if not link:
            continue
        code = re.search(r'status_code_(\w+)', row)
        badge = re.search(r'<span class="badge[^"]*">([\s\S]*?)</span>', row)
        status = ('amalda' if code and code[1] == 'y' else
                  f'amalda emas (belgi {code[1]}): tahririni tekshiring' if code else 'holati koʻrsatilmagan')
        rows.append({'id': link[1], 'title': html_to_text(link[2]), 'info': html_to_text(badge[1]) if badge else '',
                     'status': status})
    return rows


def _stems(text):
    return [word[:5] for word in re.sub(r'[«»"\'.,]', ' ', str(text).lower()).split() if len(word) > 3]


def rank(query, found):
    words = _stems(query)
    score = lambda title: sum(word in title.lower() for word in words)
    key = sorted(({**act, 'status': 'amalda (tahririni read bilan tekshiring)'} for act in KEY_ACTS
                  if score(act['title'])), key=lambda act: -score(act['title']))
    rest = [row for row in found if all(row['id'] != act['id'] for act in key)]
    rest.sort(key=lambda row: -score(row['title']))  # stable: equal scores keep lex.uz's newest-first order
    return (key + rest)[:15]


def excerpt(text, find, limit=MAX_CHARS):
    if not find:
        return text[:limit] + ('\n…[davomi: --find bilan modda raqami yoki soʻzni bering]' if len(text) > limit else '')
    low, needle, at = text.lower(), find.lower(), []
    index = low.find(needle)
    while index >= 0 and len(at) < 3:
        at.append(index)
        index = low.find(needle, index + len(needle))
    if not at:
        return None
    part = limit // len(at)
    return '\n…\n'.join(text[max(0, i - 200):max(0, i - 200) + part] for i in at)


def _get(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=TIMEOUT) as response:
            return response.read().decode('utf-8', errors='replace')
    except OSError as error:
        raise ValueError(f'{url.split("/")[2]} javob bermadi ({error}). Amaldagi tahrir tekshirilmadi: '
                         'egasiga shuni ayting, xotiradan javob bermang.') from None


def search(query, lang='uz', kind=None):
    if not str(query).strip():
        raise ValueError('Qidiruv soʻzlarini kiriting.')
    form = f'&fform_id={ACT_TYPES[kind]}' if kind in ACT_TYPES else ''
    return rank(query, parse_search(_get(f'{BASE}/{lang}/search/all?query={quote(str(query))}{form}')))


def read(identifier, find=None, lang='uz'):
    if not re.fullmatch(r'-?\d{3,10}', str(identifier)):
        raise ValueError('lex.uz hujjat raqami faqat raqamlardan iborat (search natijasidagi id).')
    key = (lang, str(identifier))
    if key not in _cache:
        page = _get(f'{BASE}/{lang}/docs/{identifier}')
        title = re.search(r'<title>([\s\S]*?)</title>', page, re.I)
        body = re.search(r'<div[^>]+id="divCont"[^>]*>([\s\S]*)', page, re.I)
        if len(_cache) >= 5:
            _cache.pop(next(iter(_cache)))
        _cache[key] = (html_to_text(title[1]) if title else '', MENU.sub('', html_to_text(body[1] if body else page)))
    title, text = _cache[key]
    part = excerpt(text, find)
    return {'url': f'{BASE}/{lang}/docs/{identifier}', 'title': title,
            'text': part if part is not None else f'«{find}» topilmadi. Boshqa yozilishini sinang, masalan «462-modda».'}


def parse_cbu(answer, currency):
    row = next((row for row in answer if row.get('Ccy') == currency), None) if isinstance(answer, list) else None
    if not row:
        raise ValueError(f'Markaziy bank {currency} kursini qaytarmadi.')
    return {'currency': row['Ccy'], 'rate': float(row['Rate']), 'nominal': int(row['Nominal']), 'date': row['Date'],
            'source': 'cbu.uz'}


def cbu_rate(currency, on=None):
    currency = str(currency).upper()
    if not re.fullmatch(r'[A-Z]{3}', currency):
        raise ValueError('Valyuta kodi uch harf boʻlsin, masalan USD.')
    on = on or date.today().isoformat()
    date.fromisoformat(on)  # rejects anything but YYYY-MM-DD before it reaches the URL
    return parse_cbu(json.loads(_get(f'https://cbu.uz/ru/arkhiv-kursov-valyut/json/{currency}/{on}/')), currency)


def command(argv):
    parser = argparse.ArgumentParser(prog='a01 law')
    actions = parser.add_subparsers(dest='action', required=True)
    found = actions.add_parser('search')
    found.add_argument('query')
    found.add_argument('--lang', choices=['uz', 'oz', 'ru', 'en'], default='uz')
    found.add_argument('--type', dest='kind', choices=list(ACT_TYPES))
    text = actions.add_parser('read')
    text.add_argument('id')
    text.add_argument('--find')
    text.add_argument('--lang', choices=['uz', 'oz', 'ru', 'en'], default='uz')
    rate = actions.add_parser('rate')
    rate.add_argument('currency')
    rate.add_argument('--date')
    options = parser.parse_args(argv)
    if options.action == 'search':
        return {'ok': True, 'acts': search(options.query, options.lang, options.kind)}
    if options.action == 'read':
        return {'ok': True, **read(options.id, options.find, options.lang)}
    return {'ok': True, **cbu_rate(options.currency, options.date)}
