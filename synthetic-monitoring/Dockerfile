FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    HOME=/home/monitor

WORKDIR /srv/monitor

RUN pip install --no-cache-dir \
    playwright==1.51.0 \
    prometheus-client==0.21.1 \
    && playwright install --with-deps --only-shell chromium \
    && chmod -R a+rX /ms-playwright \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home monitor

COPY --chown=10001:10001 monitor.py .

USER 10001

EXPOSE 9200

CMD ["python", "monitor.py"]
