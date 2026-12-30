# Proposed System Architecture

~~~mermaid
flowchart TD
    U[User Browser] --> N[Nginx and ModSecurity]
    N --> A[FastAPI]
    A --> P[(PostgreSQL with RLS)]
    A --> R[(Redis Queue)]
    R --> W[Celery Worker]
    W --> P
    W --> S[Private File Storage]
    M[Prometheus] --> A
    M --> W
    G[Grafana] --> M
    M --> AL[Alertmanager]
    B[Playwright] --> N
~~~

## Trust Boundaries

- Public entry point: Nginx
- Private services: API, Redis, Worker and PostgreSQL
- Restricted monitoring interfaces
- Authenticated access to private output files

## Initial Attack Surface

| Asset | Potential Risk | Planned Control |
|---|---|---|
| Frontend | Exposed secrets | Server-side configuration |
| API | Unauthorized access | JWT and RBAC |
| User records | Cross-user access | Ownership validation |
| Database | Data leakage | RLS and least privilege |
| File storage | Unauthorized downloads | Owner-only access |
| Job queue | Duplicate processing | Idempotency |
| Credits | Double charging | Atomic transactions |
| Public endpoints | Bot abuse | WAF and rate limiting |
| CI/CD | Vulnerable dependencies | Automated scanning |

All controls are planned and will be verified during
implementation.
