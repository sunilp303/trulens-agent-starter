# TruLens starter — task runner.
#
# On Windows: install GNU make via `choco install make` or use the python -m
# commands directly (documented in README.md / HOW-TO-USE.md).

PROVIDER ?= openai
Q ?= What is the current market cap of Microsoft?

.PHONY: install run dashboard eval test lint clean

install:
	pip install -e ".[$(PROVIDER),tools,dev]"

run:
	python -m trulens_starter.app "$(Q)"

dashboard:
	python -m trulens_starter.dashboard

eval:
	python -m trulens_starter.app --batch

test:
	pytest tests/ -q

lint:
	ruff check src/ tests/

clean:
	python -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in ['data', '.pytest_cache', '.ruff_cache', 'build', 'dist']]; [p.unlink() for p in pathlib.Path('.').rglob('*.pyc')]"
