"""
Отправка текста из .txt файла в приватный Telegram-чат через бота.
Конфигурация: переменные окружения или аргументы CLI.
"""

from __future__ import annotations

import argparse
import os
import sys

try:
    import requests
except ImportError:
    print("Установите requests: pip install requests")
    sys.exit(1)

# Базовый URL Telegram Bot API
TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}/{method}"


def get_config(
    token: str | None = None,
    chat_id: str | None = None,
) -> tuple[str, str]:
    """
    Собирает конфиг: сначала аргументы, затем переменные окружения.
    Возвращает (bot_token, chat_id).
    """
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return token, chat_id


def read_text_file(path: str) -> str:
    """Читает содержимое текстового файла. Кодировка UTF-8."""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Файл не найден: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def send_message(token: str, chat_id: str, text: str) -> bool:
    """
    Отправляет сообщение в чат через Bot API.
    Возвращает True при успехе, иначе False (и пишет ошибку в stderr).
    """
    if not token or not chat_id:
        print("Не заданы TELEGRAM_BOT_TOKEN и/или TELEGRAM_CHAT_ID.", file=sys.stderr)
        return False

    url = TELEGRAM_API_BASE.format(token=token, method="sendMessage")
    payload = {"chat_id": chat_id, "text": text}

    try:
        r = requests.post(url, json=payload, timeout=30)
        data = r.json()
    except requests.RequestException as e:
        print(f"Ошибка запроса: {e}", file=sys.stderr)
        return False

    if not data.get("ok"):
        msg = data.get("description", r.text)
        print(f"Telegram API: {msg}", file=sys.stderr)
        return False

    return True


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Отправить текст из .txt файла в выбранный Telegram-чат через бота."
    )
    parser.add_argument(
        "file",
        nargs="?",
        metavar="FILE.txt",
        help="Путь к текстовому файлу",
    )
    parser.add_argument(
        "-f", "--file",
        dest="file_alt",
        metavar="FILE.txt",
        help="Путь к файлу (альтернатива позиционному аргументу)",
    )
    parser.add_argument(
        "-t", "--token",
        help="Токен бота (иначе TELEGRAM_BOT_TOKEN)",
    )
    parser.add_argument(
        "-c", "--chat",
        help="ID чата (иначе TELEGRAM_CHAT_ID)",
    )
    args = parser.parse_args()

    file_path = args.file or args.file_alt
    if not file_path:
        parser.print_help()
        print("\nПример: python tg_send.py message.txt", file=sys.stderr)
        print("        TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python tg_send.py -f message.txt", file=sys.stderr)
        return 1

    token, chat_id = get_config(token=args.token, chat_id=args.chat)

    try:
        text = read_text_file(file_path)
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    except OSError as e:
        print(f"Ошибка чтения файла: {e}", file=sys.stderr)
        return 1

    if not text.strip():
        print("Файл пустой.", file=sys.stderr)
        return 1

    if send_message(token, chat_id, text):
        print("Сообщение отправлено.")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
