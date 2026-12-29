.PHONY: install lint test demo clean

install:
	pip install -r requirements-dev.txt

lint:
	ruff check .

test:
	pytest

demo:
	python -m patrol examples/patrol.example.yaml

clean:
	rm -rf .pytest_cache .ruff_cache __pycache__ patrol/__pycache__ tests/__pycache__
