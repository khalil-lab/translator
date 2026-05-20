# =========================
# Dockerfile
# Real-time Arabic -> French Streaming Translator
# Ubuntu-based
# =========================

FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# =========================
# System dependencies
# =========================
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    ffmpeg \
    portaudio19-dev \
    libsndfile1 \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# =========================
# Workdir
# =========================
WORKDIR /app

# =========================
# Python dependencies
# =========================
COPY requirements.txt .

RUN pip3 install --break-system-packages -r requirements.txt

# =========================
# Copy project
# =========================
COPY . .

# =========================
# Expose web UI
# =========================
EXPOSE 8000

# =========================
# Start app
# =========================
CMD ["python3", "main.py"]