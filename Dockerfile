# FastAPI Backend Production Dockerfile (CPU-compatible Python 3.11)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HUB_DISABLE_XET=1 \
    APP_ENV=production \
    DEBUG=false \
    BACKEND_HOST=0.0.0.0 \
    BACKEND_PORT=8000

WORKDIR /app

# System libraries required by OpenCV headless and scientific wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgomp1 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch first, then platform requirements
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
    pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt && \
    python -m spacy download en_core_web_sm

# Copy application source
COPY ai_modules/ ./ai_modules/
COPY backend/ ./backend/
COPY cloud/ ./cloud/
COPY datasets/sample/ ./datasets/sample/
COPY models/pretrained/ ./models/pretrained/

# Non-root user for hardened runtime
RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /app/datasets/raw /app/datasets/processed /app/datasets/external /app/datasets/rag_store /app/models/trained /app/models/model_configs /app/models/checkpoints && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/v1/health || exit 1

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
