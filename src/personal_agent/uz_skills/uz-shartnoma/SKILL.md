---
name: uz-shartnoma
description: Draft an Uzbek business contract (xizmat ko'rsatish, oldi-sotdi, ijara, pudrat) as Word with standard sections and blanks for unknown terms. A draft for review, not legal advice.
---

# Shartnoma loyihasi (contract draft)

Use when the owner asks for a contract draft: xizmat ko'rsatish, oldi-sotdi (yetkazib berish), ijara, pudrat or a similar agreement between businesses or individuals. Build a DOCX with python-docx following the a01-office skill.

## Rules

- Take parties, prices, dates and terms only from the owner or cited memory (`{{A01}} memory search QUERY`). Mark every unknown as `[____]`, including penalty rates and deadlines; never choose them for the owner.
- Never invent or cite law article numbers. Refer to "O'zbekiston Respublikasi qonunchiligi" in general unless the owner gives a specific article.
- Say clearly that this is a draft and recommend a lawyer's review before signing. A01 never signs or sends the contract.

## Sections

1. Title, number, city and date.
2. Tomonlar: full name, represented by (position, name), acting on the basis of (ustav, ishonchnoma); for individuals, passport details only if the owner gives them.
3. Shartnoma predmeti — what exactly is delivered, done or rented.
4. Narx va to'lov tartibi — amount in digits and words, VAT included or not, advance, payment term, account.
5. Muddatlar — start, delivery or completion dates, acceptance (dalolatnoma).
6. Tomonlarning huquq va majburiyatlari.
7. Javobgarlik — penalty for delay `[____]%` per day, cap `[____]%`.
8. Fors-major.
9. Nizolarni hal etish — negotiation first, then the court the owner names.
10. Amal qilish muddati, o'zgartirish va bekor qilish.
11. Yakuniy qoidalar — number of copies, language.
12. Rekvizitlar va imzolar for both parties (name, STIR, address, bank, account, MFO, signature, seal).

Times New Roman 12 pt, numbered clauses (1.1, 1.2 …). Latin script by default; add a Russian or Cyrillic version only on request.

Report the file path and the list of `[____]` terms the owner must decide.
