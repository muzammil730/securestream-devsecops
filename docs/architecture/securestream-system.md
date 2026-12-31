# SecureStream System Architecture

![SecureStream system architecture](securestream-system.png)

[Editable diagram source](securestream-system.svg)

Nginx sends sanitized events to the edge collector. Playwright exercises the frontend through Nginx. Prometheus scrapes the internal metric endpoints.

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
