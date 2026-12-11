# MapleCart revenue & retention warehouse. Run `make help` for the targets.
# Recipes are single commands so they work in both sh (Linux/macOS, CI) and cmd (Windows).

PY = uv run python -m retention_bi

.PHONY: help setup data sample run export report test lint format dashboard down clean

help:
	@echo setup     - install Python dependencies and start PostgreSQL in Docker
	@echo data      - generate the full mock dataset into data/raw
	@echo sample    - regenerate the small committed sample in data/sample
	@echo run       - generate data, load it, and build the warehouse
	@echo export    - export the star schema and KPI tables to CSV for Power BI and Streamlit
	@echo report    - build the public case study: site/index.html and its PDF (needs Chrome or Edge)
	@echo test      - run tests, including data-quality checks against the database
	@echo lint      - check code style with ruff
	@echo dashboard - start the Streamlit dashboard
	@echo down      - stop the database container
	@echo clean     - delete generated data and caches

setup:
	uv sync --all-groups
	docker compose up -d --wait

data:
	$(PY).generate --seed 42 --scale 1.0 --out data/raw

sample:
	$(PY).generate --seed 42 --scale 0.2 --out data/sample

run: data
	$(PY).pipeline --source data/raw

export:
	$(PY).export

report:
	$(PY).report

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff format .
	uv run ruff check --fix .

dashboard:
	uv run streamlit run app/streamlit_app.py

down:
	docker compose down

clean:
	$(PY).clean
