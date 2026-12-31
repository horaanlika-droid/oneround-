# oneround — отправка кружков с личного аккаунта

Бот для одного администратора. Админ присылает видео (или видео-файл),
бот конвертирует его в видеосообщение Telegram («кружок», `video_note`, MP4),
затем админ указывает получателя (числовой ID или `@username`), и кружок
отправляется **с личного аккаунта администратора** (через MTProto / Telethon).

Схема:
- **aiogram-бот** (токен) — интерфейс администратора: принимает видео, спрашивает получателя.
- **Userbot** (личный аккаунт, Telethon) — отправляет кружок от вашего имени.

## Быстрый старт (Docker)

```bash
./setup.sh                                    # создаст .env, config.json и data/
nano .env                                     # BOT_TOKEN и ADMIN_ID
nano config.json                              # api_id и api_hash с my.telegram.org
docker compose run --rm bot python -m bot.login   # один раз: вход в аккаунт
docker compose up -d --build                  # запуск
docker compose logs -f                        # логи
```

Остановка: `docker compose down`. Перезапуск после правок: `docker compose up -d --build`.

`docker-compose.yml` сам монтирует `config.json` и `data/` в контейнер, ничего вручную
указывать не нужно. Образ не содержит секретов.

## Настройка (подробно)

### 1. Переменные окружения

Только две (`.env`):

| Переменная  | Описание                                                       |
|-------------|----------------------------------------------------------------|
| `BOT_TOKEN` | Токен бота от [@BotFather](https://t.me/BotFather)             |
| `ADMIN_ID`  | Числовой Telegram ID администратора (например, у @userinfobot) |

### 2. Данные личного аккаунта — `config.json`

Получите `api_id` и `api_hash` на [my.telegram.org](https://my.telegram.org)
(раздел API development tools). Формат — `config.example.json`.
`config.json` и `data/` не коммитятся (в `.gitignore`).

### 3. Вход в личный аккаунт

`docker compose run --rm bot python -m bot.login`: введите номер телефона, код из
Telegram и пароль 2FA (если включён). Сессия сохранится в `data/`.

## Требования

- Python 3.11+
- **ffmpeg** и **ffprobe** в `PATH`

## Локальный запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # BOT_TOKEN, ADMIN_ID
cp config.example.json config.json   # api_id, api_hash
python -m bot.login           # один раз
python -m bot
```

## Тесты

```bash
pytest
```

## Как работает

1. Админ присылает видео, видео-документ (`video/*`) или кружок.
2. Бот скачивает файл (лимит Bot API — 20 МБ) и конвертирует через ffmpeg:
   центральный квадрат, 640×640, не более 60 с, H.264 + AAC, `yuv420p`.
3. Бот запрашивает получателя: числовой ID или `@username`.
4. Userbot отправляет кружок от личного аккаунта (`send_file`, `video_note`).

Команды бота: `/start`, `/cancel`.

## Ограничения и важно знать

- **Правила Telegram.** Автоматизация личного аккаунта (userbot) и массовые
  рассылки запрещены правилами Telegram. Возможны ограничения или блокировка
  аккаунта, особенно при отправке людям, которые не общались с аккаунтом.
  Отправляйте только тем, кто дал согласие.
- **Получатели по ID.** Telethon может отправить по числовому ID только тем,
  чьи данные есть в кэше аккаунта (например, есть в диалогах). Для остальных
  используйте `@username`.
- **Розыгрыши.** Если кружки используются для розыгрышей, учитывайте требования
  законодательства о рекламных розыгрышах и конкурсах (в Германии — UWG и
  правила конкретной платформы) и условия участия.
- Бот принимает команды и файлы только от `ADMIN_ID`.
