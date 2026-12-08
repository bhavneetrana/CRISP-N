"""CRISP-N serving API.

Design rules, in order of priority:

1. **Never invent a certificate.** If no trained bundle is present the API
   starts in a degraded state and every certification request returns 503 with
   an explanation. A plausible-looking number produced without a calibrated
   model is worse than an error.
2. **Always return the provenance.** Each response carries the data source,
   confidence level, tolerance and number of simultaneous tests, so a
   certificate can be audited away from the service that produced it.
3. **Say when the input is out of range.** Fields outside the training support
   get a warning, because a bound calibrated on Indo-Gangetic rice says nothing
   about a field it has never seen anything like.
4. **Abstention is a valid answer** and is returned as such, not coerced to a
   zero recommendation.
"""
from __future__ import annotations

import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crispn.data import schema as sch  # noqa: E402
from crispn.nano.substitution import NanoScenario  # noqa: E402

log = logging.getLogger("crispn.api")
MODEL_PATH = Path(os.environ.get("CRISPN_MODEL",
                                 ROOT / "artifacts" / "crispn_model.joblib"))
def _results_dir() -> Path:
    """Where the evaluation tables are read from.

    Defaults to the committed reference run rather than ``artifacts/``: that
    directory holds whatever the last local run happened to produce, which may
    be a partial quick run, while ``results/`` is the run the documentation
    quotes. An explicit CRISPN_ARTIFACTS always wins.
    """
    override = os.environ.get("CRISPN_ARTIFACTS")
    if override:
        return Path(override)
    committed = ROOT / "results"
    return committed if (committed / "report.json").exists() else ROOT / "artifacts"


ARTIFACT_DIR = _results_dir()

STATE: dict[str, Any] = {"bundle": None, "error": None}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logging.basicConfig(level=logging.INFO)
    _load_model()
    yield


app = FastAPI(
    title="CRISP-N",
    description="Certified Maximum Safe Reduction of granular urea in rice.",
    version="1.0.0",
    lifespan=lifespan,
)


def _load_model() -> None:
    if not MODEL_PATH.exists():
        STATE["error"] = (
            f"No trained model at {MODEL_PATH}. Run: "
            "python scripts/train.py --out artifacts/crispn_model.joblib"
        )
        log.warning(STATE["error"])
        return
    try:
        STATE["bundle"] = joblib.load(MODEL_PATH)
        STATE["error"] = None
        log.info("loaded model from %s", MODEL_PATH)
    except Exception as exc:                     # noqa: BLE001
        STATE["error"] = f"Failed to load {MODEL_PATH}: {exc}"
        log.exception("model load failed")


# --------------------------------------------------------------------- models
class FieldInput(BaseModel):
    region: str = Field(..., description="Agro-region, must match a trained region")
    variety_type: Literal["hybrid", "improved", "local"] = "improved"
    n_rate_kg_ha: float = Field(..., gt=0, lt=500,
                                description="Total nitrogen currently applied")
    year: int | None = None
    n_splits: int | None = Field(None, ge=1, le=6)
    p_rate_kg_ha: float | None = None
    k_rate_kg_ha: float | None = None
    zn_applied: int | None = Field(None, ge=0, le=1)
    irrigation_count: float | None = None
    transplanting_doy: float | None = Field(None, ge=1, le=366)
    rainfall_mm: float | None = None
    soil_ph: float | None = Field(None, ge=3, le=10)
    soil_oc: float | None = None
    soil_sand: float | None = None
    soil_clay: float | None = None
    soil_cec: float | None = None
    soil_n: float | None = None
    field_size_ha: float | None = None

    model_config = {"json_schema_extra": {"examples": [{
        "region": "Eastern-IGP", "variety_type": "hybrid",
        "n_rate_kg_ha": 185.0, "soil_oc": 0.62, "soil_ph": 7.1,
        "rainfall_mm": 1180.0, "irrigation_count": 3, "n_splits": 2,
    }]}}


class DoseRow(BaseModel):
    dose: float
    estimated_loss_t_ha: float
    certified_upper_t_ha: float | None
    relative_upper: float | None
    certified: bool


