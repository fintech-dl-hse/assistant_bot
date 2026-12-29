import logging
import time
from typing import Any, Callable, Dict

import requests

from config import _load_settings

POLL_SECONDS = 20


def deliver_once(tg, settings: Dict[str, Any]) -> int:
    """Забрать очередь уведомлений из облака, доставить, отметить. Возвращает число отправленных."""
    queue_url = settings.get("telegram_queue_url")
    ack_url = settings.get("telegram_ack_url")
    if not queue_url or not ack_url:
        return 0
    resp = requests.get(queue_url, timeout=30)
    resp.raise_for_status()
    sent, failed = [], []
    for item in resp.json().get("items") or []:
        key = {"nick": item.get("nick"), "id": item.get("id")}
        try:
            r = tg.send_message(chat_id=int(item["chat_id"]), message=str(item["text"]), parse_mode=None)
        except (requests.RequestException, KeyError, TypeError, ValueError):
            failed.append(key)
            continue
        (sent if 200 <= r.status_code < 300 else failed).append(key)
    if sent or failed:
        requests.post(ack_url, json={"sent": sent, "failed": failed}, timeout=30).raise_for_status()
    return len(sent)


def run_forever(tg, config_path: str, sleep: Callable[[float], None] = time.sleep) -> None:
    """Фоновый поток: облако складывает уведомления в очередь (в Telegram из Yandex Cloud хода
    нет), бот опрашивает её и отправляет своим токеном. Настройки читаются заново каждый цикл."""
    logger = logging.getLogger(__name__)
    while True:
        try:
            settings = _load_settings(config_path)
            if settings.get("telegram_queue_url"):
                sent = deliver_once(tg, settings)
                if sent:
                    logger.info("notifications: delivered %d", sent)
        except requests.RequestException as e:
            logger.warning("notifications: %s", e)
        except Exception:
            logger.exception("notifications: unexpected error")
        sleep(POLL_SECONDS)
