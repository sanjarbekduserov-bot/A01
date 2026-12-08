"""Reads the owner's own Uzum Market shop through the official Seller OpenAPI: stock running out and sales.

Only read (GET) calls are made. The owner creates the API key in seller.uzum.uz → Settings → API keys and saves it
with `<A01 command> uzum token`; the key is never typed into chat. Competitor product pages are not read: uzum.uz robots.txt
disallows /product/ and /category/.
"""
import argparse
import getpass
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

from .setup_wizard import save_secret
from .voice_common import configured_secret

API = 'https://api-seller.uzum.uz/api/seller-openapi/'
TOKEN = 'UZUM_SELLER_TOKEN'
PAGE = 100
MAX_PAGES = 50
DAY_MS = 86_400_000
NOT_SOLD = {'CANCELED'}


def get(path, params=None):
    token = configured_secret(TOKEN)
    if not token:
        from .onboarding import command_prefix
        raise ValueError('Uzum API kaliti saqlanmagan. Egasi seller.uzum.uz → Sozlamalar → API kalitlari boʻlimida '
                         f'kalit yaratib, kompyuterda `{command_prefix()} uzum token` buyrugʻi bilan oʻzi kiritsin.')
    url = API + path + ('?' + urllib.parse.urlencode(params, doseq=True) if params else '')
    request = urllib.request.Request(url, headers={'Authorization': token, 'Accept': 'application/json',
                                                   'User-Agent': 'A01'})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read(20_000_000))
    except urllib.error.HTTPError as error:
        hint = {401: 'kalit yoʻq', 403: 'kalit notoʻgʻri yoki bu doʻkonga ruxsati yoʻq'}.get(error.code, 'xato')
        raise ValueError(f'Uzum API {error.code}: {hint}.') from error
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise ValueError(f'Uzum API javob bermadi: {type(error).__name__}.') from error


def shop(wanted=None):
    shops = [{'id': item.get('id'), 'name': item.get('name') or ''} for item in get('v1/shops') or []
             if isinstance(item, dict) and isinstance(item.get('id'), int)]
    if wanted:
        shops = [item for item in shops if str(item['id']) == wanted or item['name'].casefold() == wanted.casefold()]
    if len(shops) != 1:
        names = ', '.join(f"{item['name']} ({item['id']})" for item in shops) or 'topilmadi'
        raise ValueError(f'Doʻkonni --shop bilan tanlang: {names}.')
    return shops[0]


def pages(path, params, key, total):
    """All rows, stopping at the total the API reports or an empty page; never silently cut short."""
    seen = 0
    for page in range(MAX_PAGES):
        data = get(path, {**params, 'page': page, 'size': PAGE}) or {}
        rows = [row for row in data.get(key) or [] if isinstance(row, dict)]
        yield from rows
        seen += len(rows)
        if not rows or seen >= int(data.get(total) or 0):
            return
    raise ValueError(f'Uzum: {MAX_PAGES * PAGE} dan ortiq yozuv, davrni qisqartiring (--days).')


def skus(shop_id):
    for product in pages(f'v1/product/shop/{shop_id}', {'filter': 'ALL'}, 'productList', 'totalProductsAmount'):
        for item in product.get('skuList') or []:
            if not item.get('archived'):
                yield product, item


def low_stock(shop_id, days):
    low = []
    for product, item in skus(shop_id):
        stock = int(item.get('quantityActive') or 0) + int(item.get('quantityFbs') or 0)
        daily = float(item.get('avgdsales') or 0)
        if daily <= 0:
            continue
        left = int(stock // daily)
        if left < days:
            low.append({'sku': item.get('skuId'), 'title': item.get('skuFullTitle') or product.get('title') or '',
                        'stock': stock, 'daily_sales': daily, 'days_left': left, 'price': item.get('price')})
    return sorted(low, key=lambda row: row['days_left'])


def orders(shop_id, start, end):
    return pages('v1/finance/orders', {'shopIds': shop_id, 'dateFrom': start, 'dateTo': end, 'group': 'false'},
                 'orderItems', 'totalElements')


def sales(shop_id, days):
    end = int(time.time() * 1000)
    totals, top, cancelled = defaultdict(int), defaultdict(lambda: {'units': 0, 'revenue': 0}), 0
    for row in orders(shop_id, end - days * DAY_MS, end):
        if row.get('status') in NOT_SOLD:
            cancelled += 1
            continue
        amount = int(row.get('amount') or 0)
        units = amount - int(row.get('amountReturns') or 0)
        revenue = units * int(row.get('sellerPrice') or 0)
        totals['orders'] += 1
        totals['units'] += units
        totals['revenue'] += revenue
        # shortcut: sellerProfit is taken as the row total (cabinet's "K vyvodu"); check against a live shop.
        totals['profit'] += int(row.get('sellerProfit') or 0) * units // amount if amount else 0
        product = top[row.get('productTitle') or row.get('skuTitle') or '']
        product['units'] += units
        product['revenue'] += revenue
    best = sorted(({'title': title, **value} for title, value in top.items()), key=lambda row: -row['revenue'])
    return {**{key: totals[key] for key in ('orders', 'units', 'revenue', 'profit')},
            'cancelled': cancelled, 'top': best[:10]}


def command(argv):
    parser = argparse.ArgumentParser(prog='a01 uzum')
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('token', help='Egasi API kalitini oʻzi kiritadi')
    actions.add_parser('shops')
    for name, default in (('stock', 7), ('sales', 1)):
        action = actions.add_parser(name)
        action.add_argument('--shop', help='Doʻkon ID yoki nomi')
        action.add_argument('--days', type=int, default=default)
    options = parser.parse_args(argv)
    if options.action == 'token':
        save_secret(TOKEN, getpass.getpass('Uzum API kaliti (ekranda koʻrinmaydi): '))
        return {'ok': True, 'saved': TOKEN}
    if options.action == 'shops':
        return {'ok': True, 'shops': get('v1/shops')}
    if not 1 <= options.days <= 90:
        raise ValueError('--days 1 dan 90 gacha boʻlsin.')
    chosen = shop(options.shop)
    if options.action == 'stock':
        return {'ok': True, 'shop': chosen, 'days': options.days, 'low': low_stock(chosen['id'], options.days)}
    return {'ok': True, 'shop': chosen, 'days': options.days, **sales(chosen['id'], options.days)}
