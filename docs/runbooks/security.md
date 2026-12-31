# Security Incident Response Runbook

## Security alerts

- SecureStreamEdgeForbiddenSpike
- SecureStreamEdgeRateLimitSpike
- SecureStreamRepeatedUnauthorizedAccess
- SecureStreamAbnormalRequestVolume

## Investigation

1. Inspect active Prometheus and Alertmanager alerts.
2. Review edge request rates and HTTP status codes.
3. Inspect sanitized Nginx access events.
4. Correlate request IDs and job IDs.
5. Distinguish WAF rejection and authorization failures.
6. Review affected accounts and recent deployments.

## Containment

1. Maintain WAF blocking and rate limiting.
2. Revoke compromised administrator privileges.
3. Rotate exposed credentials when necessary.
4. Restore a verified release if required.
5. Preserve evidence without exposing credentials.

## Recovery

1. Verify application and database health.
2. Run authentication and administrator smoke tests.
3. Verify the synthetic browser journey.
4. Confirm alert resolution.
5. Document root cause and follow-up actions.

## Verification commands

    python3 tests/security/edge_security_smoke.py --mode hardened
    python3 tests/security/admin_smoke.py
    python3 tests/security/security_alert_smoke.py

Testing must target the authorized local demo only.

## Existing database upgrades

    docker compose exec -T postgres sh -s < infrastructure/postgres/04-admin-stats.sh

## Evidence

- docs/evidence/phase5-edge-before.txt
- docs/evidence/phase5-edge-after.txt
- docs/evidence/phase5-admin-authorization.txt
- docs/evidence/phase5-security-alerts.txt
