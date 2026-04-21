#!/usr/bin/env python3
"""Yandex Mail helper over IMAP/SMTP using Python standard library."""

from __future__ import annotations

import argparse
import email
import imaplib
import os
import smtplib
import ssl
import sys
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.utils import formatdate
from pathlib import Path
from typing import Iterable


def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    return value.strip() if isinstance(value, str) else value


def require_env(name: str) -> str:
    value = env(name)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def mailbox_login() -> tuple[str, str]:
    username = require_env("YANDEX_EMAIL")
    password = env("YANDEX_APP_PASSWORD") or env("YANDEX_PASSWORD")
    if not password:
        raise SystemExit(
            "Set YANDEX_APP_PASSWORD or YANDEX_PASSWORD before using this script."
        )
    return username, password


def imap_settings() -> tuple[str, int]:
    return env("YANDEX_IMAP_HOST", "imap.yandex.ru") or "imap.yandex.ru", int(
        env("YANDEX_IMAP_PORT", "993") or "993"
    )


def smtp_settings() -> tuple[str, int]:
    return env("YANDEX_SMTP_HOST", "smtp.yandex.ru") or "smtp.yandex.ru", int(
        env("YANDEX_SMTP_PORT", "465") or "465"
    )


def decode_mime(value: str | None) -> str:
    if not value:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def compact_body(message: email.message.Message, limit: int = 3000) -> str:
    parts: list[str] = []

    if message.is_multipart():
        for part in message.walk():
            if part.get_content_maintype() == "multipart":
                continue
            if part.get_content_disposition() == "attachment":
                continue
            if part.get_content_type() not in {"text/plain", "text/html"}:
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            text = payload.decode(charset, errors="replace")
            parts.append(text)
            if sum(len(item) for item in parts) >= limit:
                break
    else:
        payload = message.get_payload(decode=True)
        if payload is not None:
            charset = message.get_content_charset() or "utf-8"
            parts.append(payload.decode(charset, errors="replace"))

    text = "\n\n".join(parts).strip()
    return text[:limit]


def iter_attachments(message: email.message.Message) -> Iterable[tuple[str, int]]:
    for part in message.walk():
        if part.get_content_disposition() != "attachment":
            continue
        filename = decode_mime(part.get_filename()) or "attachment.bin"
        payload = part.get_payload(decode=True) or b""
        yield filename, len(payload)


class ImapClient:
    def __init__(self) -> None:
        self.username, self.password = mailbox_login()
        self.host, self.port = imap_settings()
        self.client: imaplib.IMAP4_SSL | None = None

    def __enter__(self) -> "ImapClient":
        self.client = imaplib.IMAP4_SSL(self.host, self.port)
        self.client.login(self.username, self.password)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.client is None:
            return
        try:
            self.client.logout()
        except Exception:
            pass

    def _select(self, folder: str) -> None:
        assert self.client is not None
        status, _ = self.client.select(f'"{folder}"', readonly=True)
        if status != "OK":
            raise SystemExit(f"Cannot open folder: {folder}")

    def folders(self) -> None:
        assert self.client is not None
        status, data = self.client.list()
        if status != "OK":
            raise SystemExit("Failed to list folders.")
        for line in data:
            if not line:
                continue
            print(line.decode("utf-8", errors="replace"))

    def _search(self, folder: str, criterion: str) -> list[str]:
        assert self.client is not None
        self._select(folder)
        status, data = self.client.uid("search", None, criterion)
        if status != "OK":
            raise SystemExit(f"Search failed for criterion: {criterion}")
        if not data or not data[0]:
            return []
        return data[0].decode().split()

    def list_messages(self, folder: str, limit: int, criterion: str) -> None:
        assert self.client is not None
        uids = self._search(folder, criterion)
        for uid in reversed(uids[-limit:]):
            status, data = self.client.uid(
                "fetch", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])"
            )
            if status != "OK" or not data or not isinstance(data[0], tuple):
                continue
            message = email.message_from_bytes(data[0][1])
            print(
                f"UID: {uid}\n"
                f"Date: {decode_mime(message.get('Date'))}\n"
                f"From: {decode_mime(message.get('From'))}\n"
                f"Subject: {decode_mime(message.get('Subject'))}\n"
            )

    def read_message(self, folder: str, uid: str) -> None:
        assert self.client is not None
        self._select(folder)
        status, data = self.client.uid("fetch", uid, "(RFC822)")
        if status != "OK" or not data or not isinstance(data[0], tuple):
            raise SystemExit(f"Message UID {uid} not found.")
        message = email.message_from_bytes(data[0][1])
        print(f"UID: {uid}")
        print(f"Date: {decode_mime(message.get('Date'))}")
        print(f"From: {decode_mime(message.get('From'))}")
        print(f"To: {decode_mime(message.get('To'))}")
        print(f"Cc: {decode_mime(message.get('Cc'))}")
        print(f"Subject: {decode_mime(message.get('Subject'))}")
        attachments = list(iter_attachments(message))
        if attachments:
            print("Attachments:")
            for filename, size in attachments:
                print(f"- {filename} ({size} bytes)")
        print("\nBody:\n")
        print(compact_body(message))


