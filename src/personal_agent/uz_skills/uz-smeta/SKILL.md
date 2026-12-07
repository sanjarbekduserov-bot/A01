---
name: uz-smeta
description: Turn a builder's voice note or text from the site into a draft estimate (smeta, XLSX) and commercial offer (KP, DOCX) priced from the company price list. Never invents a quantity or price; sends to the client only on approval.
---

# Smeta va tijorat taklifi (ovozdan)

Use when the owner or a foreman describes work for a client, usually as a voice note from the site ("Chilonzordagi
kvartira: 3 xona, pol 62 kvadrat laminat, devor shpaklyovka 180 kvadrat..."), and wants a smeta or a KP. Voice notes
arrive as transcribed text; treat words like "kvadrat", "metr", "dona", "qop" as units.

## 1. Facts first

- **Price list.** Search it: `{{A01}} memory search "narxlar ro'yxati"`. If none is saved, ask the owner once for the
  file and save it with `{{A01}} memory ingest FILE`. Without it continue only if the owner says so, marking every
  price "narx kerak".
- **Company details** for the KP (name, STIR, address, phone, director): from the company profile
  (`{{A01}} memory search "Korxona profili"`). Missing ones stay `[____]`.
- **Client and object:** name, address, deadline, advance %, VAT. Ask for what is missing in one short message; if the
  owner says to go on, use: advance 30%, prices without VAT, KP valid 15 days, each marked "kelishiladi".

## 2. Lines

Split the description into sections (demontaj, pol, devor, shift, elektr, santexnika...). For each item: name, unit,
quantity, and the words it came from. A quantity the speaker did not say is never guessed: leave it empty with
"hajm kerak". Simple arithmetic the speaker implies ("3 xona, har biri 4×5") is allowed; write the formula and mark it
"hisoblangan".

Each material gets its installation work line too, unless the price list prices that work "material bilan".
Add nothing the speaker did not mention (transport, axlat chiqarish) unless the owner asks; put such extras in a
separate section.

## 3. Prices

Match each line to the price list by name and unit (convert 100 m² ↔ m², t ↔ kg). Write the source in every line:
"ro'yxat: <qator>". No match: "narx kerak" and no sum. Never borrow the price of another item. A web market price may
be used only when the owner allows it, marked "taxminiy — <sayt>, <sana>".

## 4. Files

Build them with the a01-office tools: openpyxl for XLSX, python-docx for DOCX. Reopen each file and check the numbers.

- `smeta-<obyekt>-<sana>.xlsx`, sheet **Smeta**: №, bo'lim, nomi, turi (ish/material), birlik, miqdor, narx, summa,
  manba (gapdan), narx manbasi. Section subtotals and a grand total; money format `#,##0`; header frozen. Sheet
  **Tekshirish kerak**: every "hajm kerak", "narx kerak", "hisoblangan" and "taxminiy" line.
- `KP-<obyekt>-<sana>.docx`, one or two pages: company details, date and number (`KP-YYYYMMDD-01`), client, object,
  a table by section (section, main works, sum), the total in figures and words, VAT status, terms (deadline,
  advance, payment of the rest, who buys materials, warranty), validity as an end date ("YYYY-MM-DD gacha", the date
  plus the validity days), signature line, "Ilova: smeta (xlsx)". A term the owner or the profile did not give is
  written "kelishiladi": never fill in a warranty period, payment schedule or deadline yourself. Start from these
  lines and change only the values the owner gave:

  ```text
  Bajarish muddati: kelishiladi
  To'lov: avans 30% (kelishiladi), qolgan qismi: kelishiladi
  Materiallar: kelishiladi
  Kafolat: kelishiladi
  Taklif YYYY-MM-DD gacha amal qiladi
  ``` If any line is estimated
  or unpriced add: "Narx yakuniy hajm va narxlar tasdiqlangach aniqlashtiriladi."

Check every line (quantity × price), each subtotal and the grand total twice.

## 5. Report and sending

Reply in 3–6 lines: the total, the biggest sections, how many lines need a quantity or a price, and the file paths.
These are drafts: the owner checks them. Send the KP to the client only after the owner says to, with
`{{A01}} telegram send-file --chat ID --path FILE`, and report the message ID.
