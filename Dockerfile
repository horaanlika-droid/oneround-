FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot ./bot
RUN useradd -m botuser && mkdir -p /app/tmp && chown -R botuser /app
USER botuser

CMD ["python", "-m", "bot"]
