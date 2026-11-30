FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 WEB_DB_PATH=/tmp/web.db
WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Hanya file yang dibutuhkan web chat; .env dan database tidak ikut.
COPY *.py web.html faq.md ./

RUN useradd --create-home app
USER app

# Satu worker: pesan diproses bergantian (lihat web.py).
CMD ["sh", "-c", "exec uvicorn web:app --host 0.0.0.0 --port ${PORT:-8001}"]
