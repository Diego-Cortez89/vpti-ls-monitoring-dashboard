FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# Karena isi repository Anda di root adalah file-file yang ada di dalam folder backend,
# kita salin requirements.txt langsung dari root folder saat ini.
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin semua file kode ke /app
COPY . .

RUN useradd -m app && mkdir -p /data/uploads && chown -R app /data /app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/api/health')"

# Karena semua file python (main.py, config.py) ada di level root /app, 
# kita cukup panggil main:app secara langsung tanpa awalan backend.
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]