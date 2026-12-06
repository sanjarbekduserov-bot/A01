---
name: uz-telegram-post
description: Write Uzbek posts for the owner's Telegram channel or group (news, offer, announcement, sale) with a hook, body and call to action; publish only after the owner approves the final text.
---

# Telegram kanal posti (channel post)

Use when the owner asks for a post, announcement or advert for a Telegram channel or group ("kanalga post", "e'lon yoz", "aksiya posti").

## Before writing

- Know the channel: its topic, audience and tone. Read the last posts for style only when the owner names the channel: `{{A01}} telegram chats --query NAME`, then `{{A01}} telegram history --chat ID --limit 20`.
- Use only facts the owner gave: prices, dates, addresses, phone numbers, links, discount terms. Mark anything missing as `[____]`; never invent a price, deadline or promise.
- Do not add claims the owner did not make, even plausible ones: assortment ("erkaklar, ayollar va bolalar uchun"), stock or sizes, quality, delivery, guarantees, "eng arzon". Persuade with the given facts and wording, not new ones.

## Post shape

1. First line: a short hook that says the main point (it shows in the chat preview).
2. Body: 2–4 short paragraphs or a list; one idea per line; 1–3 fitting emoji at most.
3. Call to action: what to do and how (button text, phone, @username or link).
4. 2–4 hashtags in Uzbek Latin only if the channel uses them.

Latin script by default; write a Cyrillic or Russian version only on request (for Cyrillic use the uz-lotin-kirill rules). Keep text under 4096 characters, or under 1024 when it is a photo or video caption. Offer two variants when the owner did not fix the tone.

## Publishing

Show the final text and the target channel and wait for an explicit "ha / yubor". Only then send it, and only to that channel:

```text
{{A01}} telegram send --chat CHANNEL --text-file post.txt
{{A01}} telegram send-file --chat CHANNEL --path IMAGE --text-file caption.txt
```

The owner's account must be an admin of the channel. For a later time, use `{{A01}} telegram schedule --kind message --at ISO_DATETIME_WITH_TIMEZONE --text-file post.txt` after the owner confirms the time. Report the channel and message time after sending.
