---
name: uz-disk-tozalash
description: Free space on the owner's C: drive by removing temp files, browser and package caches, crash dumps and the Recycle Bin, only after the owner approves the list. Never deletes documents, programs or Downloads.
---

# C diskni tozalash (disk cleanup)

Use when the owner asks to clean the C: drive, free space, or delete junk ("C diskni tozala", "joy yo'q", "keraksiz fayllarni o'chir").

## Rules

- Delete only through `{{A01}} disk clean`. It touches fixed junk folders and skips files changed in the last 24 hours. Never delete files with shell commands, `del`, `rm`, `Remove-Item` or a script, even when asked to "clean everything".
- Never delete or move documents, photos, Desktop, Downloads, program folders, Windows system folders, `pagefile.sys`, `hiberfil.sys` or restore points. For Downloads only list large old files; the owner deletes them himself.
- Nothing is deleted without an explicit "ha / o'chir" from the owner for that exact list in this conversation.

## Steps

1. Run `{{A01}} disk scan`. It deletes nothing.
2. Show the owner, in simple Uzbek, a table: category, files, size in MB or GB; the free space now; and the large old Downloads files (path, size). Category names:
   - `user-temp` — vaqtinchalik fayllar
   - `windows-temp` — Windows vaqtinchalik fayllari (needs administrator; some may be skipped)
   - `crash-dumps` — dastur xato yozuvlari
   - `browser-cache` — brauzer keshi (sites may load a little slower once; logins and history stay)
   - `uv-cache` — Python paketlari keshi (re-downloaded when a program needs it again)
   - `npm-cache` — Node paketlari keshi (re-downloaded when needed)
   - `recycle-bin` — Korzina; emptying it is permanent, say so plainly
3. Ask which categories to clean. Recommend all except `recycle-bin` unless the owner already wants it emptied.
4. After the owner confirms, run one command with the approved categories:

```text
{{A01}} disk clean --category user-temp --category browser-cache
```

5. Report how much was freed per category and the new free space. Files in use or protected are skipped; say so if the freed amount is much smaller than the scan.
