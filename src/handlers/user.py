from context import BotContext
import requests

from data.users import _load_users, _save_users
from text_format import _send_with_formatting_fallback

from github_client import user_exists as github_user_exists


def handle_me(ctx: BotContext) -> None:
    if ctx.chat_type != "private":
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Команда доступна только в личных сообщениях с ботом.",
        )
        return

    fio = (ctx.args or "").strip()
    if not fio:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Usage: /me <ФИО>",
        )
        return

    users_data = _load_users(ctx.users_file)
    users = users_data.get("users")
    if not isinstance(users, dict):
        users = {}
        users_data["users"] = users

    user_key = str(ctx.user_id)
    if user_key not in users:
        users[user_key] = {}
    users[user_key]["fio"] = fio
    users[user_key]["username"] = ctx.username

    try:
        _save_users(ctx.users_file, users_data)
    except Exception as e:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text=f"Не удалось сохранить данные: {type(e).__name__}: {e}",
        )
        return

    _send_with_formatting_fallback(
        tg=ctx.tg,
        chat_id=ctx.chat_id,
        message_thread_id=ctx.message_thread_id,
        text=(
            f"Готово. Сохранено ФИО: {fio}\nUsername: @{ctx.username}"
            if ctx.username
            else f"Готово. Сохранено ФИО: {fio}"
        ),
    )


def handle_github(ctx: BotContext) -> None:
    if ctx.chat_type != "private":
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Команда доступна только в личных сообщениях с ботом.",
        )
        return

    github_nick = (ctx.args or "").strip().lstrip("@")
    users_data = _load_users(ctx.users_file)
    users = users_data.get("users")
    if not isinstance(users, dict):
        users = {}
        users_data["users"] = users

    user_key = str(ctx.user_id)
    if user_key not in users:
        users[user_key] = {}

    if not github_nick:
        linked = str(users[user_key].get("github") or "").strip()
        if linked:
            _send_with_formatting_fallback(
                tg=ctx.tg,
                chat_id=ctx.chat_id,
                message_thread_id=ctx.message_thread_id,
                text=f"Привязанный GitHub: https://github.com/{linked}",
            )
        else:
            _send_with_formatting_fallback(
                tg=ctx.tg,
                chat_id=ctx.chat_id,
                message_thread_id=ctx.message_thread_id,
                text="GitHub не привязан. Используйте: /github <nickname>",
            )
        return

    if not github_user_exists(github_nick):
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text=f"Пользователь GitHub с ником '{github_nick}' не найден. Проверьте правильность написания.",
        )
        return

    users[user_key]["github"] = github_nick
    users[user_key]["github_changes"] = int(users[user_key].get("github_changes") or 0) + 1
    users[user_key]["fio"] = str(users[user_key].get("fio") or "").strip()
    users[user_key]["username"] = str(users[user_key].get("username") or ctx.username).strip()

    try:
        _save_users(ctx.users_file, users_data)
    except Exception as e:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text=f"Не удалось сохранить данные: {type(e).__name__}: {e}",
        )
        return

    _send_with_formatting_fallback(
        tg=ctx.tg,
        chat_id=ctx.chat_id,
        message_thread_id=ctx.message_thread_id,
        text=f"Готово. GitHub привязан: https://github.com/{github_nick}",
    )


def handle_start(ctx: BotContext) -> None:
    """/start без аргументов — помощь; /start <hash> — привязка уведомлений по ссылке из welcome-репозитория."""
    link_hash = (ctx.args or "").strip()
    if not link_hash:
        from handlers.misc import handle_help

        handle_help(ctx)
        return
    if ctx.chat_type != "private":
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Ссылку для уведомлений нужно открыть в личных сообщениях с ботом.",
        )
        return
    url = ctx.settings.get("telegram_bind_url")
    if not url:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Уведомления пока не настроены: напишите ассистенту курса.",
        )
        return
    try:
        resp = requests.post(url, json={"hash": link_hash, "chat_id": str(ctx.user_id)}, timeout=30)
    except requests.RequestException as e:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text=f"Не удалось привязать уведомления ({type(e).__name__}). Попробуйте позже.",
        )
        return
    if resp.status_code == 404:
        text = "Ссылка не опознана: откройте её заново из своего репозитория welcome."
    elif resp.status_code != 200:
        text = f"Не удалось привязать уведомления (код {resp.status_code}). Попробуйте позже."
    else:
        data = resp.json()
        fio = str(data.get("fio") or "").strip()
        nick = str(data.get("nick") or "").strip()
        text = "Готово: уведомления об оценках придут сюда."
        if fio or nick:
            text += f"\nСтудент: {fio or nick}"
    _send_with_formatting_fallback(
        tg=ctx.tg,
        chat_id=ctx.chat_id,
        message_thread_id=ctx.message_thread_id,
        text=text,
    )


def _fmt_score(value) -> str:
    if value is None:
        return "—"
    return f"{value:g}"


def format_grades(data: dict) -> str:
    """Ответ /grades: по домашке — итог и откуда он; внизу накоп (сумма закрытых домашек)."""
    lines: list[str] = []
    who = str(data.get("fio") or data.get("nick") or "").strip()
    if who:
        lines.append(f"{who}, ваши оценки:")
    else:
        lines.append("Ваши оценки:")
    for group, title in (("regular", None), ("bonus", "Бонусные домашки (в накоп не входят):")):
        items = data.get(group) or []
        if title:
            if not items:
                continue
            lines.append(title)
        for hw in items:
            name = str(hw.get("name") or "")
            if hw.get("grading") == "autograder":
                name += " ⚙"
            if hw.get("open"):
                lines.append(f"• {name}: ещё сдаётся")
                continue
            final = _fmt_score(hw.get("final"))
            if hw.get("grading") == "autograder":
                lines.append(f"• {name}: {final} (автогрейдер)")
            elif hw.get("defence") is not None:
                lines.append(f"• {name}: {final} (защита, автогрейдер на дедлайне {_fmt_score(hw.get('admission'))})")
            elif hw.get("admission") is not None:
                lines.append(f"• {name}: {final} (защиты не было)")
            else:
                lines.append(f"• {name}: {final} (нет допуска до дедлайна)")
    total = data.get("total")
    if total is not None:
        lines.append(f"Накоп: {_fmt_score(total)}")
    return "\n".join(lines)


def handle_grades(ctx: BotContext) -> None:
    """/grades — оценки и накоп студента, привязанного к чату (через /start <hash>)."""
    if ctx.chat_type != "private":
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Оценки показываются только в личных сообщениях с ботом.",
        )
        return
    url = ctx.settings.get("telegram_grades_url")
    if not url:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text="Оценки пока не настроены: напишите ассистенту курса.",
        )
        return
    try:
        resp = requests.post(url, json={"chat_id": str(ctx.user_id)}, timeout=60)
    except requests.RequestException as e:
        _send_with_formatting_fallback(
            tg=ctx.tg,
            chat_id=ctx.chat_id,
            message_thread_id=ctx.message_thread_id,
            text=f"Не удалось получить оценки ({type(e).__name__}). Попробуйте позже.",
        )
        return
    if resp.status_code == 404:
        text = "Вы ещё не привязаны к оценкам: откройте ссылкой из своего репозитория welcome."
    elif resp.status_code != 200:
        text = f"Не удалось получить оценки (код {resp.status_code}). Попробуйте позже."
    else:
        text = format_grades(resp.json())
    _send_with_formatting_fallback(
        tg=ctx.tg,
        chat_id=ctx.chat_id,
        message_thread_id=ctx.message_thread_id,
        text=text,
    )
