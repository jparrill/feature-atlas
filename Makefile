# Feature Atlas — offline build & test entry points.
# All targets must work without network access.

.PHONY: build test

build: ## Prepare and validate the executable application (offline)
	python3 -m py_compile app/*.py checks/*.py tests/*.py
	python3 -m unittest discover -s tests -p "test_release.py" -q
	@test -f Containerfile
	@test -f app/static/app.js
	@test -f app/static/app.css
	@echo "build OK"

test: ## Run the available test suite (offline)
	python3 -m unittest discover -s tests -p "test_*.py" -v
