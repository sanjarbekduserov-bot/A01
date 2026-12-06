---
name: uz-lotin-kirill
description: Convert Uzbek text or documents between Latin and Cyrillic script with the official correspondence rules, keeping names, numbers and formatting.
---

# Lotin ↔ Kirill (Uzbek transliteration)

Use when the owner asks to convert Uzbek text, a DOCX, XLSX or PPTX between Latin and Cyrillic. Convert with a script, not by retyping: for files, edit text runs in place with the a01-office libraries so formatting survives, and write a new copy.

## Cyrillic → Latin

| Kirill | Lotin | Kirill | Lotin |
| --- | --- | --- | --- |
| ш | sh | ч | ch |
| ғ | gʻ | ў | oʻ |
| қ | q | ҳ | h |
| нг | ng | ё | yo |
| ю | yu | я | ya |
| ц | s (word start, after consonant), ts (after vowel) | ъ | ʼ (tutuq belgisi) |
| е | ye at word start and after a vowel, e elsewhere | э | e |
| ь | dropped | щ | sh |

Use the modifier letters `oʻ`, `gʻ` (U+02BB) and `ʼ` (U+02BC) unless the owner asks for the plain apostrophe `'`. Keep capitals: Ш→Sh, but ШАҲАР→SHAHAR.

## Latin → Cyrillic

Read digraphs first: `sh`→ш, `ch`→ч, `oʻ/o'`→ў, `gʻ/g'`→ғ, `ng` stays нг, `yo`→ё, `yu`→ю, `ya`→я, `ye`→е; `e` at word start → э, otherwise е; `ʼ`/`'` after a vowel → ъ. Watch for `s+h` across morpheme borders (e.g. "Isʼhoq" → Исҳоқ): when the source uses `ʼ` between `s` and `h`, do not form ш.

## Keep unchanged

Proper names in another language, Russian words and loanwords spelled with ц, щ, ь in Russian form (ask if unsure), URLs, e-mails, code, numbers, units and Latin abbreviations (STIR, INN, PDF).

Sample the result for the tricky cases above and list any words you were unsure about.
