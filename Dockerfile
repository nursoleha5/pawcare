# Image dasar minimal (varian slim)
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/data/pawcare.db

WORKDIR /app

# Buat user biasa (non-root) dan folder data yang bisa ditulis
RUN groupadd --system app \
    && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app \
    && mkdir /data \
    && chown app:app /data

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Kode dimiliki root (tidak bisa diubah oleh user aplikasi)
COPY . .

# Jalankan sebagai non-root
USER app

EXPOSE 5000

HEALTHCHECK --interval=60s --timeout=20s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/login', timeout=15)" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "120", "--worker-tmp-dir", "/dev/shm", "app:app"]