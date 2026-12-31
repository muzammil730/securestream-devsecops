# SecureStream Monitoring Runbook

## Start monitoring

Command: docker compose --profile monitoring up -d --build --wait

## Local interfaces

- Application: http://localhost:8080
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093

Grafana credentials are stored in the ignored local environment file.

## Dashboard

SecureStream Operations is automatically provisioned with
ten panels, covering all six mandatory monitoring metrics.

## Alert rules

- API unavailable for 30 seconds: Critical
- Worker unavailable for 30 seconds: Critical
- Queue backlog above 20 jobs for one minute: Warning
- API server error rate above 5%: Critical
- Repeated unauthorized access: Warning
- Abnormal API request volume: Warning
- Two consecutive frontend journey failures: Critical
- Synthetic monitor unavailable or stale: Critical

## Synthetic monitoring

Playwright executes real browser login and generation
submission every 60 seconds using dedicated test accounts.

It validates HTTP 202, job ID and frontend job history.
Synthetic account rotation protects normal user credits.

## Incident drill

Command: bash scripts/frontend-incident-drill.sh

An intentionally incorrect frontend API URL was deployed.

- Initial detection time: 114.94 seconds
- Final verified detection time: 158.16 seconds
- Required detection limit: 300 seconds
- Backend remained healthy
- Original image restored
- Browser journey recovered
- Prometheus incident alert resolved

Both initial and corrected test evidence are retained
under docs/evidence/.

## Investigation workflow

1. Review Prometheus and Alertmanager.
2. Identify the affected service.
3. Inspect structured JSON logs.
4. Correlate request ID and job ID.
5. Review dependencies and recent deployments.
6. Restore a verified release if necessary.
7. Verify synthetic recovery.

## Limitations

Monitoring is local and does not provide independent
external-region availability checks.

Alertmanager uses a local receiver. External email
and SMS notifications are not configured.

Synthetic monitoring verifies generation submission.
Worker and job metrics cover background processing.

Alert thresholds require calibration with representative
production workloads.
