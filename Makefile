.PHONY: help install test lint pipeline quick train serve docker clean

help:
	@echo "install   install the package with dev extras"
	@echo "quick     fast smoke run of the pipeline"
	@echo "pipeline  full pipeline incl. transfer + confounding sweep"
	@echo "train     fit and persist a model bundle for serving"
	@echo "serve     run the API + web UI on :8000"
	@echo "test      run the test suite"
	@echo "lint      ruff check"
	@echo "web       build the React front end"
	@echo "export    export the model for the browser, and verify parity"

install:
	pip install -e ".[dev]"

quick:
	python scripts/run_pipeline.py --quick

pipeline:
	python scripts/run_pipeline.py

train:
	python scripts/train.py --out artifacts/crispn_model.joblib

serve:
	uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest

lint:
	ruff check src api scripts tests

cd-web = cd web &&

web:
	cd web && npm install && npm run build

export:
	python scripts/export_web_model.py
	python scripts/verify_web_model.py

clean:
	rm -rf artifacts/* artifacts_full/* .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -exec rm -rf {} +
