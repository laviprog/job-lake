.PHONY: help lint format typecheck test coverage check

help:
	@echo "Targets:"
	@echo "  lint       Run ruff check"
	@echo "  format     Run ruff format"
	@echo "  typecheck  Run ty check"
	@echo "  test       Run test suite"
	@echo "  coverage   Run test suite with coverage report"
	@echo "  check      Run lint, typecheck and tests"

lint:
	uv run ruff check .

format:
	uv run ruff format .

typecheck:
	uv run ty check

test:
	uv run pytest

coverage:
	uv run pytest --cov --cov-report=term-missing

check: lint typecheck test
