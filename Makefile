SHELL          := /bin/bash
DOCKER_COMPOSE ?= docker compose
COMPOSE_FILE   := docker/docker-compose.yaml
COMPOSE        := $(DOCKER_COMPOSE) -f $(COMPOSE_FILE)
NUM_PROCS      := $(shell expr `nproc` - 1)
LIKEC4_IMAGE   ?= likec4/likec4:1.61.1
DIAGRAMS_DIR   := $(CURDIR)/docs/diagrams
DELIVERY_DIR   := $(CURDIR)/docs/delivery/diagrams
PLANTUML_IMAGE ?= plantuml/plantuml:1.2025.10
SYSML_DIR      := $(DIAGRAMS_DIR)/sysml
POETRY         ?= poetry
PYTHON         ?= python3.11
VENV           := $(CURDIR)/.venv
VENV_POETRY    := VIRTUAL_ENV=$(VENV) PATH=$(VENV)/bin:$$PATH $(POETRY)
API_HOST       ?= 127.0.0.1
API_PORT       ?= 8000
NPM            ?= npm
FRONTEND       := $(CURDIR)/frontend
FRONTEND_NPM   := $(NPM) --prefix $(FRONTEND)

##############################################################################
# Docker images
##############################################################################
.PHONY: e2eps-build ## Build the E2EPS production Docker image.
e2eps-build:
	$(COMPOSE) build --pull e2eps

.PHONY: e2eps-run ## Run the E2EPS production image locally.
e2eps-run: e2eps-build
	$(COMPOSE) run --rm e2eps

##############################################################################
# Local processes (demo, ADR-E2EPS-035)
##############################################################################
.PHONY: e2eps-install ## Install the E2EPS and its locked dependencies in the untracked repo-local .venv.
e2eps-install:
	test -x $(VENV)/bin/python || $(PYTHON) -m venv $(VENV)
	$(VENV_POETRY) install --no-interaction

.PHONY: e2eps-install-assistant ## Also install the optional Copilot SDK of the Builder scenario assistant (ADR-E2EPS-042).
e2eps-install-assistant: e2eps-install
	$(VENV_POETRY) install --no-interaction --with assistant

.PHONY: e2eps-api ## Run the E2EPS API locally with auto-reload: http://127.0.0.1:8000/docs
e2eps-api:
	$(VENV)/bin/uvicorn e2eps.api.app:create_app --factory --reload --host $(API_HOST) --port $(API_PORT)

.PHONY: local-deploy ## Install .venv and frontend/node_modules, then run the API and the frontend (ADR-E2EPS-048).
local-deploy:
	scripts/local-deploy.sh

.PHONY: e2eps-openapi ## Write the OpenAPI contract of the E2EPS study API into its ICD (docs/architecture/ICD).
e2eps-openapi:
	$(VENV)/bin/python -c "import json; from e2eps.api.app import create_app; print(json.dumps(create_app().openapi(), indent=2))" \
		> docs/architecture/ICD/e2eps-study-api/http/openapi.json

##############################################################################
# Frontend (React, Vite and TypeScript in frontend/, ADR-E2EPS-036)
##############################################################################
.PHONY: frontend-install ## Install the locked frontend packages in the untracked frontend/node_modules.
frontend-install:
	$(FRONTEND_NPM) ci --no-audit --no-fund

.PHONY: frontend-dev ## Run the frontend dev server: http://127.0.0.1:5180 (start make e2eps-api first).
frontend-dev:
	$(FRONTEND_NPM) run dev

.PHONY: frontend-lint ## Run ESLint and the TypeScript check on the frontend.
frontend-lint:
	$(FRONTEND_NPM) run lint
	$(FRONTEND_NPM) run typecheck

.PHONY: frontend-test ## Run the frontend tests with coverage (fails under 80%).
frontend-test:
	$(FRONTEND_NPM) run test:coverage

.PHONY: frontend-build ## Build the static frontend into frontend/dist.
frontend-build:
	$(FRONTEND_NPM) run build

.PHONY: frontend-check ## Run frontend lint, type check, tests and build (what CI runs).
frontend-check: frontend-lint frontend-test frontend-build

##############################################################################
# Tests
##############################################################################
.PHONY: e2eps-test-build ## Build the Docker image used for tests, lint and mypy.
e2eps-test-build:
	$(COMPOSE) build --pull e2eps_tests

.PHONY: e2eps-unit-test ## Run unit tests using pytest.
e2eps-unit-test: e2eps-test-build
	$(COMPOSE) run --rm e2eps_tests pytest -v -rsf -n $(NUM_PROCS) --dist worksteal tests libs/e2eps-perf/tests

