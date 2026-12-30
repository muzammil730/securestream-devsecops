# SecureStream - Project Plan v3.0

## Objective
Build a reliable, secure and observable simulated AI video
generation platform for EDXSO Assignment 1.

## Constraints
- Free-tier tools only.
- Local Docker Compose deployment.
- Synthetic users and fictional data only.
- Video generation simulated using a 30-90 second delay.
- No real credentials committed to GitHub.
- Security testing restricted to our own demo application.

## Technology Stack
- Frontend: HTML, CSS, JavaScript
- Backend: FastAPI, SQLAlchemy, Pydantic
- Database: PostgreSQL with RLS
- Queue and Worker: Redis, Celery
- Authentication: JWT, RBAC
- Edge Security: Nginx, ModSecurity, OWASP CRS
- Monitoring: Prometheus, Grafana, Alertmanager
- Synthetic Monitoring: Playwright
- Testing: Pytest, k6
- Security Scans: Gitleaks, Trivy, pip-audit
- CI/CD: GitHub Actions
- Infrastructure: Docker Compose

## Implementation Phases
- Phase 0: Project initialization
- Phase 1: Authentication, database and RLS
- Phase 2: Queue, worker and credit safety
- Phase 3: Infrastructure and deployment
- Phase 4: Monitoring and alerting
- Phase 5: WAF and bot protection
- Phase 6: DevSecOps and CI/CD
- Phase 7: Load and security testing
- Phase 8: Documentation and submission

## Mandatory Deliverables
1. Complete GitHub repository
2. System and security architecture diagrams
3. Monitoring dashboard and alert evidence
4. Security findings and remediation evidence
5. Load and security testing reports
6. Incident postmortem
7. Deployment and incident response runbooks

## Workflow
Implement -> Run -> Test -> Verify -> Collect Evidence -> Commit

## Deadlines
- Internal: 31 December 2026, 10:00 PM IST
- Official: 1 January 2027, 2:31 AM IST
