#!/usr/bin/env sh
# Подготовка проекта: создаёт .env, config.json и папку data/ из шаблонов.
set -e
cd "$(dirname "$0")"

if [ ! -f .env ]; then cp .env.example .env; echo "создан .env"; fi
if [ ! -f config.json ]; then cp config.example.json config.json; echo "создан config.json"; fi
mkdir -p data
chmod 777 data  # контейнер работает не под root, ему нужно писать сессию в data/

echo ""
echo "Заполните файлы:"
echo "  .env         — BOT_TOKEN и ADMIN_ID"
echo "  config.json  — api_id и api_hash (my.telegram.org)"
echo ""
echo "Дальше:"
echo "  docker compose run --rm bot python -m bot.login   # один раз, вход в аккаунт"
echo "  docker compose up -d --build                      # запуск"
echo "  docker compose logs -f                            # логи"
