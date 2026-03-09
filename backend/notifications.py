"""Telegram notification helpers for price alerts."""
import logging
import os

import requests

logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")


def send_telegram_message(chat_id: str, text: str) -> bool:
    """Send a message to a Telegram chat. Returns True on success."""
    if not TELEGRAM_BOT_TOKEN:
        logger.debug("TELEGRAM_BOT_TOKEN not set; skipping notification for chat_id=%s", chat_id)
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            timeout=10,
        )
        resp.raise_for_status()
        return True
    except Exception as exc:
        logger.warning("Telegram notification failed for chat_id=%s: %s", chat_id, exc)
        return False


def send_price_alert(
    chat_id: str,
    product_name: str,
    platform: str,
    current_price: float,
    target_price: float,
) -> bool:
    """Send a price-drop alert to a Telegram chat."""
    text = (
        f"*Price Alert!*\n\n"
        f"*{product_name}*\n"
        f"Platform: {platform.title()}\n"
        f"Current price: Rs.{current_price:.0f}\n"
        f"Your target: Rs.{target_price:.0f}\n\n"
        f"Now is a great time to buy!"
    )
    return send_telegram_message(chat_id, text)
