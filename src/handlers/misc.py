from context import BotContext
from text_format import _send_with_formatting_fallback


def handle_help(ctx: BotContext) -> None:
    lines = [
        "Доступные команды:",
        "- /help",
        "- /start <hash> — привязать уведомления об оценках (ссылка из репозитория welcome)",
        "- /grades — ваши оценки и накоп",
        "- /qa <вопрос> - задать организационный попрос по курсу (в контексте README курса)",
        "- /get_chat_id",
        "- /me <ФИО>",
        "- /github [nickname] — привязать или показать GitHub",
        "- /invit — проверить репозитории ДЗ",
        "- /quiz",
        "- /skip",
        "- /quiz_stat",
        "- /exam_3 — регистрация на экзамен третьего модуля",
        "- /exam_3_cancel — отмена регистрации на экзамен третьего модуля",
        "- /exam_4 — регистрация на экзамен четвертого модуля",
        "- /exam_4_cancel — отмена регистрации на экзамен четвертого модуля",
        "- /agent_api_key — получить персональный API ключ (только для студентов курса, в личных сообщениях)",
    ]
    if ctx.is_admin:
        lines.append("- /add_admin <user_id>")
        lines.append("- /course_chat <chat_id>")
        lines.append("- /course_members")
        lines.append("- /quiz_create <quiz_id>")
        lines.append("- /quiz_edit <quiz_id> — перезапросить вопрос и ответ существующего квиза")
        lines.append("- /quiz_list")
        lines.append("- /quiz_delete <quiz_id>")
        lines.append("- /quiz_ask <quiz_id>")
        lines.append("- /quiz_admin_stat")
        lines.append("- /tokens_stat")
        lines.append("- /set_backup_chat_id <chat_id>")
        lines.append("- /backup")
        lines.append("- /hw_pin — список ДЗ со ссылками на приглашения в Classroom")
        lines.append("- /hw_invite <hw-slug> <github_classrooms_invite_link>")
        lines.append("- /teach — последний семинар (Colab) и последняя лекция")
        lines.append("- /exam_3_stat — статистика регистраций на экзамен 3 модуля")
        lines.append("- /exam_4_stat — статистика регистраций на экзамен 4 модуля")
        lines.append("- /ghtotg <github_nick> — найти telegram-ник участника экзамена по нику на GitHub")
        lines.append("- /upload_exam_grades — загрузить оценки за экзамен CSV-файлом (ФИО, Сумма баллов за экзамены) в подписи к файлу")
    _send_with_formatting_fallback(
        tg=ctx.tg,
        chat_id=ctx.chat_id,
        message_thread_id=ctx.message_thread_id,
        text="\n".join(lines),
    )


def handle_get_chat_id(ctx: BotContext) -> None:
    _send_with_formatting_fallback(
        tg=ctx.tg,
        chat_id=ctx.chat_id,
        message_thread_id=ctx.message_thread_id,
        text=(f"chat_id: {ctx.chat_id}\nmessage_thread_id: {ctx.message_thread_id}\n"),
    )
