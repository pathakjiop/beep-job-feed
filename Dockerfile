FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN python -m pip install --no-cache-dir \
        fastapi==0.115.12 \
        uvicorn==0.34.2 \
    && useradd --create-home --uid 10001 app

COPY --chown=app:app api.py ./
COPY --chown=app:app jobfeed ./jobfeed
COPY --chown=app:app data/jobs.json ./data/jobs.json

USER app
EXPOSE 8000

CMD ["python", "-m", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
