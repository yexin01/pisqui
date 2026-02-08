# PISQUI Backend Dockerfile
# Multi-stage build for production deployment
FROM python:3.11-slim AS builder

WORKDIR /app

# Install build-time + runtime system dependencies
#   gcc           – compile native Python wheels
#   curl          – container healthchecks
#   poppler-utils – pdf2image (pdfinfo / pdftoppm)
#   tesseract-ocr – OCR via pytesseract
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    curl \
    poppler-utils \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---- runtime stage ----
FROM python:3.11-slim

WORKDIR /app

# Runtime-only system deps (no gcc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    poppler-utils \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY app/ ./app/
COPY config/ ./config/
COPY skills/ ./skills/
COPY knowledge/ ./knowledge/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# Create data directory for local/SQLite usage
RUN mkdir -p /app/data

# Non-root user (security best practice)
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

# Environment
ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    PORT=8000

EXPOSE ${PORT}

# Honour PORT env variable if set (e.g. by container platform)
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
