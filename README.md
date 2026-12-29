[fintech_dl_hse_bot](https://t.me/fintech_dl_hse_bot)

## Команды:

* /start <hash> - Привязать уведомления об оценках (ссылка из личного репозитория welcome)
* /grades - Ваши оценки и накоп (после привязки по /start <hash>)
* /qa <вопрос> - Отвечает на вопрос, используя в контексте README курса
* /help - Список доступных команд
* /get_chat_id - Получить id текущего чата и thread id
* /github [nickname] - Привязать или показать привязанный GitHub
* /invit <github_nickname> - Проверить наличие репозиториев ДЗ по шаблонам
* /quiz - Запустить первый незавершённый квиз (в личных сообщениях)
* /quiz_stat - Статистика по квизам (в личных сообщениях)

## Команды для админов:
* /add_admin <user_id> - Добавить администратора
* /course_chat <chat_id> - Установить чат курса. Бот должен быть администратором в этом чате
* /course_members - Статистика по пользователям из личных сообщений
* /new_quiz <quiz_id> - Создать квиз
* /quiz_edit <quiz_id> - Перезапросить вопрос и правильный ответ для существующего квиза
* /quiz_list - Список квизов. Каждый квиз отправляется отдельным сообщением
* /quiz_delete <quiz_id> - Удалить квиз
* /quiz_admin_stat - Админ-статистика по квизам (кол-во студентов, mean/std попыток по квизам)

## Конфиг

Бот читает настройки из JSON файла. Путь передаётся через CLI аргумент `--config`.
Файл **перечитывается при каждом новом сообщении**.

Пример конфига: `assistant_bot/bot_config.json`

Для команды `/invit` нужна переменная окружения `GITHUB_TOKEN` или `GITHUB_ACCESS_TOKEN` (GitHub Personal Access Token с доступом на чтение репозиториев).

```json
{
  "admin_users": [123456789, "my_username"],
  "course_chat_id": -1001234567890,
}
```

Запуск:

```bash
python src/bot.py --config assistant_bot/bot_config.json --pm-log-file assistant_bot/private_messages.jsonl --quizzes-file assistant_bot/quizzes.json --quiz-state-file assistant_bot/quiz_state.json
```

## Уведомления об оценках

Студент открывает ссылку `t.me/<бот>?start=<hash>` из своего репозитория
`welcome` (её выдаёт `gitlab-classroom welcome` в checkhw). Бот передаёт hash и
chat_id в функцию привязки (`telegram_bind_url` в конфиге, `telegram-bind-tf` в
checkhw); она находит студента по гостям группы GitLab и запоминает chat_id. Уведомления
облако складывает в очередь (`telegram_queue_url`), бот опрашивает её каждые 20 секунд и
отправляет сам (`telegram_ack_url`) — из Yandex Cloud в Telegram хода нет, токен бота облаку не нужен.
`/grades` показывает
оценки и накоп: бот спрашивает `telegram-grades-tf` (`telegram_grades_url` в конфиге).

## Квизы и выдача домашек

Квиз по теме занятия — допуск к домашке. Id квиза = `<тема>_<slug>` (`01_activations`); тема решена,
когда все видимые (не `hidden`) квизы с этим префиксом отмечены верными. Решив последний вопрос темы,
бот зовёт функцию выдачи (`telegram_release_url` в конфиге, `gitlab-release-tf` в checkhw) —
`POST {chat_id, hw}` с заголовком `X-Release-Key` (`telegram_release_key`) — и присылает ссылку на
`dl-ftiad/2027/<ник>/hw-<имя>`. Связь темы с домашкой — `quiz_homeworks` (`{"01": "mlp"}`); темы без
домашки в этом списке ничего не выдают. Уже выданный репозиторий не пересоздаётся. Студент без привязки
Telegram получает подсказку открыть личную ссылку из welcome-репозитория.

## TODO
- Слинковать github аккаунт
- Сделать апи для получения данных по студенту (по нику в гитхабе), чтобы студенты могли пользоваться им как тулзой и узнать текущую оценку за курс
- Пререхать с файликов на таблички и в облако
