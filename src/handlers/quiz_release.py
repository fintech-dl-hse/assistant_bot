"""Выдача домашки по квизу: тема решена — бот зовёт функцию выдачи и шлёт ссылку на репозиторий.

Тема — префикс id квиза до `_` (`01_activations` → `01`); тема решена, когда все видимые
квизы с этим префиксом отмечены верными. Связь темы с домашкой — `quiz_homeworks` в конфиге.
Функция (`gitlab-release-tf` в checkhw) идемпотентна: повторный вызов для уже выданного
репозитория просто возвращает ссылку.
"""

import logging
from typing import Any, Dict

import requests

from context import BotContext
from text_format import _send_with_formatting_fallback

RELEASE_TIMEOUT = 150  # функция создаёт проект в GitLab, execution_timeout у неё 120 с


def topic_of(quiz_id: str) -> str:
    return quiz_id.split("_", 1)[0].strip()


def topic_solved(quizzes, results, topic: str) -> bool:
    """Все видимые квизы темы решены (скрытые не считаются; тема без видимых квизов не решена)."""
    seen = False
    for q in quizzes:
        qid = str(q.get("id") or "").strip()
        if topic_of(qid) != topic or bool((q or {}).get("hidden")):
            continue
        seen = True
        r = results.get(qid)
        if not (isinstance(r, dict) and r.get("correct")):
            return False
    return seen


def release_homework(ctx: BotContext, topic: str) -> None:
    """Попросить у облака репозиторий домашки темы и отправить ссылку студенту."""
    logger = logging.getLogger(__name__)
    hw = (ctx.settings.get("quiz_homeworks") or {}).get(topic)
    url = ctx.settings.get("telegram_release_url")
    key = ctx.settings.get("telegram_release_key")
    if not hw or not url or not key:
        return
    try:
        resp = requests.post(url, json={"chat_id": str(ctx.chat_id), "hw": hw},
                             headers={"X-Release-Key": key}, timeout=RELEASE_TIMEOUT)
    except requests.RequestException as e:
        logger.warning("release %s: %s", hw, e)
        text = None
    else:
        if resp.status_code == 200:
            body = resp.json()
            text = (f"Тема решена — домашка выдана: {body['url']}" if body.get("created")
                    else f"Тема решена. Ваш репозиторий домашки: {body['url']}")
        elif resp.status_code == 404:
            text = (f"Тема решена, но домашку выдать не удалось: {resp.json().get('error')}. "
                    "Напишите преподавателю.")
        else:
            logger.warning("release %s: HTTP %s %s", hw, resp.status_code, resp.text[:200])
            text = None
    if text is None:
        text = "Тема решена, но выдать домашку сейчас не получилось. Напишите преподавателю."
    _send_with_formatting_fallback(tg=ctx.tg, chat_id=ctx.chat_id,
                                   message_thread_id=ctx.message_thread_id, text=text)


def release_if_topic_solved(ctx: BotContext, quizzes, results: Dict[str, Any], quiz_id: str) -> None:
    """После верного ответа: решена ли тема квиза целиком — тогда выдать домашку."""
    topic = topic_of(quiz_id)
    if topic not in (ctx.settings.get("quiz_homeworks") or {}):
        return
    if topic_solved(quizzes, results, topic):
        release_homework(ctx, topic)
