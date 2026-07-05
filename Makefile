.PHONY: setup run docker-up docker-app-up docker-down ingest eval eval-gate test lint clean prod-up prod-down prod-logs prod-check prod-eval-gate prod-migrate

setup:
	python -m venv .venv
	. .venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt -r requirements-dev.txt

run:
	uvicorn src.api:app --reload

docker-up:
	docker compose up -d qdrant postgres

docker-app-up:
	docker compose --profile app up -d --build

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

prod-up:
	docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build

prod-down:
	docker compose -f docker-compose.prod.yml --env-file .env.production down

prod-logs:
	docker compose -f docker-compose.prod.yml --env-file .env.production logs -f api

prod-migrate:
	docker compose -f docker-compose.prod.yml --env-file .env.production exec api python -m scripts.db_migrate

prod-check:
	docker compose -f docker-compose.prod.yml --env-file .env.production ps
	python -m scripts.production_check

prod-eval-gate:
	python -m scripts.ci_eval_gate --save
