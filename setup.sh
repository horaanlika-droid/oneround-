#!/usr/bin/env sh
# Локальная подготовка: создаёт .env, config.json (необязательно) и папку data/.
set -e
cd "$(dirname "$0")"

if [ ! -f .env ]; then cp .env.example .env; echo "создан .env"; fi
if [ ! -f config.json ]; then cp config.example.json config.json; echo "создан config.json"; fi
mkdir -p data
chmod 777 data  # контейнер работает не под root, ему нужно писать в data/

echo ""
echo "Заполните BOT_TOKEN, ADMIN_ID, API_ID, API_HASH в .env (или переменных хоста)."
echo "Затем:"
echo "  docker compose run --rm bot python -m bot.login   # один раз, получить SESSION_STRING"
echo "  docker compose up -d --build                      # запуск"
