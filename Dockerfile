FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir -e ".[dev]" 2>/dev/null || pip install --no-cache-dir .

# Copy source
COPY . .

# Create data directory
RUN mkdir -p data

# Expose ports
EXPOSE 8000 8501

# Default: run API server
CMD ["python", "-m", "agentflow.api.server"]
