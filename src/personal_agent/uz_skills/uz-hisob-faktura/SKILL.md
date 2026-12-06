---
name: uz-hisob-faktura
description: Draft an Uzbek schyot (hisobvaraq) or hisob-faktura as Excel, Word or PDF with VAT and the total in words. A draft only; never signs or submits an e-invoice.
---

# Hisob-faktura / schyot (invoice draft)

Use when the owner asks for a schyot, hisobvaraq, hisob-faktura or "to'lov uchun hisob". Build the file with the a01-office tools (openpyxl for XLSX, python-docx for DOCX, then PDF if asked), reopen it and check every number.

## Facts first

Take seller and buyer details only from the owner or cited memory (`{{A01}} memory search QUERY`): name, STIR (INN), address, bank, 20-digit account, 5-digit MFO, director. Never invent a detail, price, MXIK (IKPU) code or contract number; write `[____]` and list the gaps at the end.

Ask whether the seller pays VAT (QQS). If yes, use 12% unless the owner gives another current rate; if not, write "QQSsiz" and no VAT column.

## Layout

1. Title: HISOBVARAQ (schyot) or HISOB-FAKTURA, number and date `DD.MM.YYYY`; contract number and date if given.
2. Seller block and buyer block: name, STIR, address, bank, account, MFO.
3. Table: № | Mahsulot / xizmat nomi | MXIK kodi | O'lchov birligi | Miqdori | Narxi | Summa | QQS stavkasi | QQS summasi | Jami.
4. Totals row, then the grand total in words: "Jami: 1 500 000 (bir million besh yuz ming) so'm 00 tiyin, shu jumladan QQS ...".
5. Signature lines: Rahbar, Bosh hisobchi, Topshirdi / Qabul qildi.

Compute with formulas in XLSX, round money to 2 decimals, format thousands with spaces ("1 250 000,00"). Recalculate once by hand and state that the sums agree.

An official electronic hisob-faktura (ESF) is issued and signed by the owner in their EDI system (for example soliq.uz, Didox or Faktura.uz). Offer the draft for that, never sign or send it yourself.

Report the file path, the grand total and the `[____]` fields still to fill.