class Certificate(BaseModel):
    cmsr: float
    evidence_tier: str
    abstained: bool
    nitrogen_withdrawn_kg_ha: float
    nitrogen_retained_kg_ha: float
    predicted_yield_t_ha: float
    tolerance: float
    confidence: float
    ladder: list[DoseRow]
    nano: dict
    warnings: list[str]
    provenance: dict


# ------------------------------------------------------------------ utilities
def _bundle() -> dict:
    if STATE["bundle"] is None:
        raise HTTPException(status_code=503, detail=STATE["error"] or "model not loaded")
    return STATE["bundle"]


def _to_frame(item: FieldInput, bundle: dict) -> tuple[pd.DataFrame, list[str]]:
    """Build a one-row frame, filling gaps with training medians.

    Missing values are imputed to the training median *and* flagged, because
    the design matrix carries explicit missing indicators: an omitted soil test
    is information, not a neutral default.
    """
    warnings: list[str] = []
    prov = bundle["provenance"]
    ranges = bundle["ranges"]

    if prov["regions"] and item.region not in prov["regions"]:
        warnings.append(
            f"region '{item.region}' was not in training "
            f"({', '.join(prov['regions'])}); the certificate is extrapolated "
            "and should be treated as indicative only")

    row: dict[str, Any] = {
        "region": item.region,
        "variety_type": item.variety_type,
        "year": item.year if item.year is not None else
        (prov["years"][-1] if prov.get("years") else 2021),
        sch.TREATMENT: item.n_rate_kg_ha,
        sch.OUTCOME: np.nan,
    }

    supplied = 0
    for col in bundle["numeric"]:
        val = getattr(item, col, None)
        if val is None:
            # Left as NaN on purpose. DesignSpec imputes the training median
            # *and* raises that column's missing indicator, so the model is
            # told the measurement was never taken rather than being handed a
            # median dressed up as an observation.
            row[col] = np.nan
        else:
            row[col] = val
            supplied += 1
            r = ranges.get(col)
            if r and not (r["min"] <= float(val) <= r["max"]):
                warnings.append(
                    f"{col}={val} is outside the central 98% of training values "
                    f"({r['min']:.2f} to {r['max']:.2f})")

    r_n = ranges.get(sch.TREATMENT)
    if r_n and not (r_n["min"] <= item.n_rate_kg_ha <= r_n["max"]):
        warnings.append(
            f"nitrogen rate {item.n_rate_kg_ha} kg/ha is outside the central "
            f"98% of training rates ({r_n['min']:.0f} to {r_n['max']:.0f})")

    if supplied < 3:
        warnings.append(
            "few field measurements supplied, so the certificate rests mostly "
            "on regional averages; expect a conservative result")

    if prov["data_source"] == "synthetic":
        warnings.append(
            "this model was trained on the semi-synthetic benchmark, not on "
            "survey data, so the numbers demonstrate the method rather than "
            "describe real fields")

    return pd.DataFrame([row]), warnings


def _certificate(item: FieldInput, bundle: dict) -> Certificate:
    cert = bundle["certifier"]
    frame, warnings = _to_frame(item, bundle)
    res = cert.certify(frame)

    ladder = []
    for j, d in enumerate(res.doses):
        up = res.upper[0, j]
        ladder.append(DoseRow(
            dose=float(d),
            estimated_loss_t_ha=float(res.tau_hat[0, j]),
            certified_upper_t_ha=None if not np.isfinite(up) else float(up),
            relative_upper=None if not np.isfinite(res.rel_upper[0, j])
            else float(res.rel_upper[0, j]),
            certified=bool(res.certified[0, j]),
        ))

    nano_df = NanoScenario(tolerance=res.tolerance).advise(
        res.cmsr, np.array([item.n_rate_kg_ha]),
        np.array([res.tolerance]))
    nano = {k: (float(v) if isinstance(v, (int, float, np.floating)) else str(v))
            for k, v in nano_df.iloc[0].to_dict().items()}

    prov = dict(bundle["provenance"])
    prov["confidence"] = 1.0 - res.alpha
    return Certificate(
        cmsr=float(res.cmsr[0]),
        evidence_tier=str(res.tier[0]),
        abstained=bool(res.abstain[0]),
        nitrogen_withdrawn_kg_ha=float(item.n_rate_kg_ha * res.cmsr[0]),
        nitrogen_retained_kg_ha=float(item.n_rate_kg_ha * (1 - res.cmsr[0])),
        predicted_yield_t_ha=float(res.y_base[0]),
        tolerance=float(res.tolerance),
        confidence=float(1.0 - res.alpha),
        ladder=ladder, nano=nano, warnings=warnings, provenance=prov,
    )


