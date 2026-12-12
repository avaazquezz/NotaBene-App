# ─────────────────────────────────────────────────────────────────────────────
# NotaBene Backend — Dockerfile
# Python 3.12-slim
#
# Production CMD: uvicorn with 2 workers
# Dev override (docker-compose.yml): uvicorn --reload (single worker, hot-reload)
# ─────────────────────────────────────────────────────────────────────────────

FROM python:3.12-slim

WORKDIR /app

# System dependencies
# WeasyPrint requires Pango/Cairo/GObject for PDF rendering
# apt-get upgrade: pull Debian security fixes even when the python:3.12-slim tag lags behind
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
        curl \
        build-essential \
        libpq-dev \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libpangocairo-1.0-0 \
        libharfbuzz0b \
        libfontconfig1 \
        libgdk-pixbuf-xlib-2.0-0 \
        libcairo2 \
        shared-mime-info \
        fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (layer-cached until requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Production: 2 workers. Dev compose overrides this with --reload.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
