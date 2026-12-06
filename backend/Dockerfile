FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# Salin requirements dan instal dependensi
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin seluruh file dari folder backend ke /app
COPY backend/ .

RUN useradd -m app && mkdir -p /data/uploads && chown -R app /data /app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/api/health')"

# Jalankan uvicorn secara langsung tanpa memanggil script vault_init.py
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]