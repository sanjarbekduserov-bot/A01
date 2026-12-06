---
name: uz-savdo-hisoboti
description: Turn a sales Excel or CSV export into an Uzbek daily, weekly or monthly sales report with totals, top products, period comparison and charts in Excel.
---

# Savdo hisoboti (sales report)

Use when the owner shares a sales export (Excel, CSV, 1C, Uzum, POS) and asks for "savdo hisoboti", "kunlik savdo", "eng ko'p sotilgan" or a comparison between periods. Work with pandas and openpyxl following the a01-office skill; never edit the owner's original file.

## Read the data first

- Show the detected columns (date, product, quantity, price, amount, branch, manager, payment type) and ask only when a needed column is ambiguous.
- Report data problems before totals: empty rows, duplicates, returns (negative amounts), mixed currencies, dates outside the period. Do not silently drop rows; say how many and why.
- Use the amounts in the file; never invent missing prices or fill gaps.

## Report

1. Davr and the period it is compared with (previous day, week or month of the same length).
2. Asosiy ko'rsatkichlar: jami savdo, buyurtmalar soni, o'rtacha chek, qaytarishlar, change in % against the previous period.
3. Top 10 products by amount and by quantity; the 5 that fell the most.
4. By branch, manager or payment type when those columns exist.
5. 3 short conclusions in plain Uzbek, each backed by a number from the tables.

Deliver an XLSX with sheets Xulosa, Kunlar, Mahsulotlar and Ma'lumot (the cleaned data), formulas instead of pasted values where practical, a line chart of daily sales and a bar chart of top products. Format money with thousands spaces and "so'm". Reopen the file and check that the summary totals equal the data totals.

Post the summary in chat; send the file to Telegram only when the owner asks.
