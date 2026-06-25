.PHONY: install mcp review test lint

install:
	poetry install

mcp:
	poetry run python -m tcawheel.mcp_server

review:
	poetry run python scripts/run_review.py --strategy EU_lowtouch_wheel

test:
	poetry run pytest -q

lint:
	poetry run ruff check src tests && poetry run mypy src