.PHONY: e2eps-unit-test-coverage ## Run unit tests with coverage (fails under 80%) and write reports/.
e2eps-unit-test-coverage: e2eps-test-build
	mkdir -p reports
	$(COMPOSE) run --rm e2eps_tests pytest -v -n $(NUM_PROCS) --dist worksteal \
		--junitxml=reports/test-results.xml --cov=e2eps --cov=e2eps_perf --cov-report=term-missing --cov-report=xml:reports/cov.xml tests libs/e2eps-perf/tests

.PHONY: e2eps-single-test ## Run a single test (usage: make e2eps-single-test TEST="tests/test_package.py::test_name").
e2eps-single-test: e2eps-test-build
	$(COMPOSE) run --rm e2eps_tests pytest -v -rsf $(TEST)

##############################################################################
# Static analysis
##############################################################################
.PHONY: e2eps-mypy ## Run mypy.
e2eps-mypy: e2eps-test-build
	$(COMPOSE) run --rm e2eps_tests mypy --config-file=./mypy.ini src tests libs/e2eps-perf/src libs/e2eps-perf/tests

.PHONY: e2eps-lint ## Run ruff check and format check.
e2eps-lint: e2eps-test-build
	$(COMPOSE) run --rm e2eps_tests bash -c "ruff check src tests libs && ruff format --check src tests libs"

.PHONY: e2eps-check ## Run lint, mypy and unit tests with coverage (what CI runs).
e2eps-check: e2eps-lint e2eps-mypy e2eps-unit-test-coverage

##############################################################################
# C4 diagrams (LikeC4, sources in docs/diagrams)
##############################################################################
.PHONY: c4-start ## Start the LikeC4 live-reload server in background: http://localhost:5173
c4-start:
	$(COMPOSE) up -d likec4

.PHONY: c4-stop ## Stop the LikeC4 server.
c4-stop:
	$(COMPOSE) down

.PHONY: c4-logs ## Tail the LikeC4 server logs.
c4-logs:
	$(COMPOSE) logs -f likec4

.PHONY: c4-preview ## Run the LikeC4 live-reload server in the foreground.
c4-preview:
	docker run --rm -v "$(DIAGRAMS_DIR):/data" -e CHOKIDAR_USEPOLLING=1 -e CHOKIDAR_INTERVAL=200 \
		-p 5173:5173 -p 24678:24678 --init $(LIKEC4_IMAGE) start --no-use-dot --host 0.0.0.0

.PHONY: c4-validate ## Validate the C4 model (fails on syntax/semantic errors).
c4-validate:
	docker run --rm -v "$(DIAGRAMS_DIR):/data" $(LIKEC4_IMAGE) validate --no-layout

.PHONY: c4-build ## Build the static LikeC4 site into docs/diagrams/dist and fail on layout errors.
c4-build:
	set -o pipefail; docker run --rm -v "$(DIAGRAMS_DIR):/data" \
		--tmpfs /usr/local/lib/node_modules/likec4/node_modules/.vite/:rw,noexec,nosuid,size=64m \
		$(LIKEC4_IMAGE) build --no-use-dot -o dist 2>&1 | tee /tmp/likec4-build.log; \
	! grep -q "Fail layout view" /tmp/likec4-build.log

.PHONY: c4-export ## Export all views as PNG into docs/diagrams/assets.
c4-export:
	docker run --rm -v "$(DIAGRAMS_DIR):/data" $(LIKEC4_IMAGE) export png -t 30 --no-use-dot --outdir assets

.PHONY: c4-export-mermaid ## Export all views as Mermaid into docs/diagrams/assets.
c4-export-mermaid:
	docker run --rm -v "$(DIAGRAMS_DIR):/data" $(LIKEC4_IMAGE) gen mermaid -t 30 --no-use-dot --outdir assets

##############################################################################
# Delivery diagrams (simplified LikeC4 model in docs/delivery/diagrams, ADR-E2EPS-049)
##############################################################################
.PHONY: delivery-c4-preview ## Preview the delivery diagrams: http://localhost:5174
delivery-c4-preview:
	docker run --rm -v "$(DELIVERY_DIR):/data" -e CHOKIDAR_USEPOLLING=1 -e CHOKIDAR_INTERVAL=200 \
		-p 5174:5174 --init $(LIKEC4_IMAGE) start --no-use-dot --host 0.0.0.0 --port 5174

.PHONY: delivery-c4-validate ## Validate the delivery diagrams model.
delivery-c4-validate:
	docker run --rm -v "$(DELIVERY_DIR):/data" $(LIKEC4_IMAGE) validate --no-layout