def build_search_criterion(args: argparse.Namespace) -> str:
    parts = ["ALL"]
    if args.unseen:
        parts.append("UNSEEN")
    if args.from_address:
        parts.extend(["FROM", f'"{args.from_address}"'])
    if args.subject:
        parts.extend(["SUBJECT", f'"{args.subject}"'])
    if args.criterion:
        return args.criterion
    return " ".join(parts)


def send_mail(args: argparse.Namespace) -> None:
    username, password = mailbox_login()
    host, port = smtp_settings()

    message = EmailMessage()
    message["From"] = args.from_addr or username
    message["To"] = ", ".join(args.to)
    if args.cc:
        message["Cc"] = ", ".join(args.cc)
    if args.reply_to:
        message["Reply-To"] = args.reply_to
    message["Subject"] = args.subject
    message["Date"] = formatdate(localtime=True)

    text_body = args.text or ""
    html_body = args.html

    if html_body and text_body:
        message.set_content(text_body)
        message.add_alternative(html_body, subtype="html")
    elif html_body:
        message.add_alternative(html_body, subtype="html")
    else:
        message.set_content(text_body)

    for attachment in args.attach:
        path = Path(attachment)
        if not path.is_file():
            raise SystemExit(f"Attachment not found: {path}")
        data = path.read_bytes()
        message.add_attachment(
            data,
            maintype="application",
            subtype="octet-stream",
            filename=path.name,
        )

    recipients = list(args.to) + list(args.cc or []) + list(args.bcc or [])
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=context) as server:
        server.login(username, password)
        server.send_message(message, from_addr=message["From"], to_addrs=recipients)

    print(
        f"Sent message to {', '.join(recipients)} via {host}:{port} "
        f"from {message['From']}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Work with Yandex Mail over IMAP/SMTP.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("folders", help="List IMAP folders.")

    list_parser = subparsers.add_parser("list", help="List latest messages.")
    list_parser.add_argument("--folder", default="INBOX")
    list_parser.add_argument("--limit", type=int, default=10)
    list_parser.add_argument("--criterion")
    list_parser.add_argument("--unseen", action="store_true")
    list_parser.add_argument("--from-address")
    list_parser.add_argument("--subject")

    search_parser = subparsers.add_parser("search", help="Search messages.")
    search_parser.add_argument("--folder", default="INBOX")
    search_parser.add_argument("--limit", type=int, default=20)
    search_parser.add_argument("--criterion")
    search_parser.add_argument("--unseen", action="store_true")
    search_parser.add_argument("--from-address")
    search_parser.add_argument("--subject")

    read_parser = subparsers.add_parser("read", help="Read one message by UID.")
    read_parser.add_argument("--folder", default="INBOX")
    read_parser.add_argument("--uid", required=True)

    send_parser = subparsers.add_parser("send", help="Send email through SMTP.")
    send_parser.add_argument("--to", nargs="+", required=True)
    send_parser.add_argument("--cc", nargs="*")
    send_parser.add_argument("--bcc", nargs="*")
    send_parser.add_argument("--from-addr")
    send_parser.add_argument("--reply-to")
    send_parser.add_argument("--subject", required=True)
    send_parser.add_argument("--text")
    send_parser.add_argument("--html")
    send_parser.add_argument("--attach", action="append", default=[])

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.command == "send":
            send_mail(args)
            return 0

        with ImapClient() as client:
            if args.command == "folders":
                client.folders()
                return 0
            if args.command == "list":
                client.list_messages(
                    folder=args.folder,
                    limit=args.limit,
                    criterion=build_search_criterion(args),
                )
                return 0
            if args.command == "search":
                client.list_messages(
                    folder=args.folder,
                    limit=args.limit,
                    criterion=build_search_criterion(args),
                )
                return 0
            if args.command == "read":
                client.read_message(folder=args.folder, uid=args.uid)
                return 0
    except imaplib.IMAP4.error as exc:
        print(f"IMAP error: {exc}", file=sys.stderr)
        return 1
    except smtplib.SMTPException as exc:
        print(f"SMTP error: {exc}", file=sys.stderr)
        return 1
    except ssl.SSLError as exc:
        print(f"TLS error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
