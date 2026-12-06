---
name: uz-rasmiy-hujjat
description: Draft Uzbek official and business documents (ariza, xizmat xati, tushuntirish xati, ishonchnoma, dalolatnoma, buyruq, ma'lumotnoma) as a Word file in the standard layout.
---

# Rasmiy hujjat (official documents)

Use when the owner asks for an ariza, xizmat xati, tushuntirish xati, ishonchnoma, dalolatnoma, buyruq, bildirishnoma, ma'lumotnoma or a similar letter. Build the DOCX with python-docx following the a01-office skill, then reopen it and check every field.

## Facts first

Use only facts the owner gave or that come from cited memory (`{{A01}} memory search QUERY`). Never invent names, positions, passport or company details, amounts, dates or legal article numbers. Mark each missing value as `[____]` and list the gaps for the owner at the end. Do not present the text as legal advice; for contracts or court documents, recommend a lawyer's review.

## Layout

- Times New Roman 14 pt (12 pt for tables), 1.0–1.15 line spacing, margins 30 mm left and 20 mm on the other sides, A4.
- Top right: addressee ("Kimga" — position, organisation, full name in the dative: "...ga").
- Top right below it: sender ("Kimdan" — position, full name in the ablative: "...dan"), address and phone when given.
- Centered title in capitals: ARIZA, XIZMAT XATI, ISHONCHNOMA and so on.
- Body: polite and concise third-person request or statement; one idea per paragraph; amounts in digits and in words ("1 500 000 (bir million besh yuz ming) so'm").
- Bottom: date in `DD.MM.YYYY` form, signature line and full name. Buyruq and dalolatnoma get a number and city line; dalolatnoma lists members of the commission and their signatures.
- For organisation letters add the letterhead block (name, address, STIR/INN) only if the owner provides it.

Write in Uzbek Latin script unless the owner asks for Cyrillic; for Cyrillic convert with the uz-lotin-kirill skill rules. Keep proper names exactly as given.

Report the file path, the document type and the list of `[____]` fields still to fill.
