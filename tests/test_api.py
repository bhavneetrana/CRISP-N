"""API behaviour, including what it must refuse to do."""
import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


def _app(monkeypatch, model_path: Path | None):
    monkeypatch.setenv("CRISPN_MODEL",
                       str(model_path) if model_path else "/nonexistent.joblib")
    for m in [k for k in sys.modules if k.startswith("crispn")]:
        sys.modules.pop(m, None)
    spec = importlib.util.spec_from_file_location(
        "crispn_api_test", ROOT / "api" / "main.py")
    mod = importlib.util.module_from_spec(spec)
    # Register before executing: api/main.py uses `from __future__ import
    # annotations`, so Pydantic resolves the response models' annotations by
    # looking the module up in sys.modules. Without this the TypeAdapter is
    # never fully defined and every request raises.
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_reports_missing_model_instead_of_inventing_a_certificate(monkeypatch):
    mod = _app(monkeypatch, None)
    with TestClient(mod.app) as client:
        h = client.get("/api/health").json()
        assert h["status"] == "model_missing"
        r = client.post("/api/certify", json={
            "region": "Eastern-IGP", "n_rate_kg_ha": 160})
        assert r.status_code == 503


def test_rejects_invalid_input(monkeypatch):
    mod = _app(monkeypatch, None)
    with TestClient(mod.app) as client:
        for bad in ({"region": "X", "n_rate_kg_ha": -5},
                    {"region": "X", "n_rate_kg_ha": 900},
                    {"n_rate_kg_ha": 150},
                    {"region": "X", "n_rate_kg_ha": 150,
                     "variety_type": "space_rice"}):
            assert client.post("/api/certify", json=bad).status_code == 422


@pytest.mark.skipif(
    not (ROOT / "artifacts" / "crispn_model.joblib").exists(),
    reason="no trained bundle; run scripts/train.py first")
def test_certificate_is_well_formed(monkeypatch):
    mod = _app(monkeypatch, ROOT / "artifacts" / "crispn_model.joblib")
    with TestClient(mod.app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        meta = client.get("/api/metadata").json()
        region = meta["provenance"]["regions"][0]

        c = client.post("/api/certify", json={
            "region": region, "variety_type": "hybrid", "n_rate_kg_ha": 175,
            "soil_oc": 0.6, "soil_ph": 7.0, "rainfall_mm": 1100,
        }).json()

        assert 0.0 <= c["cmsr"] <= 0.5
        assert c["nitrogen_withdrawn_kg_ha"] + c["nitrogen_retained_kg_ha"] \
            == pytest.approx(175, rel=1e-6)
        assert c["ladder"] and all("certified" in r for r in c["ladder"])
        assert c["provenance"]["data_source"] in {"real", "synthetic"}
        # A synthetic-trained model must say so.
        if c["provenance"]["data_source"] == "synthetic":
            assert any("synthetic" in w for w in c["warnings"])


@pytest.mark.skipif(
    not (ROOT / "artifacts" / "crispn_model.joblib").exists(),
    reason="no trained bundle")
def test_unknown_region_warns_rather_than_failing_silently(monkeypatch):
    mod = _app(monkeypatch, ROOT / "artifacts" / "crispn_model.joblib")
    with TestClient(mod.app) as client:
        c = client.post("/api/certify", json={
            "region": "Narnia", "n_rate_kg_ha": 150}).json()
        assert any("not in training" in w for w in c["warnings"])
