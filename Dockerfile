FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 VOICEAGENTS_ROOT=/app
COPY pyproject.toml README.md ./
COPY src ./src
COPY config ./config
COPY results ./results
RUN pip install --no-cache-dir .
RUN useradd --create-home agent
USER agent
EXPOSE 8080
# One worker: call sessions live in memory (production: a shared store such as Redis).
CMD ["uvicorn", "voiceagents.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
