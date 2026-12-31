# SecureStream Security Release Policy

## Blocking conditions

- Secret scanning findings.
- Known Python dependency vulnerabilities.
- CRITICAL application container vulnerabilities.
- HIGH container vulnerabilities with available fixes.
- Failed builds or integration tests.
- Missing manual release approval.

## Warning conditions

- HIGH container findings without reported fixes.
- MEDIUM container vulnerability findings.

## Verified local scan results

Date: 31 December 2026

- Python dependency audit: No known vulnerabilities found.
- Container HIGH findings before and after: 54.
- Container CRITICAL findings: 0.
- Container findings with available fixes: 0.
- Blocking container findings: 0.
- Residual warning findings: 54.

## Risk management

The application image uses a digest-pinned base image,
version-pinned Python dependencies and non-root execution.

Remaining vulnerabilities are not suppressed.
These controls do not eliminate the reported vulnerabilities.

Owner: Project maintainer.
Review findings before every release and rebuild when
security patches become available.

## Manual release approval

The release-approval GitHub Environment requires reviewer approval.
Administrator bypass is disabled.

Self-review is permitted for this solo-developer assessment.
Independent approval is recommended for production.

## Limitations

Container scan scope covers the application image.
Third-party infrastructure images require separate assessment.
Dependency versions are pinned but not hash-locked.
No automatic production deployment is performed.
