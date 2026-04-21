---
name: yandex-mail
slug: yandex-mail
version: 1.0.0
description: "Work with Yandex Mail over IMAP and SMTP using a bundled Python CLI. Use when the task is about reading, listing, searching, or sending mail through a Yandex mailbox, especially when OpenClaw needs a local script for inbox automation, mailbox inspection, or message delivery."
metadata: {"clawdbot":{"emoji":"✉️","os":["win32","linux","darwin"]}}
---

# yandex-mail

Use the bundled Python script for Yandex Mail operations over IMAP and SMTP.

## Requirements

- Use Python 3.
- Use a Yandex mailbox login, usually the full email address.
- Prefer an app password instead of the main account password.
- Set credentials before running commands:

```powershell
$env:YANDEX_EMAIL="you@yandex.ru"
$env:YANDEX_APP_PASSWORD="app-password"
```

The script also accepts `YANDEX_PASSWORD`. `YANDEX_APP_PASSWORD` takes priority.

## Default servers

- IMAP: `imap.yandex.ru:993`
- SMTP: `smtp.yandex.ru:465`

Override with:

```powershell
$env:YANDEX_IMAP_HOST="imap.yandex.ru"
$env:YANDEX_IMAP_PORT="993"
$env:YANDEX_SMTP_HOST="smtp.yandex.ru"
$env:YANDEX_SMTP_PORT="465"
```

## Commands

List mailboxes:

```powershell
python .\scripts\yandex_mail.py folders
```

List latest messages:

```powershell
python .\scripts\yandex_mail.py list --folder INBOX --limit 10
python .\scripts\yandex_mail.py list --folder INBOX --limit 10 --unseen
```

Search messages:

```powershell
python .\scripts\yandex_mail.py search --folder INBOX --from-address billing@example.com
python .\scripts\yandex_mail.py search --folder INBOX --subject invoice --unseen
python .\scripts\yandex_mail.py search --folder INBOX --criterion "TEXT \"contract\""
```

Read one message by UID:

```powershell
python .\scripts\yandex_mail.py read --folder INBOX --uid 12345
```

Send a message:

```powershell
python .\scripts\yandex_mail.py send --to user@example.com --subject "Hello" --text "Test message"
```

Send with files:

```powershell
python .\scripts\yandex_mail.py send --to user@example.com --subject "Report" --text "Attached." --attach .\report.pdf
```

## Programmatic Wrapper

The skill also includes `index.js`, which runs the bundled Python CLI.

Preferred input shapes:

```json
{
  "command": "list",
  "options": {
    "folder": "INBOX",
    "limit": 10,
    "unseen": true
  }
}
```

Or pass raw CLI arguments:

```json
{
  "args": ["list", "--folder", "INBOX", "--limit", "10"]
}
```

For sending mail:

```json
{
  "command": "send",
  "options": {
    "to": ["user@example.com"],
    "subject": "Hello",
    "text": "Test message"
  }
}
```

## Operating Rules

- Confirm before sending email unless the user already clearly asked to send it.
- Prefer `list` or `search` before `read` when the exact UID is not known.
- Keep the default folder as `INBOX` unless the user specifies another mailbox.
- For searches, use explicit filters first (`--from-address`, `--subject`, `--unseen`) and only then a raw IMAP `--criterion`.
- Do not print secrets into logs or messages.

## Notes

- The script uses only Python standard library modules.
- If authentication fails, verify IMAP/SMTP access and the app password in the Yandex account settings.
