FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# 1. Install dependensi dasar, Python, dan Supervisor
RUN apt-get update && apt-get install -y \
    curl wget unzip gnupg software-properties-common \
    python3 python3-pip supervisor ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# 2. Install Go (versi 1.22)
RUN wget https://go.dev/dl/go1.22.5.linux-amd64.tar.gz && \
    tar -C /usr/local -xzf go1.22.5.linux-amd64.tar.gz && \
    rm go1.22.5.linux-amd64.tar.gz
ENV PATH="/usr/local/go/bin:${PATH}"

# 3. Install HashiCorp Vault
RUN wget -O- https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg && \
    echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com jammy main" | tee /etc/apt/sources.list.d/hashicorp.list && \
    apt-get update && apt-get install -y vault && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 4. Salin seluruh kode dari repository
COPY . /app

# 5. Build aplikasi Go (sesuaikan path folder Go Anda jika ada di subfolder)
RUN go build -o /app/go-app .

# 6. Install library Python FastAPI (sesuaikan path requirements.txt Anda)
RUN pip3 install --no-cache-dir -r /app/fastapi/requirements.txt

# 7. Salin konfigurasi Supervisor
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Expose port wajib Hugging Face Spaces
EXPOSE 7860

CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]