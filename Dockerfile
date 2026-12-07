FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app


RUN groupadd --gid 1000 nightops \
    && useradd --uid 1000 --gid 1000 --create-home nightops \
    && mkdir -p /app/reports /app/logs \
    && chown -R nightops:nightops /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=nightops:nightops app/ ./app/

USER nightops

ENTRYPOINT ["python", "-m", "app.main"]
