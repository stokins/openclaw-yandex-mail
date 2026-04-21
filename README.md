# Yandex Mail Skill for OpenClaw

A powerful skill that enables your OpenClaw agent to manage Yandex Mail via IMAP and SMTP protocols.

## Features
- **Send Emails**: Support for plain text and attachments.
- **List Folders**: View all your mailboxes (INBOX, Sent, etc.).
- **Search**: Find specific emails (unseen, by subject, etc.).
- **Read**: Fetch full email content by UID.

## Setup
This skill requires Yandex environment variables to be set in your system:

1. **YANDEX_EMAIL**: Your full Yandex email address.
2. **YANDEX_APP_PASSWORD**: A special 16-character **App Password** (NOT your main password).

### How to get an App Password:
1. Go to [Yandex ID Security](https://id.yandex.ru/security/app-passwords).
2. Create a new password for "Mail".
3. Copy the 16-character code.

## Usage
Inside OpenClaw, you can trigger this skill using JSON input:
\\\json
{
  "command": "send",
  "options": {
    "to": ["example@mail.com"],
    "subject": "Hello from OpenClaw",
    "text": "This message was sent by an AI agent!"
  }
}
\\\

## Author
Developed for the OpenClaw community.
