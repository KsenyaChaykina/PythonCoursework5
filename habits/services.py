import requests
from django.conf import settings


def send_telegram_message(chat_id: str, text: str) -> None:
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN не задан")

    url = f"https://telegram.org{token}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": chat_id, "text": text},
        timeout=10,
    )
    response.raise_for_status()
