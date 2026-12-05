.PHONY: help sync lint test test-integration smoke graph run docker clean

help:
	@echo "make sync             install dependencies"
	@echo "make lint             ruff check + format check"
	@echo "make test             unit tests (no network)"
	@echo "make test-integration real-LLM graph tests (needs OPENCODE_API_KEY)"
	@echo "make smoke            manual 2-scenario graph smoke test"
	@echo "make graph            print the LangGraph structure as Mermaid"
	@echo "make run              start the FastAPI webhook service"
	@echo "make docker           build the container image"

sync:
	uv sync

lint:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run pytest

test-integration:
	RUN_INTEGRATION=1 uv run pytest -m integration -v

smoke:
	uv run python -m scripts.smoke_graph

graph:
	uv run python -m scripts.show_graph

run:
	uv run uvicorn src.api.main:app --host 0.0.0.0 --port 8080

docker:
	docker build -t pr-control-agents .

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache
