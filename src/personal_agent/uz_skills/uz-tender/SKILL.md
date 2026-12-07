---
name: uz-tender
description: Watch Uzbekistan state tenders (etender.uzex.uz) for lots that fit the company, report new ones daily with links, and draft bid documents. Never registers, signs with ERI or submits a bid.
---

# Tender kuzatuvchi

Use when the owner asks to find state tenders or tanlovs, to watch them every day, or to prepare documents for a lot.

## 1. What to watch (once)

Ask in one message, then save the answer with `{{A01}} memory ingest-text --title "Tender kuzatuvi" --file tender.md --uri a01://tender-kuzatuvi`:

- 3–15 words for what the company sells or does, in the words buyers use (for example: beton, kran, qum, shag'al,
  ta'mirlash, kompyuter). One word per product is enough: the search matches Latin and Cyrillic spelling.
- Regions it can serve (optional) and the price range it can take on (optional).

## 2. Search

```text
{{A01}} tenders search --words "beton,kran" --region "Toshkent" --min 10000000 --max 2000000000
```

It reads the public list of etender.uzex.uz (tenders and tanlovs) and returns name, buyer, region, starting price,
deadline and a link for each match. The match is by part of a word, so drop lots that clearly do not fit (for
example "ekran" for the word "kran") before reporting. Never invent a lot, price or deadline: report only what the
command returned, with its link.

## 3. Daily watch (only with approval)

Offer it, and schedule only if the owner agrees:

```text
{{A01}} telegram schedule --kind task --repeat daily --at YYYY-MM-DDT09:00:00+05:00 --text "Tender kuzatuvi: uz-tender skilli bo'yicha yangi lotlar"
```

The daily run uses `--new`, which returns only lots not reported before:

```text
{{A01}} tenders search --words "beton,kran" --new
```

Report up to 10 lots, nearest deadline first: name, buyer, region, price, deadline, link. If none, say so in one
line. Mention lots whose deadline is within 2 days first.

## 4. Documents for a lot

Open the lot link and read the requirements. Draft what the owner asks for (cover letter, price offer, list of
required certificates, technical answers) from the company profile (`{{A01}} memory search "Korxona profili"`);
missing details stay `[____]`.

Taking part needs the company's own registration and ERI key on the exchange. Registering, signing with ERI, paying
the deposit and submitting the bid are done by the owner; never ask for the ERI password or key file.
