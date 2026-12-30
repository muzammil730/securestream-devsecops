# Deployment and Rollback Runbook

## Fresh installation

Prerequisites: Git, Docker Engine, Docker Compose, Python 3.

Run:

    bash scripts/deploy.sh

Application URL: http://localhost:8080

The bootstrap script generates local secrets if .env is absent.
Existing secrets are preserved.

## Verify deployment

    docker compose ps
    curl -fsS http://localhost:8080/healthz

## Save a working release

    bash scripts/snapshot-release.sh v0.3.1

## Roll back application images

    bash scripts/rollback.sh v0.3.1

Ensure the selected release exists locally and remains compatible
with the current database schema and infrastructure configuration.

Drain active jobs where practical before changing worker versions.

## Reproduce the rollback drill

On the appropriate baseline version, deploy the stack and save
the v0.3.1 release before building the alternate test image.

    docker build --label org.opencontainers.image.version=rollback-drill -t securestream-api:rollback-drill .
    bash scripts/rollback-drill.sh

## Verify clean deployment

    bash scripts/clean-deploy-test.sh

This starts an isolated temporary Compose project on port 18080.

## Data safety and limitations

- Never use docker compose down -v on the main application.
- Preserve PostgreSQL, Redis and private output volumes.
- Rollback restores application images, not database schemas.
- Release snapshots depend on retained local Docker images.
- Local HTTP deployment is not a production TLS deployment.

## Verified evidence

- docs/evidence/phase3-rollback.txt
- docs/evidence/phase3-rollback-initial-failure.txt
- docs/evidence/phase3-clean-deployment.txt
