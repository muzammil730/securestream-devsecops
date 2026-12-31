FROM python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv/app

COPY requirements.lock.txt .

RUN pip install --no-cache-dir -r requirements.lock.txt

RUN groupadd --gid 10001 appuser && \
    useradd --uid 10001 --gid 10001 \
    --create-home appuser

COPY --chown=10001:10001 app/ ./app/

COPY --chown=10001:10001 frontend/ ./frontend/

COPY --chown=10001:10001 worker/ ./worker/

RUN install -d -m 0700 -o 10001 -g 10001 /srv/app/outputs

USER 10001:10001

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
