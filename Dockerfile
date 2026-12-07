# CRISP-N: API + web UI in one container.
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src

WORKDIR /app

RUN apt-get update \
 && apt-get install -y --no-install-recommends libgomp1 \
 && rm -rf /var/lib/apt/lists/*

# CPU-only torch keeps the image to a sane size; the models are small.
COPY requirements.txt .
RUN pip install --extra-index-url https://download.pytorch.org/whl/cpu \
      -r requirements.txt

COPY src/ ./src/
COPY api/ ./api/
COPY scripts/ ./scripts/
COPY data/ ./data/

# Fit a model at build time so the container serves immediately. Mount a real
# bundle at /app/artifacts to override, or set CRISPN_MODEL.
RUN python scripts/train.py --data synthetic --n-fields 20000 \
      --out artifacts/crispn_model.joblib

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/api/health').status==200 else 1)"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
