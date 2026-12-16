###################### Common Virtual Environment Base ########################
ARG CONTAINER_REGISTRY=""

FROM ${CONTAINER_REGISTRY}python:3.11-bookworm AS venv-base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_VERSION=1.8.5 \
    DEBIAN_FRONTEND=noninteractive \
    E2EPS_WORKING_DIR=/opt/e2eps

RUN pip install poetry==$POETRY_VERSION

########################### Requirements Build ################################
FROM venv-base AS e2eps-build

WORKDIR $E2EPS_WORKING_DIR

COPY pyproject.toml poetry.lock README.md ./
COPY libs libs
RUN poetry install --only main --no-interaction --no-ansi --no-root

##################### Test Requirements Build #################################
FROM e2eps-build AS e2eps-test-req-build

RUN poetry install --only test --no-interaction --no-ansi --no-root

############################## Test Image #####################################
FROM ${CONTAINER_REGISTRY}python:3.11-slim-bookworm AS e2eps-test

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VIRTUAL_ENV=/opt/e2eps/.venv \
    PYTHONPATH=/app/src:/app/libs/e2eps-perf/src

ENV PATH="$VIRTUAL_ENV/bin:$PATH"

COPY --from=e2eps-test-req-build /opt/e2eps/.venv /opt/e2eps/.venv

WORKDIR /app

COPY pyproject.toml mypy.ini .ruff.toml ./
COPY src src
COPY libs libs
COPY tests tests
COPY frontend/public/examples frontend/public/examples

############################ Production Image #################################
FROM ${CONTAINER_REGISTRY}python:3.11-slim-bookworm AS e2eps-prod

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    VIRTUAL_ENV=/opt/e2eps/.venv \
    PYTHONPATH=/app/src

ENV PATH="$VIRTUAL_ENV/bin:$PATH"

RUN addgroup --system app && adduser --system --group app && mkdir /app && chown app:app /app

COPY --from=e2eps-build /opt/e2eps/.venv /opt/e2eps/.venv

WORKDIR /app

COPY --chown=app:app src src

USER app

CMD ["python", "-c", "import e2eps; print(e2eps.__version__)"]
