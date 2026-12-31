# Edge Security Findings

## Finding SEC-01: Missing edge request inspection

- Severity: Medium
- Asset: Public-facing application gateway
- Before: XSS and SQL inspection markers reached authentication.
- Evidence: docs/evidence/phase5-edge-before.txt
- Risk: Suspicious requests reach application processing.
- Remediation: OWASP ModSecurity CRS in blocking mode.
- Owner: Security / DevOps Engineer
- Retest: Both inspection markers returned HTTP 403.
- Status: Remediated and verified.

This test does not establish that the original application
was vulnerable to SQL injection or XSS.

## Finding SEC-02: Missing request throttling

- Severity: Medium
- Asset: API gateway
- Before: 30 of 30 burst requests reached authentication.
- Remediation: Nginx per-IP rate limiting at 5 requests/second,
  with a burst allowance of 15.
- Owner: DevOps Engineer
- Retest: 13 of 30 requests rejected with HTTP 429.
- Reduction in requests reaching authentication: 43.33%.
- Evidence: docs/evidence/phase5-edge-after.txt
- Status: Remediated and verified.

## Authorization verification

- Unauthenticated administrator request: HTTP 401.
- Normal account administrator request: HTTP 403.
- Authorized administrator request: HTTP 200.
- Administrator privileges revoked: old token returns HTTP 403.
- Database aggregate function independently checks admin role.
- Existing row-level security remains enabled.

Evidence: docs/evidence/phase5-admin-authorization.txt

## Limitations

- IP-based throttling is not comprehensive bot detection.
- CAPTCHA and distributed bot mitigation are not implemented.
- Deployment is local and uses HTTP.
- WAF inspects requests but not response bodies.
- Edge HTTP 403 metrics include WAF and application authorization.
- UDP security event forwarding is best-effort.
- Thresholds require production workload calibration.
- External security notification channels are not configured.
