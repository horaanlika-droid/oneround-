#!/usr/bin/env sh
# Локальная подготовка: создаёт .env из шаблона, если его нет.
set -e
cd "$(dirname "$0")"

if [ ! -f .env ]; then cp .env.example .env; echo "создан .env"; fi
echo "Заполните BOT_TOKEN и ADMIN_ID в .env, затем: docker compose up -d --build"
