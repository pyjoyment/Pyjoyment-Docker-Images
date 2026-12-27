# renovate: datasource=github-releases depName=astral-sh/uv
ARG UV_VERSION=0.14.0
ARG PYTHON=3.15

FROM ghcr.io/astral-sh/uv:${UV_VERSION}-python${PYTHON}-trixie-slim

ENV UV_CACHE_DIR=/opt/pyjoyment/cache \
    UV_PROJECT_ENVIRONMENT=/opt/pyjoyment/venv \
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
CMD ["python", "app.py", "prefork"]
