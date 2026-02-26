# CineTaste Makefile
.PHONY: help cinemapark karofilm flow test test-cov lint clean install

help:
	@echo "CineTaste Commands:"
	@echo "  make cinemapark  - Run for Синемапарк"
	@echo "  make karofilm    - Run for Каро Фильм"
	@echo "  make flow        - Run flows/latest"
	@echo "  make test        - Run tests"
	@echo "  make clean       - Clean cache"

cinemapark:
	@PYTHONPATH=src .venv/bin/python3 scripts/run_cinemapark.py

karofilm:
	@PYTHONPATH=src .venv/bin/python3 scripts/run_karofilm.py

flow:
	@PYTHONPATH=src .venv/bin/python3 scripts/run_flow.py

test:
	@PYTHONPATH=src .venv/bin/python3 -m pytest tests/ -v

test-cov:
	@PYTHONPATH=src .venv/bin/python3 -m pytest tests/ -v --cov=src/cinetaste_v2 --cov-fail-under=80

lint:
	@PYTHONPATH=src .venv/bin/python3 -m ruff check src/

clean:
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@rm -rf .pytest_cache .coverage htmlcov 2>/dev/null || true
	@echo "🧹 Cleaned!"

install:
	@.venv/bin/pip install -e . && .venv/bin/pip install -r requirements-dev.txt
	@echo "📦 Installed!"
