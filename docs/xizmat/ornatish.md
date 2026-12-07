# Firmaga A01 o'rnatish tartibi

Bu yo'riqnoma A01'ni firmaga "AI xodim" sifatida o'rnatadigan odam uchun. Firma qaysi variantni xohlasa, shuni tanlang. AI obunasini (ChatGPT yoki Claude) **firmaning o'zi** oladi va o'z hisobi bilan ulaydi.

## Ikki variant

| | Firmaning kompyuterida | Serverda |
|---|---|---|
| Qachon | Rahbar bitta kompyuterda ishlaydi, ma'lumot firmada qolishi kerak | Agent 24/7 Telegram orqali ishlashi kerak |
| Ishlaydi | Kompyuter yoqiq bo'lganda | Doim |
| Boshqaruv | A01 oynasi va Telegram | Faqat Telegram |
| Xarajat | Yo'q | Server ijarasi (firma yoki siz to'laysiz, shartnomada yozing) |

## O'rnatishdan oldin firmadan so'rang

- [ ] AI obunasi: ChatGPT Plus/Pro yoki Claude (firma nomiga, firmaning kartasidan)
- [ ] Rahbarning Telegram akkaunti yoki yangi bot (BotFather)
- [ ] Kompyuter: Windows 10/11 yoki macOS 14+, kamida 8 GB xotira va 10 GB bo'sh joy
- [ ] Hujjatlar va bank ko'chirmalari tushadigan papka
- [ ] Imzolangan xizmat shartnomasi (`xizmat-shartnomasi.md`)

## A. Firmaning kompyuteriga

1. O'rnatuvchini o'z nusxangizdan quring. Windows: [NSIS](https://nsis.sourceforge.io) o'rnating, keyin PowerShell'da `$env:NSIS_COMPILER="C:\Program Files (x86)\NSIS\makensis.exe"; .venv\Scripts\python.exe scripts\build_desktop.py`. Natija `dist/` papkasida: `A01-Setup.exe` (Windows) va `A01-macOS.zip`. Fayl SHA256 qiymatini yozib qo'ying va firmaga bering.
2. O'rnating va **Sozlashni boshlash** tugmasini bosing.
3. **AI hisobi**: rahbarning o'zi ChatGPT yoki Claude hisobiga kiradi. Parolni siz kiritmang.
4. **Telegram**: rahbar o'z akkaunti yoki botini ulaydi, kodni o'zi kiritadi.
5. Rahbar A01 ga shunday yozadi: `Firmamni sozla`. Agent `uz-firma-yordamchi` skilli bo'yicha firma haqida so'raydi, profilni saqlaydi va kunlik ishlarni taklif qiladi.
6. Hujjatlar papkasini ko'rsating: `D:\Hujjatlar papkasini kuzatib bor`.
7. **Topshirish**: rahbar bilan birga 3 ta haqiqiy vazifa bajaring (masalan brifing, hisob-faktura, savol). `mijoz-qollanmasi.md` ni bering.

## B. Serverga (Docker)

Har bir firma uchun **alohida papka va alohida loyiha nomi** ishlating. Shunda ularning ma'lumotlari aralashmaydi.

```sh
git clone https://github.com/sanjarbekduserov-bot/A01.git a01-FIRMA
cd a01-FIRMA
cp .env.example .env   # faqat shu firmaning sozlamalari
docker compose -p a01-FIRMA -f docker-compose.prod.yml run --rm agent setup --terminal
docker compose -p a01-FIRMA -f docker-compose.prod.yml up -d
docker compose -p a01-FIRMA -f docker-compose.prod.yml ps
```

- `setup --terminal` paytida AI hisobi va Telegram kodini **rahbar o'zi** kiritadi (ekran ulashish yoki yonida turib).
- Konteyner tashqariga port ochmaydi; agent bilan faqat Telegram orqali gaplashiladi.
- Zaxira nusxa (har hafta): `docker compose -p a01-FIRMA -f docker-compose.prod.yml exec agent /app/.venv/bin/hpa backup /home/agent/.hpa/zaxira.zip`, keyin `docker compose -p a01-FIRMA -f docker-compose.prod.yml cp agent:/home/agent/.hpa/zaxira.zip ./zaxira-FIRMA.zip`.
- Bir serverda bir nechta firma bo'lsa, har biriga 2 GB xotira hisoblang (`docker-compose.prod.yml` dagi chegara).

## Xavfsizlik qoidalari

- Firmaning parollari, ERI kaliti, bank logini va karta ma'lumotini hech qachon so'ramang va saqlamang.
- Agent faqat qoralama tayyorlaydi: imzolash, topshirish va to'lovni firma qiladi.
- Firma ma'lumotlarini boshqa firma bilan bitta o'rnatishda saqlamang.
- Xizmat tugasa: zaxira nusxani firmaga bering, server variantida konteyner va volume'larni o'chiring (`docker compose -p a01-FIRMA -f docker-compose.prod.yml down -v`), buni yozma tasdiqlang.
