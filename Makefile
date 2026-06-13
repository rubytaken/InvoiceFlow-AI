.PHONY: setup test lint sample-data train demo api dashboard docker-up docker-down

setup:
	python -m pip install -r requirements-dev.txt

test:
	python -m pytest -q

lint:
	python -m ruff check app dashboard scripts tests

sample-data:
	python scripts/generate_synthetic_invoices.py

train:
	python -m app.ml.train_document_classifier

demo:
	python scripts/run_demo.py

api:
	python -m uvicorn app.main:app --reload

dashboard:
	python -m streamlit run dashboard/streamlit_app.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down
