"""
Проверка email-адресов: MX-записи домена и SMTP Handshake (без отправки письма).
"""
from __future__ import annotations

import argparse
import re
import socket
import smtplib

try:
    import dns.resolver
except ImportError:
    print("Установите dnspython: pip install dnspython")
    exit(1)

TIMEOUT = 10


def get_mx_records(domain: str) -> tuple[str, list | None]:
    """
    Возвращает (статус, список MX) или (статус, None).
    Статусы: "ok", "domain_absent", "no_mx"
    """
    try:
        answers = dns.resolver.resolve(domain, "MX")
        mx_list = sorted(
            [(r.preference, str(r.exchange).rstrip(".")) for r in answers],
            key=lambda x: x[0],
        )
        if not mx_list:
            return "no_mx", None
        return "ok", mx_list
    except dns.resolver.NXDOMAIN:
        return "domain_absent", None
    except (dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.DNSException):
        return "no_mx", None
    except Exception:
        return "no_mx", None


def smtp_verify_user(email: str, mx_host: str) -> bool | None:
    """
    SMTP Handshake: проверка существования ящика без отправки письма.
    Возвращает True (принят), False (отклонён), None (ошибка соединения).
    """
    try:
        with smtplib.SMTP(mx_host, 25, timeout=TIMEOUT) as server:
            server.helo("localhost")
            server.mail("verify@localhost")
            code, _ = server.rcpt(email)
        if code in (250, 251):
            return True
        return False
    except (socket.timeout, OSError, smtplib.SMTPException):
        return None


def check_email(email: str) -> tuple[str, str]:
    """Проверяет один адрес. Возвращает (email, статус_строка)."""
    email = email.strip().lower()
    if not email or not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
        return email, "неверный формат (не учитывается)"

    domain = email.split("@", 1)[1]
    status, mx_records = get_mx_records(domain)

    if status == "domain_absent":
        return email, "домен отсутствует"
    if status == "no_mx" or not mx_records:
        return email, "MX-записи отсутствуют или некорректны"

    # Домен валиден (MX есть); проверяем ящик по SMTP
    mx_host = mx_records[0][1]
    user_ok = smtp_verify_user(email, mx_host)

    if user_ok is True:
        return email, "домен валиден (почтовый ящик существует)"
    if user_ok is False:
        return email, "домен валиден (почтовый ящик не найден)"
    return email, "домен валиден (SMTP недоступен или не ответил)"


def main():
    parser = argparse.ArgumentParser(
        description="Проверка email: MX-записи и SMTP Handshake без отправки письма."
    )
    parser.add_argument(
        "emails",
        nargs="*",
        help="Список email-адресов через пробел",
    )
    parser.add_argument(
        "-f",
        "--file",
        metavar="FILE",
        help="Файл с адресами (один на строку)",
    )
    args = parser.parse_args()

    emails = list(args.emails) if args.emails else []
    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                emails.extend(line.strip() for line in f if line.strip())
        except FileNotFoundError:
            print(f"Файл не найден: {args.file}")
            return 1
        except OSError as e:
            print(f"Ошибка чтения файла: {e}")
            return 1

    if not emails:
        parser.print_help()
        print("\nПример: python main.py user@gmail.com admin@example.com")
        print("        python main.py -f emails.txt")
        return 0

    for addr in emails:
        _, status = check_email(addr)
        print(f"{addr}\t{status}")

    return 0


if __name__ == "__main__":
    exit(main() or 0)