# --------------------------------------------------------------------- routes
@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok" if STATE["bundle"] is not None else "model_missing",
        "detail": STATE["error"],
        "model_path": str(MODEL_PATH),
    }


@app.get("/api/metadata")
def metadata() -> dict:
    b = _bundle()
    return {
        "provenance": b["provenance"],
        "ranges": b["ranges"],
        "numeric_inputs": b["numeric"],
        "diagnostics": b["diagnostics"],
    }


@app.post("/api/certify", response_model=Certificate)
def certify(item: FieldInput) -> Certificate:
    return _certificate(item, _bundle())


@app.post("/api/certify/batch")
def certify_batch(items: list[FieldInput]) -> dict:
    if len(items) > 500:
        raise HTTPException(status_code=413, detail="at most 500 fields per call")
    b = _bundle()
    out = [_certificate(i, b).model_dump() for i in items]
    cmsr = np.array([o["cmsr"] for o in out])
    return {
        "n": len(out),
        "aggregate": {
            "mean_cmsr": float(cmsr.mean()),
            "share_any_cut": float((cmsr > 0).mean()),
            "total_n_withdrawn_kg_ha": float(
                sum(o["nitrogen_withdrawn_kg_ha"] for o in out)),
        },
        "certificates": out,
    }


@app.get("/api/rules/{dose}")
def rules(dose: float) -> dict:
    b = _bundle()
    cert = b["certifier"]
    if dose not in cert.models_:
        raise HTTPException(
            status_code=404,
            detail=f"no model at dose {dose}; available: {sorted(cert.models_)}")
    m = cert.models_[dose]
    return {
        "dose": dose,
        "rules": cert.rules(dose),
        "classes": m.subgroups.leaf_table().to_dict("records"),
        "n_fit": m.n_fit, "n_calibration": m.n_cal,
        "overlap": m.overlap,
    }


def _json_safe(obj: Any) -> Any:
    """Make a value JSON-serialisable.

    Several result tables legitimately contain NaN - a coverage figure for a
    dose that was skipped, a width ratio with no finite bound - and NaN is not
    valid JSON, so serialising the frame directly returns a 500. They become
    null, which is what "no value here" should look like to a client.
    """
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, float) and not np.isfinite(obj):
        return None
    if isinstance(obj, np.generic):
        return _json_safe(obj.item())
    return obj


@app.get("/api/results")
def results() -> JSONResponse:
    """Serve the evaluation tables of the committed reference run."""
    wanted = ["report.json", "cmsr_by_dose.csv", "cmsr_frontier.csv",
              "learner_comparison.csv", "group_coverage.csv",
              "individual_coverage.csv", "policy_value.csv",
              "transfer_leave_one_region_out.csv", "confounding_sweep.csv",
              "certifier_diagnostics.csv"]
    out: dict[str, Any] = {"source": str(ARTIFACT_DIR.name),
                           "available": [], "missing": []}
    for name in wanted:
        p = ARTIFACT_DIR / name
        if not p.exists():
            out["missing"].append(name)
            continue
        out["available"].append(name)
        if name.endswith(".json"):
            import json
            out[name] = json.loads(p.read_text())
        else:
            out[name] = pd.read_csv(p).to_dict("records")
    return JSONResponse(_json_safe(out))


STATIC = Path(__file__).parent / "static"
if STATIC.exists():
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")
