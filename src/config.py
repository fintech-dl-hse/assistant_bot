import argparse
import json
import logging
from pathlib import Path
from typing import Any, Dict

from statedir import state_path


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fintech DL HSE assistant Telegram bot")
    parser.add_argument(
        "--config",
        type=str,
        default=state_path("bot_config.json"),
        help="Path to JSON config file (default: bot_config.json in $ASSISTANT_BOT_STATE_DIR)",
    )
    parser.add_argument(
        "--pm-log-file",
        type=str,
        default=state_path("private_messages.jsonl"),
        help="Path to JSONL log file for private chats (default: private_messages.jsonl in $ASSISTANT_BOT_STATE_DIR)",
    )
    parser.add_argument(
        "--quizzes-file",
        type=str,
        default=state_path("quizzes.json"),
        help="Path to JSON file with quizzes (default: quizzes.json in $ASSISTANT_BOT_STATE_DIR)",
    )
    parser.add_argument(
        "--quiz-state-file",
        type=str,
        default=state_path("quiz_state.json"),
        help="Path to JSON file with per-user quiz state (default: quiz_state.json in $ASSISTANT_BOT_STATE_DIR)",
    )
    parser.add_argument(
        "--users-file",
        type=str,
        default=state_path("users.json"),
        help="Path to JSON file with user data (default: users.json in $ASSISTANT_BOT_STATE_DIR)",
    )
    return parser.parse_args(argv)


