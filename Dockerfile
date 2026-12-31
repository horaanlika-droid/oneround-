FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot
RUN useradd -m botuser && mkdir -p /app/tmp /app/data && chown -R botuser /app
USER botuser

# config.json и data/ (сессия) монтируются снаружи, а не копируются в образ
VOLUME ["/app/data"]
CMD ["python", "-m", "bot"]
