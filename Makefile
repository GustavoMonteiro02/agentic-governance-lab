.PHONY: setup run docker-up docker-down ingest eval eval-gate test lint clean

setup:
	python -m venv .venv
	. .venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt -r requirements-dev.txt

run:
	uvicorn src.api:app --reload

docker-up:
	docker compose up --build

docker-down:
	docker compose down

ingest:
	python -m scripts.download_sources
	python -m scripts.ingest_rag

eval:
	python -m scripts.run_evals

eval-gate:
	python -m scripts.ci_eval_gate --save

test:
	pytest -q

clean:
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete
