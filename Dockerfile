# Review AI web app: container image for a server deployment. Build from this folder:
#   docker build -t review-web-app .
#   docker run --rm -p 8501:8501 review-web-app
# Requirements for the server (sign-in, HTTPS, WebSocket, memory, data handling): docs/deployment.md.
# Local use does not need this file: `uv run streamlit run app.py` still listens on localhost only.

# uv only provides the installer binary; versions are pinned so that a rebuild gives the same image.
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv

FROM python:3.14-slim AS build
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv
WORKDIR /app
# Dependencies first (cached layer), exactly as locked in uv.lock; no dev tools (pytest, ruff).
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev
COPY .streamlit ./.streamlit
COPY app.py ./
COPY review_app ./review_app

FROM python:3.14-slim
RUN useradd --system --uid 10001 --create-home app
WORKDIR /app
COPY --from=build /app /app
# Environment variables override .streamlit/config.toml: inside a container the app must listen on all interfaces.
# Everything else in config.toml (25 MB upload limit, XSRF protection, no usage statistics) stays in force.
# STREAMLIT_BROWSER_SERVER_ADDRESS: set it at deploy time to the host name users open (e.g. reviewai.example.internal).
# Streamlit checks the browser's origin against it; with it unset Streamlit asks an outside service for the public IP.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_SERVER_ADDRESS=localhost \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
USER app
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"]
CMD ["streamlit", "run", "app.py"]
