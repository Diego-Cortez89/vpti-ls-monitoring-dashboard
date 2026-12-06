FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# Salin requirements.txt dari dalam folder backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin seluruh isi file yang ada di dalam folder backend ke dalam /app
COPY backend/ .

RUN useradd -m app && mkdir -p /data/uploads && chown -R app /data /app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/api/health')"

# Panggil langsung main:app karena file main.py sudah berada di level /app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]

# Jalankan script vault_init.py terlebih dahulu, lalu jalankan uvicorn
CMD python scripts/vault_init.py && uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers