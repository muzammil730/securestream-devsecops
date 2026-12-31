# SecureStream — DevSecOps Video Generation Studio

A local DevSecOps assessment project demonstrating secure asynchronous
video generation, credit safety, infrastructure automation,
observability, performance optimization and release governance.

**Developed by:** Muzammil Ansari

## Key features

- User registration and JWT authentication.
- Asynchronous generation using Celery and Redis.
- Job status tracking, retries and output downloads.
- Transactional credit reservation, capture and release.
- PostgreSQL row-level security and restricted database roles.
- Administrator-only aggregate statistics.
- Nginx rate limiting and OWASP ModSecurity CRS.
- Prometheus, Grafana, Alertmanager and Playwright monitoring.
- Automated deployment, rollback and security-gated CI/CD.

Generation is simulated and produces a downloadable JSON artifact.
No external AI generation service or paid cloud infrastructure is required.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI, SQLAlchemy |
| Authentication | JWT, Argon2 |
| Database | PostgreSQL |
| Task processing | Celery, Redis |
| Infrastructure | Docker Compose, Bash |
| Edge security | Nginx, ModSecurity, OWASP CRS |
| Observability | Prometheus, Grafana, Alertmanager |
| Synthetic testing | Playwright |
| Load testing | k6 |
| CI/CD and scanning | GitHub Actions, Gitleaks, pip-audit, Trivy |

## Quick start

Prerequisites: Git, Docker Engine or Docker Desktop with Compose v2,
Bash and Python 3. Windows users can use WSL Ubuntu.

~~~bash
git clone https://github.com/muzammil730/securestream-devsecops.git
cd securestream-devsecops

bash scripts/bootstrap-env.sh

docker compose --profile monitoring up -d --build --wait --wait-timeout 240

curl -fsS http://localhost:8080/healthz
~~~

The bootstrap script creates local secrets in an ignored .env file.
Never commit or disclose this file.

## Local interfaces

| Service | Address |
|---|---|
| SecureStream application | http://localhost:8080 |
| Health endpoint | http://localhost:8080/healthz |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

Grafana credentials are configured locally in .env.
Do not publish credentials or screenshots containing secrets.

## Demo workflow

1. Open the application and register a synthetic test account.
2. Log in and enter a product name and description.
3. Submit a generation request.
4. Observe queued, running and completed job states.
5. Verify the credit balance and download the simulated output.

Generation normally takes 30 to 90 seconds, excluding queue delay.

## Architecture

[System architecture and trust boundary diagram](docs/architecture/securestream-system.md)

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/register | Register account |
| POST | /api/login | Authenticate |
| GET | /api/me | Account profile and credits |
| POST | /api/generate | Submit asynchronous job |
| GET | /api/jobs | Owner-specific job history |
| GET | /api/jobs/{job_id} | Job status |
| GET | /api/jobs/{job_id}/output | Authorized output download |
| GET | /api/admin/stats | Administrator aggregates |

Generation requires authentication and an Idempotency-Key header.

## Verified performance results

Local simulated workload with 50 concurrent users.

| Metric | Baseline | Tuned |
|---|---:|---:|
| Worker concurrency | 4 | 8 |
| Successful jobs | 50/50 | 50/50 |
| HTTP failure rate | 0% | 0% |
| Total duration | 804 seconds | 451 seconds |
| Average job completion | 417.18 seconds | 235.66 seconds |
| P95 job completion | 735.73 seconds | 380.42 seconds |
| HTTP P95 latency | 60.14 ms | 1.82 seconds |

- Total duration reduction: 43.91%.
- Completed-job throughput improvement: 78.27%.
- Higher concurrency improved throughput but increased HTTP tail latency.

Concurrency 8 is a tuning option, not an unconditional production default.
These results represent one measured run per configuration.

## Security and reliability results

- WAF inspection and API rate limiting verified.
- Cross-user isolation and administrator authorization verified.
- Credit safety, retries and reconciliation verified.
- Incorrect frontend URL detected in 158.16 seconds during a local drill.
- Rollback restored the synthetic browser journey.
- Dependency auditing and container security gates executed.
- Manual release approval successfully demonstrated.
- Secret scanning prevented 101 benchmark JWT tokens from being committed.

## Verification commands

Run against a local assessment environment with synthetic data only.
Tests can create test accounts and jobs.

~~~bash
python3 tests/integration/auth_smoke.py
python3 tests/integration/jobs_smoke.py
python3 tests/security/admin_smoke.py
python3 tests/security/edge_security_smoke.py --mode hardened
python3 tests/security/surface_smoke.py
python3 tests/security/security_alert_smoke.py
~~~

Avoid running the 50-user benchmark against the main environment.
Use the isolated benchmark configuration documented in the performance report.
Sanitize benchmark JSON exports before committing them.

## Infrastructure operations

- Deployment: scripts/deploy.sh
- Fresh deployment verification: scripts/clean-deploy-test.sh
- Release snapshots: scripts/snapshot-release.sh
- Rollback: scripts/rollback.sh
- Rollback drill: scripts/rollback-drill.sh
- Frontend incident drill: scripts/frontend-incident-drill.sh

Stop services without deleting persistent data:

~~~bash
docker compose --profile monitoring stop
~~~

## Assessment deliverables

| Deliverable | Link |
|---|---|
| Architecture and trust boundaries | [Architecture](docs/architecture/securestream-system.md) |
| Incident postmortem | [Report](docs/reports/incident-postmortem.md) / [Download PDF](https://github.com/muzammil730/securestream-devsecops/raw/refs/heads/main/docs/reports/incident-postmortem.pdf) |
| Security assessment | [Security report](docs/reports/security-assessment.md) |
| Performance comparison | [Performance report](docs/reports/performance-report.md) |
| Incident response | [Runbook](docs/runbooks/security.md) |
| Release security policy | [Release policy](security/phase6-release-policy.md) |
| Automated evidence | [Evidence directory](docs/evidence/) |
| CI/CD runs | [GitHub Actions](https://github.com/muzammil730/securestream-devsecops/actions) |
| Verified manual approval | [Release run](https://github.com/muzammil730/securestream-devsecops/actions/runs/53000059508) |
| Development progress | [Progress](PROGRESS.md) |
| AI usage disclosure | [AI usage](AI_USAGE.md) |

## Limitations

This project is a local assessment demonstration, not a production
cloud deployment. Video generation is simulated. Distributed bot
protection, production TLS, independent release approval and additional
security review remain production-readiness requirements.

The assessed application image contained 54 HIGH and zero CRITICAL
findings with no available fixes reported at scan time.
Residual risks are documented in the security assessment.

## Author

Muzammil Ansari

## Visual evidence

[Application, Grafana and CI/CD screenshots](docs/evidence/screenshots/README.md)
