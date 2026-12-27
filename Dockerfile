# renovate: datasource=github-releases depName=astral-sh/uv
ARG UV_VERSION=0.14.0
ARG PYTHON=3.15

# "t" of the free-threaded build, as 3.15t, "pypy" of PyPy, as pypy3.12, or
# nothing: the name of the stage of the base, of which only that one is built
ARG BUILD=${PYTHON//3.??/}

FROM ghcr.io/astral-sh/uv:${UV_VERSION}-python${PYTHON}-trixie-slim AS base

# The image of uv has no variant of these, so uv installs them
FROM ghcr.io/astral-sh/uv:${UV_VERSION}-trixie-slim AS managed
ARG PYTHON
ENV UV_PYTHON_INSTALL_DIR=/opt/pyjoyment/python
RUN uv python install --no-bin --no-cache "$PYTHON"

FROM managed AS baset
FROM managed AS basepypy

# DL3006 "Always tag the version of an image explicitly": it is a stage
# hadolint ignore=DL3006
FROM base${BUILD}
ARG PYTHON

# uv takes neither the free-threaded build nor PyPy unless it is asked for them,
# and would download CPython
ENV UV_CACHE_DIR=/opt/pyjoyment/cache \
    UV_PROJECT_ENVIRONMENT=/opt/pyjoyment/venv \
    UV_PYTHON=${PYTHON} \
    VIRTUAL_ENV=/opt/pyjoyment/venv \
    PATH=/opt/pyjoyment/venv/bin:$PATH

# One RUN, as the files of the environment are hard links to the ones of the
# cache, which only one layer keeps. "uv pip compile" leaves the index in the
# cache, which "uv sync" of a lock does not read, for the scripts without a
# lock. A pod with runAsUser writes to the cache, so it is for every user, but for
# the files that are those of the environment, with more than one link.
COPY pyproject.toml uv.lock /tmp/build/
RUN uv sync --project /tmp/build --locked --no-dev --compile-bytecode \
    && uv pip compile --quiet --output-file /dev/null /tmp/build/pyproject.toml \
    && rm -rf /tmp/build \
    && find "$UV_CACHE_DIR" -type d -exec chmod a+rwx {} + \
    && find "$UV_CACHE_DIR" -type f -links 1 -exec chmod a+rw {} +

# The environment of an application is on another volume than the cache
ENV UV_LINK_MODE=copy \
    PYJO_MODE=production \
    PORT=3000

WORKDIR /app
EXPOSE 3000

# The file of a secret of Cloud Run passes for a terminal, so "python app.py" would run it line by line, as the
# interactive interpreter does, which ends a function at its first empty line; "-m" imports it
CMD ["python", "-m", "app", "prefork"]
