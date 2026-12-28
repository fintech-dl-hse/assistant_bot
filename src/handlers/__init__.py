import difflib
import logging
import threading
import time
from typing import Callable

from context import BotContext
from text_format import _send_with_formatting_fallback
from data.quiz import _QUIZ_WIZARD_STATE

from handlers.admin import (
    handle_add_admin,
    handle_backup,
    handle_course_chat,
    handle_course_members,
    handle_ghtotg,
    handle_set_backup_chat_id,
    handle_tokens_stat,
)
from handlers.agent_api_key import handle_agent_api_key
from handlers.homework import handle_hw_invite, handle_hw_pin, handle_invit
from handlers.misc import handle_get_chat_id, handle_help
from handlers.qa import handle_qa
from handlers.quiz import (
    handle_quiz,
    handle_quiz_admin_stat,
    handle_quiz_answer,
    handle_quiz_ask,
    handle_quiz_create,
    handle_quiz_edit,
    handle_quiz_delete,
    handle_quiz_list,
    handle_quiz_stat,
    handle_quiz_wizard,
    handle_skip,
)
from handlers.exam import (
    handle_exam_3,
    handle_exam_3_cancel,
    handle_exam_3_stat,
    handle_exam_4,
    handle_exam_4_cancel,
    handle_exam_4_stat,
)
from handlers.exam_grades import handle_upload_exam_grades
from handlers.teach import handle_teach
from handlers.user import handle_github, handle_grades, handle_me, handle_start

COMMAND_HANDLERS: dict[str, Callable[[BotContext], None]] = {
    "/start": handle_start,
    "/help": handle_help,
    "/get_chat_id": handle_get_chat_id,
    "/qa": handle_qa,
    "/me": handle_me,
    "/github": handle_github,
    "/grades": handle_grades,
    "/invit": handle_invit,
    "/hw_pin": handle_hw_pin,
    "/hw_invite": handle_hw_invite,
    "/teach": handle_teach,
    "/quiz": handle_quiz,
    "/qiuz": handle_quiz,
    "/skip": handle_skip,
    "/quiz_stat": handle_quiz_stat,
    "/quiz_ask": handle_quiz_ask,
    "/quiz_create": handle_quiz_create,
    "/quiz_edit": handle_quiz_edit,
    "/quiz_list": handle_quiz_list,
    "/quiz_delete": handle_quiz_delete,
    "/quiz_admin_stat": handle_quiz_admin_stat,
    "/add_admin": handle_add_admin,
    "/course_chat": handle_course_chat,
    "/course_members": handle_course_members,
    "/tokens_stat": handle_tokens_stat,
    "/set_backup_chat_id": handle_set_backup_chat_id,
    "/backup": handle_backup,
    "/exam_3": handle_exam_3,
    "/exam_3_cancel": handle_exam_3_cancel,
    "/exam_3_stat": handle_exam_3_stat,
    "/exam_4": handle_exam_4,
    "/exam_4_cancel": handle_exam_4_cancel,
    "/exam_4_stat": handle_exam_4_stat,
    "/ghtotg": handle_ghtotg,
    "/agent_api_key": handle_agent_api_key,
    "/upload_exam_grades": handle_upload_exam_grades,
}


def dispatch(ctx: BotContext) -> None:
    # 1. Quiz wizard (non-command, admin, private)
    if ctx.cmd == "" and ctx.chat_type == "private" and ctx.is_admin and ctx.user_id in _QUIZ_WIZARD_STATE:
        handle_quiz_wizard(ctx)
        return

    # 2. Quiz answer (non-command, private)
    if ctx.cmd == "" and ctx.chat_type == "private":
        handle_quiz_answer(ctx)
        return

    # 3. Lookup in COMMAND_HANDLERS dict
    handler = COMMAND_HANDLERS.get(ctx.cmd)
    if handler is None:
        if ctx.cmd and ctx.chat_type == "private":
            matches = difflib.get_close_matches(ctx.cmd, COMMAND_HANDLERS.keys(), n=1, cutoff=0.5)
            if matches:
                msg = f"Команда {ctx.cmd} не найдена. Возможно, вы имели в виду {matches[0]}?"
            else:
                msg = f"Команда {ctx.cmd} не найдена. Используйте /help для просмотра доступных команд."
            _send_with_formatting_fallback(
                tg=ctx.tg,
                chat_id=ctx.chat_id,
                message_thread_id=ctx.message_thread_id,
                text=msg,
            )
        return

    _log = logging.getLogger(__name__)

    # Fire the "👀" reaction without blocking: setMessageReaction can take many
    # seconds (Telegram throttles reactions), and on a single-threaded bot a
    # synchronous call here delays the actual reply and every queued update.
    def _react() -> None:
        try:
            ctx.tg.send_message_reaction(
                chat_id=ctx.chat_id, message_id=ctx.message_id, reaction_emoji="👀"
            )
        except Exception:
            _log.debug("Failed to set reaction", exc_info=True)

    threading.Thread(target=_react, daemon=True).start()

    handler_start = time.perf_counter()
    try:
        handler(ctx)
    finally:
        handler_elapsed = time.perf_counter() - handler_start
        _log.info(
            "dispatch cmd=%s req=%s | handler=%.3fs",
            ctx.cmd,
            ctx.request_id,
            handler_elapsed,
        )
