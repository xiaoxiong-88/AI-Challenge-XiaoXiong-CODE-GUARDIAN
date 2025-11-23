```makefile
.PHONY: help install dev test lint format clean docker-up docker-down run

help:
	@echo "Code-Guardian Development Commands"
	@echo "===================================="
	@echo "make install      - Install dependencies"
	@echo "make dev          - Install dev dependencies"
	@echo "make test         - Run tests"
	@echo "make test-cov     - Run tests with coverage"
	@echo "make lint         - Run linters"
	@echo "make format       - Format code"
	@echo "make clean        - Clean up"
	@echo "make run-api      - Run API server"
	@echo "make run-ui       - Run Streamlit UI"
	@echo "make docker-up    - Start docker-compose services"
	@echo "make docker-down  - Stop docker-compose services"
	@echo "make db-init      - Initialize database"

install:
	pip install -r requirements.txt

dev:
	pip install -r requirements.txt
	pip install pytest pytest-asyncio pytest-cov black flake8 mypy

test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=. --cov-report=html --cov-report=term

lint:
	flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
	mypy . --ignore-missing-imports

format:
	black . --line-length=100

clean:
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete
	find . -type d -name '*.egg-info' -delete
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	rm -rf .coverage

run-api:
	python app.py

run-ui:
	streamlit run streamlit_ui.py

run-all: run-api & run-ui

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

db-init:
	python -c "from storage.database import init_db; init_db(); print('Database initialized')"

db-shell:
	docker-compose exec postgres psql -U code_guardian -d code_guardian

migrate:
	alembic upgrade head

requirements-freeze:
	pip freeze > requirements.txt
