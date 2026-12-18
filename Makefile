.PHONY: install up down logs demo test api

install:
	pip install -e ".[dev]"

up:
	docker compose up -d

down:
	docker compose down -v

logs:
	docker compose logs -f neo4j

demo:
	PYTHONPATH=src python3 -m neo4j_intelligence.cli demo

seed-neo4j:
	PYTHONPATH=src python3 -m neo4j_intelligence.cli seed --uri bolt://localhost:7687 --user neo4j --password neo4j_enterprise_dev

api:
	PYTHONPATH=src uvicorn neo4j_intelligence.api:app --host 0.0.0.0 --port 8080 --reload

test:
	PYTHONPATH=src pytest -v
