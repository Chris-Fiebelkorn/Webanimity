.PHONY: install test demo serve

install:
	python3 -m pip install -e ".[dev]"

test:
	python3 -m pytest

demo:
	tentacles demo

serve:
	tentacles serve
