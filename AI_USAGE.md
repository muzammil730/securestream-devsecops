# AI Usage Disclosure

## Candidate
Muzammil Ansari

## AI Tool Used
OpenAI ChatGPT

## Purpose
AI assistance is used for:
- Assignment requirement analysis
- Architecture and implementation planning
- Code development guidance
- Configuration and troubleshooting
- Test case design
- Documentation assistance

## Independent Verification
All generated code and configurations will be reviewed,
executed and tested by the candidate in the local environment.

Only independently verified results will be included in
the final submission.

## Verification Log
| Phase | AI Assistance | Candidate Verification |
|---|---|---|
| Phase 0 | Planning and repository setup guidance | Environment checked and repository initialized |

This document will be updated throughout development.

## Phase 2 - Background processing

ChatGPT assisted with Celery, Redis, asynchronous APIs,
atomic credit transactions, reconciliation, frontend integration,
and integration test scripts.

Candidate verification:
- Executed Docker builds and container health checks.
- Ran generation and credit safety integration tests.
- Ran controlled abandoned-job reconciliation tests.
- Verified browser generation and downloaded JSON output.
- Reviewed measured results and saved actual test evidence.

## Phase 3 - Infrastructure and deployment

ChatGPT assisted with reverse proxy configuration, deployment
automation, release snapshots, rollback scripts and isolated
deployment testing.

Candidate verification:
- Verified Nginx non-root execution and security headers.
- Executed automated deployment.
- Troubleshot the initial release tagging failure.
- Verified rollback to identical baseline runtime images.
- Verified unchanged database record counts.
- Tested fresh installation, generation and credit settlement.

## Phase 4 - Monitoring and Incident Detection

AI assistance was used for Prometheus configuration,
PromQL queries, Grafana dashboard provisioning,
Alertmanager rules, structured logging, Playwright
synthetic browser monitoring and incident drill scripts.

The developer executed and verified the implementation
locally, inspected actual browser results, reviewed
container logs, reproduced failures and validated fixes.

All recorded measurements were obtained from actual
local test executions.

## Phase 5

AI assisted with WAF configuration, security controls,
database migration, authorization, testing and documentation.
The developer executed and verified tests locally.
Initial failures and successful retests are retained as evidence.

## Phase 6

AI assistance was used for dependency locking, vulnerability
scanning, security gate implementation, GitHub Actions workflows
and release policy documentation.

The developer executed local scans, reviewed findings,
verified CI results and manually approved the assessment release.
Unresolved vulnerability findings remain documented.

## Phase 7

AI assistance was used to develop benchmark scripts, metric analysis,
security smoke tests and documentation.

The developer executed the tests locally and verified actual results.
Performance improvements, latency trade-offs and limitations are reported.

## Phase 8

AI assistance was used to draft architecture documentation,
incident postmortem, security assessment, README and PDF export.

The developer captured actual screenshots and verified the
documentation links and generated reports locally.
