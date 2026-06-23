# ────────────────────────────────────────────────────────────
# Multi-Agent SDLC Platform — Docker image
# Build:  docker build -t sdlc-api -f docker/Dockerfile .
# Run:    docker-compose up
# ────────────────────────────────────────────────────────────

FROM python:3.12-slim

# Set working directory inside the container
WORKDIR /app

# Install system-level dependencies for asyncpg (PostgreSQL driver)
RUN apt-get update \
    && apt-get install -y gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency manifest AND readme (hatchling requires readme during install)
COPY pyproject.toml README.md ./

# Install Python packages (including dev extras for tests)
RUN pip install --no-cache-dir -e ".[dev]"

# Copy application source
COPY . .

# Expose the API port
EXPOSE 8000

# Default command: run the API server
# Override in docker-compose for development (adds --reload)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
