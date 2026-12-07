"""Finds state tenders on etender.uzex.uz that match the company's words.

The site's own public list API needs no login (robots.txt allows all). Lot names mix Latin and Cyrillic Uzbek and
Russian, so names and words are both compared in a rough Latin spelling.
"""
import argparse
import json
import urllib.error
import urllib.request

from .setup_wizard import private_json
from .voice_common import STATE

API = 'https://apietender.uzex.uz/api/common/TradeList'
LOT_URL = 'https://etender.uzex.uz/lot/{}'
TYPES = {1: 'tanlov', 2: 'tender'}
SEEN = STATE / 'tenders-seen.json'
PAGE = 100
MAX_LOTS = 3000
MAX_SEEN = 20000
MAX_WORDS = 30
LATIN = str.maketrans({
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'ғ': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'j', 'з': 'z', 'и': 'i',
    'й': 'y', 'к': 'k', 'қ': 'q', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'ў': 'o', 'п': 'p', 'р': 'r', 'с': 's',
    'т': 't', 'у': 'u', 'ф': 'f', 'х': 'x', 'ҳ': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sh', 'ъ': '', 'ы': 'i',
    'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya', 'ʻ': '', 'ʼ': '', '‘': '', '’': '', "'": '', '`': ''})


def latin(text):
    return str(text or '').casefold().translate(LATIN)


def fetch(type_id, start, end):
    request = urllib.request.Request(API, data=json.dumps(
        {'from': start, 'to': end, 'typeid': type_id, 'System_Id': 0}).encode(),
        headers={'Content-Type': 'application/json', 'User-Agent': 'A01'}, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            rows = json.loads(response.read(5_000_000))
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise ValueError(f'etender.uzex.uz javob bermadi: {type(error).__name__}.') from error
    if not isinstance(rows, list):
        raise ValueError('etender.uzex.uz kutilmagan javob qaytardi.')
    return [row for row in rows if isinstance(row, dict)]


def lots():
    for type_id in TYPES:
        start = 1
        while start <= MAX_LOTS:
            rows = fetch(type_id, start, start + PAGE - 1)
            yield from rows
            total = int((rows[0] if rows else {}).get('total_count') or 0)
            start += PAGE
            if not rows or start > total:
                break


def view(row):
    return {'id': row.get('id'), 'number': str(row.get('display_no') or ''), 'type': TYPES.get(row.get('type_id'), ''),
            'name': str(row.get('name') or '')[:500], 'buyer': str(row.get('seller_name') or '')[:200],
            'region': ', '.join(str(row[key]) for key in ('region_name', 'district_name') if row.get(key)),
            'cost': row.get('cost'), 'currency': row.get('currency_codeabc') or '', 'deadline': row.get('end_date') or '',
            'url': LOT_URL.format(int(row['id']))}


def matching(rows, words, region=None, low=None, high=None):
    keys = [latin(word) for word in words]
    for row in rows:
        if not isinstance(row.get('id'), int) or not any(key in latin(row.get('name')) for key in keys):
            continue
        place = latin(f"{row.get('region_name') or ''} {row.get('district_name') or ''}")
        cost = row.get('cost') if isinstance(row.get('cost'), (int, float)) else None
        if region and latin(region) not in place:
            continue
        if (low is not None and (cost is None or cost < low)) or (high is not None and (cost is None or cost > high)):
            continue
        yield view(row)


def unseen(found):
    try:
        seen = json.loads(SEEN.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        seen = []
    known = set(seen)
    fresh = [item for item in found if item['id'] not in known]
    private_json(SEEN, (seen + [item['id'] for item in fresh])[-MAX_SEEN:])
    return fresh


def command(argv):
    parser = argparse.ArgumentParser(prog='a01 tenders')
    search = parser.add_subparsers(dest='action', required=True).add_parser('search')
    search.add_argument('--words', required=True, help='Vergul bilan: beton,kran')
    search.add_argument('--region')
    search.add_argument('--min', type=float)
    search.add_argument('--max', type=float)
    search.add_argument('--new', action='store_true', help='Faqat oldin koʻrsatilmagan lotlar')
    options = parser.parse_args(argv)
    words = list(dict.fromkeys(word.strip() for word in options.words.split(',') if word.strip()))[:MAX_WORDS]
    if not words:
        raise ValueError('Qidirish uchun kamida bitta soʻz bering: --words "beton,kran".')
    found = list(matching(lots(), words, options.region, options.min, options.max))
    if options.new:
        found = unseen(found)
    return {'ok': True, 'source': 'etender.uzex.uz', 'count': len(found), 'lots': found}
