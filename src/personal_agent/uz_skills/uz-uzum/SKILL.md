---
name: uz-uzum
description: Watch the owner's own Uzum Market shop through the official Seller API - SKUs that will run out soon and daily sales - and report in Uzbek. Read-only; never changes prices, stock or orders.
---

# Uzum do'kon kuzatuvchi

Use when the owner asks about their Uzum Market shop: which goods are running out, how much was sold today or this
week, or to get such a report every day.

## 1. Connect (once)

The shop is read with the owner's own API key. The owner creates it in seller.uzum.uz → Sozlamalar → API kalitlari
(read access is enough) and saves it on this computer by running:

```text
{{A01}} uzum token
```

The key is typed into that hidden prompt by the owner; never ask for the key in chat and never ask for the cabinet
password. Then `{{A01}} uzum shops` lists the shops the key can see. If there are several, pass `--shop ID` (or the
shop name) to the commands below.

## 2. Stock running out

```text
{{A01}} uzum stock --days 7
```

Returns SKUs whose stock (Uzum warehouse + FBS) lasts fewer than 7 days at the average daily sales Uzum reports,
soonest first: title, stock, daily sales, days left, price. SKUs with no sales are not listed. Report each as
"<title>: <stock> dona qoldi, ~<days_left> kunga yetadi" and put the ones at 0–2 days first. The owner decides what
to restock; you may suggest a quantity as daily sales × the days until the next delivery, marked as an estimate.

## 3. Sales

```text
{{A01}} uzum sales --days 1
```

Returns orders, units, revenue (seller price), seller profit, cancelled count and the top products for the period
(`--days 7` for a week). Report the numbers exactly as returned, in so'm with thousands separated; never invent or
round them into different figures.

## 4. Daily report (only with approval)

Offer it, and schedule only if the owner agrees:

```text
{{A01}} telegram schedule --kind task --repeat daily --at YYYY-MM-DDT21:00:00+05:00 --text "Uzum hisobot: uz-uzum skilli bo'yicha bugungi savdo va tugayotgan tovarlar"
```

The daily run calls `sales --days 1` and `stock --days 7` and sends one short message.

## 5. Competitor prices

Do not scrape competitor product or category pages: uzum.uz robots.txt disallows /product/ and /category/. If the
owner wants a price comparison, ask them to send a ZoomSelling export or screenshots and compare those.

## 6. Never

Never change prices, stock, orders or invoices in the shop through the API or the cabinet; this skill only reads. If
the owner wants a change, tell them what to change and they do it in the cabinet.
