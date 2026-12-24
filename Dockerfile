FROM postgres:16-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends python3-venv \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml ./
COPY erasure/ erasure/
RUN python3 -m venv /opt/erasure && /opt/erasure/bin/pip install --no-cache-dir ".[public]"
COPY demo/ demo/
USER postgres
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8766
# The Python entry point provisions its own short-lived cluster, ignoring PGDATA.
ENTRYPOINT ["/opt/erasure/bin/python", "-m", "demo.public"]
