.PHONY: help install up down logs rebuild api streamlit test lint format

help:
	@echo "PRISM-AEW"
	@echo ""
	@echo "Targets:"
	@echo "  install   Install Python deps (local)"
	@echo "  up        Start docker compose"
	@echo "  down      Stop docker compose"
	@echo "  logs      Tail docker compose logs"
	@echo "  rebuild   Rebuild docker images"
	@echo "  api       Run API locally (uvicorn)"
	@echo "  streamlit Run Streamlit locally"
	@echo "  test      Run tests"
	@echo "  lint      Run ruff"
	@echo "  format    Run black"

install:
	pip install -r requirements.txt

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

rebuild:
	docker compose build --no-cache

api:
	uvicorn prism_aew.api.main:app --host 0.0.0.0 --port 8000

streamlit:
	streamlit run prism_aew/ui/streamlit_app.py --server.port=8501 --server.address=0.0.0.0

test:
	pytest -q

lint:
	ruff check .

format:
	black .