.PHONY: delivery-c4-build ## Build the delivery diagrams site into docs/delivery/diagrams/dist and fail on layout errors.
delivery-c4-build:
	set -o pipefail; docker run --rm -v "$(DELIVERY_DIR):/data" \
		--tmpfs /usr/local/lib/node_modules/likec4/node_modules/.vite/:rw,noexec,nosuid,size=64m \
		$(LIKEC4_IMAGE) build --no-use-dot -o dist 2>&1 | tee /tmp/likec4-delivery-build.log; \
	! grep -q "Fail layout view" /tmp/likec4-delivery-build.log

.PHONY: delivery-c4-export ## Export the delivery views as PNG into docs/delivery/diagrams/assets (workflows as sequence diagrams).
delivery-c4-export:
	docker run --rm -v "$(DELIVERY_DIR):/data" $(LIKEC4_IMAGE) export png -t 30 --no-use-dot --sequence --outdir assets
	docker run --rm -v "$(DELIVERY_DIR):/data" --entrypoint sh $(LIKEC4_IMAGE) \
		-c "rm -f /data/assets/index.png && chown -R $$(id -u):$$(id -g) /data/assets"

##############################################################################
# SysML diagrams (PlantUML, sources in docs/diagrams/sysml, ADR-E2EPS-044)
##############################################################################
.PHONY: sysml-build ## Render the SysML diagrams to PNG and SVG in docs/diagrams/sysml/out (fails on syntax errors).
sysml-build:
	docker run --rm -u "$$(id -u):$$(id -g)" -e JAVA_TOOL_OPTIONS=-Duser.home=/tmp -v "$(SYSML_DIR):/data" -w /data $(PLANTUML_IMAGE) \
		-failfast2 -tpng -o out e2eps-*.puml
	docker run --rm -u "$$(id -u):$$(id -g)" -e JAVA_TOOL_OPTIONS=-Duser.home=/tmp -v "$(SYSML_DIR):/data" -w /data $(PLANTUML_IMAGE) \
		-tsvg -o out e2eps-*.puml

##############################################################################
# Submission package (ADR-E2EPS-046)
##############################################################################
SUBMISSION_DIR  := $(CURDIR)/dist/submission
SUBMISSION_NAME := E2EConstellationPerformanceSimulator

.PHONY: submission-zip ## Zip SUBMISSION.md, delivery/, session/ and a clean clone with git history into dist/submission (needs a clean tree).
submission-zip:
	@test -z "$$(git status --porcelain)" || { echo "Commit or stash your changes first: the ZIP must match a commit."; exit 1; }
	rm -rf "$(SUBMISSION_DIR)" && mkdir -p "$(SUBMISSION_DIR)"
	git clone -q --no-hardlinks --single-branch --branch "$$(git branch --show-current)" "$(CURDIR)" "$(SUBMISSION_DIR)/$(SUBMISSION_NAME)"
	git -C "$(SUBMISSION_DIR)/$(SUBMISSION_NAME)" remote set-url origin "$$(git remote get-url origin)"
	git -C "$(SUBMISSION_DIR)/$(SUBMISSION_NAME)" gc -q --aggressive --prune=now
	cp "$(CURDIR)/docs/development/SUBMISSION.md" "$(SUBMISSION_DIR)/SUBMISSION.md"
	cp -r "$(SUBMISSION_DIR)/$(SUBMISSION_NAME)/docs/delivery" "$(SUBMISSION_DIR)/delivery"
	mkdir -p "$(SUBMISSION_DIR)/session"
	cp "$(CURDIR)/docs/development/session-report.md" "$(CURDIR)/docs/development/prompt-log.md" "$(SUBMISSION_DIR)/session/"
	cp "$(CURDIR)/docs/development/README.md" "$(SUBMISSION_DIR)/session/README.md"
	cd "$(SUBMISSION_DIR)" && python3 -m zipfile -c "$(SUBMISSION_NAME)-$$(git -C "$(CURDIR)" rev-parse --short HEAD).zip" \
		SUBMISSION.md delivery session "$(SUBMISSION_NAME)"
	cd "$(SUBMISSION_DIR)" && rm -rf "$(SUBMISSION_NAME)" delivery session SUBMISSION.md
	@ls -lh "$(SUBMISSION_DIR)"/*.zip

##############################################################################
# Help
##############################################################################
.PHONY: help
help:
	@grep -E '^.PHONY:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	awk 'BEGIN {FS = ".PHONY:|##"}; {printf "\033[36m%s\033[0m %s\n", $$2, $$3}'

.DEFAULT_GOAL := help
