# SecureStream System Architecture

~~~mermaid
flowchart TD
    U[User Browser] --> N

    subgraph EDGE[Edge Security Boundary]
        N[Nginx - Rate Limiting]
        W[ModSecurity WAF - OWASP CRS]
        N --> W
    end

    subgraph BACKEND[Private Application Boundary]
        A[FastAPI]
        D[(PostgreSQL - RLS)]
        R[(Redis Queue)]
        C[Celery Worker]
        J[Job Reconciler]
        O[(Private Output Storage)]

        A --> D
        A --> R
        R --> C
        C --> D
        C --> O
        A -->|Read only| O
        J --> D
        J --> R
    end

    W --> A
    N -->|Health check| A

    subgraph MON[Observability Boundary]
        E[Edge Metrics Collector]
        P[Prometheus]
        G[Grafana]
        M[Alertmanager]
        S[Playwright Synthetic Monitor]

        E --> P
        P --> G
        P --> M
    end

    N -->|Sanitized edge events| E
    A -->|Metrics| P
    J -->|Worker and queue metrics| P
    S -->|Browser journey| N
    S -->|Synthetic metrics| P

    subgraph CI[Release Trust Boundary]
        GH[GitHub Actions]
        SC[Secret Dependency Container Scans]
        IT[Integration Tests]
        AP[Manual Approval]
        AR[Approved Release Artifact]
        GH --> SC --> IT --> AP --> AR
    end
~~~

## Trust boundaries

| Boundary | Security controls |
|---|---|
| Browser to edge | Loopback HTTP, security headers, rate limiting |
| Edge to API | OWASP CRS inspection, private Docker networking |
| API to database | Limited database role, PostgreSQL RLS |
| Queue and worker | Redis authentication, private network, job leases |
| Output storage | Owner authorization, private volume, API read-only access |
| Monitoring | Private metric endpoints, local monitoring interfaces |
| CI/CD | Secret scanning, vulnerability gates, tests, manual approval |

The diagram shows logical service relationships.
Docker Compose defines the actual network memberships.

## Credit lifecycle

1. Authenticated generation request reserves credits.
2. API returns an asynchronous job identifier.
3. Worker claims and processes the queued job.
4. Successful completion captures reserved credits.
5. Terminal failure releases reserved credits.
6. Reconciliation handles stale and undispatched jobs.

## Deployment scope

SecureStream is a local assessment demonstration.
Generation is simulated, not performed by an external AI video model.
No production cloud deployment or public service exposure is claimed.
