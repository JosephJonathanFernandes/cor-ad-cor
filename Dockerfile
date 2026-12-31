FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data/ccc/ccc_seed.json ./data/ccc/ccc_seed.json
COPY scripts ./scripts
COPY pyproject.toml README.md .env.example ./

# Pre-build the starter CCC FAISS index so the container starts immediately
RUN python scripts/ingest_ccc.py

LABEL org.opencontainers.image.title="Cor ad Cor" \
      org.opencontainers.image.description="Catholic daily liturgical and spiritual companion" \
      org.opencontainers.image.source="https://github.com/JosephJonathanFernandes/cor-ad-cor" \
      org.opencontainers.image.licenses="MIT"

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=4)"

# Honour the port injected by hosts such as Render or Cloud Run, defaulting to 8000.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
