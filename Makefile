.PHONY: install test lint typecheck ml-run sample-pdfs up down

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

test:
	cd backend && pytest --cov=app --cov-report=term-missing

lint:
	cd backend && ruff check app tests scripts
	cd frontend && npm run lint

typecheck:
	cd backend && mypy app
	cd frontend && npm run typecheck

sample-pdfs:
	cd backend && python scripts/generate_sample_pdfs.py --output-dir ../sample_reports

ml-run:
	cd backend && python -m app.ml.pipeline

up:
	docker compose up --build -d

down:
	docker compose down