def _load_settings(config_path: str) -> Dict[str, Any]:
    """
    Load bot settings from JSON file.

    Expected schema:
      - admin_users: list[int|str] (Telegram user IDs and/or usernames)
      - course_chat_id: int|null (Telegram chat ID for the course)
      - backup_chat_id: int|null (Telegram chat ID for backups)
      - drive_credentials_path: str|null (путь к JSON ключу service account для Drive)
      - drive_feedback_folder_id: str|null (ID папки Drive с шаблоном формы обратной связи)
      - telegram_bind_url: str|null (URL функции привязки Telegram по ссылке из welcome-репозитория)
      - telegram_grades_url: str|null (URL функции «оценки и накоп» для /grades)
      - telegram_queue_url: str|null (GET — очередь уведомлений облака, бот доставляет сам)
      - telegram_ack_url: str|null (POST — что бот доставил)
      - telegram_release_url: str|null (функция выдачи домашки по квизу)
      - telegram_release_key: str|null (X-Release-Key для неё)
      - quiz_homeworks: {тема: домашка} — тема решена, репозиторий выдан

    The file is intentionally read on every request.
    """
    fallback: Dict[str, Any] = {
        "admin_users": [],
        "course_chat_id": None,
        "backup_chat_id": None,
        "drive_credentials_path": None,
        "drive_feedback_folder_id": None,
        "exam_grades_fn_url": None,
        "telegram_bind_url": None,
        "telegram_grades_url": None,
        "telegram_queue_url": None,
        "telegram_ack_url": None,
        "telegram_release_url": None,
        "telegram_release_key": None,
        "quiz_homeworks": {},
    }
    try:
        path = Path(config_path)
        if not path.exists():
            example_path = Path(__file__).with_name("bot_config_example.json")
            if example_path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(example_path.read_text(encoding="utf-8"), encoding="utf-8")
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            return fallback
        admin_users = data.get("admin_users", [])
        if not isinstance(admin_users, list):
            admin_users = []
        course_chat_id_raw = data.get("course_chat_id", None)
        course_chat_id: int | None
        if isinstance(course_chat_id_raw, int):
            course_chat_id = course_chat_id_raw
        elif isinstance(course_chat_id_raw, str):
            try:
                course_chat_id = int(course_chat_id_raw.strip())
            except ValueError:
                course_chat_id = None
        else:
            course_chat_id = None
        backup_chat_id_raw = data.get("backup_chat_id", None)
        backup_chat_id: int | None
        if isinstance(backup_chat_id_raw, int):
            backup_chat_id = backup_chat_id_raw
        elif isinstance(backup_chat_id_raw, str):
            try:
                backup_chat_id = int(backup_chat_id_raw.strip())
            except ValueError:
                backup_chat_id = None
        else:
            backup_chat_id = None
        drive_credentials_path = data.get("drive_credentials_path")
        if not isinstance(drive_credentials_path, str) or not drive_credentials_path.strip():
            drive_credentials_path = None
        else:
            drive_credentials_path = drive_credentials_path.strip()
        drive_feedback_folder_id = data.get("drive_feedback_folder_id")
        if not isinstance(drive_feedback_folder_id, str) or not drive_feedback_folder_id.strip():
            drive_feedback_folder_id = None
        else:
            drive_feedback_folder_id = drive_feedback_folder_id.strip()
        exam_grades_fn_url = data.get("exam_grades_fn_url")
        if not isinstance(exam_grades_fn_url, str) or not exam_grades_fn_url.strip():
            exam_grades_fn_url = None
        else:
            exam_grades_fn_url = exam_grades_fn_url.strip()
        telegram_bind_url = data.get("telegram_bind_url")
        if not isinstance(telegram_bind_url, str) or not telegram_bind_url.strip():
            telegram_bind_url = None
        else:
            telegram_bind_url = telegram_bind_url.strip()
        telegram_grades_url = data.get("telegram_grades_url")
        if not isinstance(telegram_grades_url, str) or not telegram_grades_url.strip():
            telegram_grades_url = None
        else:
            telegram_grades_url = telegram_grades_url.strip()
        telegram_queue_url = data.get("telegram_queue_url")
        if not isinstance(telegram_queue_url, str) or not telegram_queue_url.strip():
            telegram_queue_url = None
        else:
            telegram_queue_url = telegram_queue_url.strip()
        telegram_ack_url = data.get("telegram_ack_url")
        if not isinstance(telegram_ack_url, str) or not telegram_ack_url.strip():
            telegram_ack_url = None
        else:
            telegram_ack_url = telegram_ack_url.strip()
        telegram_release_url = data.get("telegram_release_url")
        if not isinstance(telegram_release_url, str) or not telegram_release_url.strip():
            telegram_release_url = None
        else:
            telegram_release_url = telegram_release_url.strip()
        telegram_release_key = data.get("telegram_release_key")
        if not isinstance(telegram_release_key, str) or not telegram_release_key.strip():
            telegram_release_key = None
        else:
            telegram_release_key = telegram_release_key.strip()
        quiz_homeworks = {str(k).strip(): str(v).strip().removeprefix("hw-")
                         for k, v in (data.get("quiz_homeworks") or {}).items() if str(k).strip() and str(v).strip()} \
            if isinstance(data.get("quiz_homeworks"), dict) else {}
        return {
            "admin_users": admin_users,
            "course_chat_id": course_chat_id,
            "backup_chat_id": backup_chat_id,
            "drive_credentials_path": drive_credentials_path,
            "drive_feedback_folder_id": drive_feedback_folder_id,
            "exam_grades_fn_url": exam_grades_fn_url,
            "telegram_bind_url": telegram_bind_url,
            "telegram_grades_url": telegram_grades_url,
            "telegram_queue_url": telegram_queue_url,
            "telegram_ack_url": telegram_ack_url,
            "telegram_release_url": telegram_release_url,
            "telegram_release_key": telegram_release_key,
            "quiz_homeworks": quiz_homeworks,
        }
    except Exception:
        logging.getLogger(__name__).warning(
            "Failed to load config %s; using defaults",
            config_path,
            exc_info=True,
        )
        return fallback


def _save_settings(config_path: str, settings: Dict[str, Any]) -> None:
    """
    Save bot settings to JSON file.

    Uses atomic write (tmp file + replace) to reduce risk of corruption.
    """
    path = Path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    payload = {
        "admin_users": settings.get("admin_users") or [],
        "course_chat_id": settings.get("course_chat_id", None),
        "backup_chat_id": settings.get("backup_chat_id", None),
        "drive_credentials_path": settings.get("drive_credentials_path"),
        "drive_feedback_folder_id": settings.get("drive_feedback_folder_id"),
        "exam_grades_fn_url": settings.get("exam_grades_fn_url"),
        "telegram_bind_url": settings.get("telegram_bind_url"),
        "telegram_grades_url": settings.get("telegram_grades_url"),
        "telegram_queue_url": settings.get("telegram_queue_url"),
        "telegram_ack_url": settings.get("telegram_ack_url"),
        "telegram_release_url": settings.get("telegram_release_url"),
        "telegram_release_key": settings.get("telegram_release_key"),
        "quiz_homeworks": settings.get("quiz_homeworks") or {},
    }
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path.write_text(raw, encoding="utf-8")
    tmp_path.replace(path)
