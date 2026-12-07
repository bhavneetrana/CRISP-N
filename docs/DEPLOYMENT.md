# Deployment

CRISP-N serves a FastAPI app with a dependency-free web UI. No build step, no
CDN, no database.

## Local

```bash
pip install -r requirements.txt
python scripts/train.py --out artifacts/crispn_model.joblib
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000>. Interactive API docs at `/docs`.

## Docker

```bash
docker build -t crispn .
docker run -p 8000:8000 crispn
```

The image trains a model at build time so the container serves immediately. To
serve a model trained on real survey data instead:

```bash
docker run -p 8000:8000 \
  -v "$PWD/artifacts:/app/artifacts" \
  -e CRISPN_MODEL=/app/artifacts/crispn_model.joblib \
  crispn
```

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `CRISPN_MODEL` | `artifacts/crispn_model.joblib` | model bundle to serve |
| `CRISPN_ARTIFACTS` | `artifacts/` | directory the Validation panel reads |

If the bundle is missing, the API starts in a degraded state: `/api/health`
reports `model_missing` and `/api/certify` returns 503 with instructions. It
never serves a certificate it cannot back.

## Platform notes

**Render / Railway / Fly.io.** Start command:
`uvicorn api.main:app --host 0.0.0.0 --port $PORT`. Train during build, or
commit a bundle to object storage and fetch it in a release step. Memory: the
bundle is a few MB, but EconML and torch together want ~1 GB at build time.

**Hugging Face Spaces (Docker SDK).** The Dockerfile works unchanged; expose
port 7860 instead of 8000.

**Serverless** is a poor fit — the model loads once at startup and lives in
process memory, so cold starts would re-pay that cost on every request.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | web UI |
| GET | `/api/health` | liveness and whether a model is loaded |
| GET | `/api/metadata` | provenance, feature ranges, per-dose diagnostics |
| POST | `/api/certify` | certify one field |
| POST | `/api/certify/batch` | up to 500 fields, with aggregates |
| GET | `/api/rules/{dose}` | decision-tree rules and class bounds at a dose |
| GET | `/api/results` | evaluation tables from the last pipeline run |

```bash
curl -s localhost:8000/api/certify -H 'Content-Type: application/json' -d '{
  "region": "Eastern-IGP", "variety_type": "hybrid", "n_rate_kg_ha": 185,
  "soil_oc": 0.62, "soil_ph": 7.1, "rainfall_mm": 1180, "irrigation_count": 3
}' | python -m json.tool
```

## Retraining

```bash
python scripts/train.py --data real --learner dragonnet \
  --tolerance 0.05 --alpha 0.10 --out artifacts/crispn_model.joblib
```

`--tolerance` and `--alpha` are the two knobs a reviewer will ask about.
Loosening either certifies more fields and weakens the claim, so both are
recorded in the bundle provenance and returned with every certificate.

## Before exposing this publicly

1. Serve a model trained on real data, or keep the synthetic warning visible —
   the UI shows a `synthetic benchmark` chip and the API returns a warning
   string for exactly this reason.
2. Keep the disclaimer. A certificate is a statement about a class of fields at
   a confidence level, not a guarantee about one harvest.
3. Rate-limit `/api/certify/batch` behind a proxy; it is CPU-bound.
4. No field coordinates are stored or served. Keep it that way if you add
   logging.
