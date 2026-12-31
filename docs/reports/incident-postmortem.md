# SecureStream Incident Postmortem

**Incident:** Video generation failure and incorrect credit deductions

**Severity:** SEV-1 (proposed classification)

**Scope:** Fictional incident supplied in the assessment brief

## 1. Executive summary

A Friday production deployment introduced an incorrect frontend API
base URL pointing to localhost:8000. Users could not successfully
complete video generation. The incident was detected through a
customer WhatsApp complaint rather than automated monitoring.

Rollback restored service at 14:10. The incident affected 312 failed
generation attempts, with associated credits not refunded.

## 2. Incident timeline

| Friday time | Event |
|---|---|
| 10:05 | Production deployment |
| 10:20 | Generation failures and incorrect credit deductions |
| 12:40 | First customer complaint received via WhatsApp |
| 13:30 | Incorrect frontend API URL identified |
| 14:10 | Rollback restored service |

## 3. Customer and business impact

- 312 failed generation attempts.
- Affected credits were not refunded automatically.
- Generation disruption lasted approximately 230 minutes.
- Failure-to-detection delay was approximately 140 minutes.
- Diagnosis took 50 minutes after the first complaint.
- Rollback took 40 minutes after diagnosis.

The number of distinct affected customers and monetary losses
are unknown. They must not be inferred from the job count.

## 4. Root cause and contributing factors

The stated root cause was the incorrect frontend production URL:
http://localhost:8000/api

From a customer browser, localhost identifies the customer's own
machine rather than the deployed backend.

Contributing factors included insufficient frontend configuration
validation, missing end-to-end release verification, delayed detection
and inadequate credit recovery controls.

The exact sequence explaining why credits were deducted despite
the incorrect API URL is not supplied. A separate reservation request
or inconsistent transaction lifecycle is a possible explanation,
but requires investigation of request and ledger records.

This is a blameless review of system and process failures.

## 5. Incident response and credit recovery

The immediate response is to stop the faulty rollout, preserve
sanitized logs, restore the last verified release and confirm
the actual browser generation journey.

For historical credit recovery:

1. Identify affected jobs within the incident window.
2. Reconcile their final status with credit transaction records.
3. Release outstanding reservations for failed jobs.
4. For already captured credits, issue authorized compensating
   refunds using a unique per-job refund identifier.
5. Prevent duplicate refunds through transactional uniqueness.
6. Verify balances and audit records before notifying customers.

The historical refund process is a proposed recovery procedure,
not a claim that an actual production refund was executed.

## 6. Corrective and preventive actions

| Priority | Action | Owner | Target |
|---|---|---|---|
| P0 | Reject incorrect production API URLs | Frontend engineer | 1 day |
| P0 | Reconcile affected credits exactly once | Backend engineer | 1 day |
| P0 | Monitor actual frontend generation journeys | SRE | 1 day |
| P1 | Gate releases with integration tests and approval | DevOps engineer | 3 days |
| P1 | Implement transactional credit reserve/capture/release | Backend engineer | 3 days |
| P1 | Automate rollback and verify browser recovery | DevOps engineer | 3 days |
| P2 | Review alert thresholds and response ownership | SRE | 7 days |

Owners are proposed role assignments for the fictional incident.

## 7. Implemented controls and actual verification

The SecureStream assessment implementation uses:

- Relative frontend API paths.
- Playwright synthetic browser monitoring.
- Prometheus alerts and local Alertmanager.
- Transactional credit reservation, capture and release.
- Job reconciliation and idempotent requests.
- Automated integration tests and manual release approval.
- Verified rollback automation.

In a controlled local incident drill, the incorrect frontend URL
was deliberately introduced. The incident alert was detected in
158.16 seconds, within the required five-minute target.
Rollback restored the frontend journey and the alert resolved.

## 8. Verification evidence

- [Frontend incident drill](../evidence/phase4-frontend-incident.txt)
- [Job and credit tests](../evidence/phase2-jobs-smoke.txt)
- [Reconciliation tests](../evidence/phase2-reconciliation.txt)
- [Verified release approval](https://github.com/muzammil730/securestream-devsecops/actions/runs/53000059508)

## Conclusion

The incident demonstrates why backend health checks alone are
insufficient. User-facing synthetic monitoring, safe credit handling,
release validation and verified rollback are essential controls.
