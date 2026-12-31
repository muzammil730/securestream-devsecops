import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text())
results = report.get("Results")

if not isinstance(results, list) or not results:
    sys.exit("BLOCK | Missing or invalid scan results")

if not any(r.get("Class") == "os-pkgs" for r in results):
    sys.exit("BLOCK | Operating system scan missing")

findings = [
    v for result in results
    for v in (result.get("Vulnerabilities") or [])
]

blocked = []
warnings = []

for v in findings:
    severity = v["Severity"]
    fix = v.get("FixedVersion")

    if severity == "CRITICAL" or (
        severity == "HIGH" and
        (fix or v.get("Status") == "fixed")
    ):
        blocked.append(v)
    else:
        warnings.append(v)

for v in blocked:
    print("BLOCK |", v["VulnerabilityID"], v["PkgName"],
          v["Severity"], v.get("FixedVersion") or "No fix reported")

for v in warnings:
    print("WARN |", v["VulnerabilityID"], v["PkgName"],
          v["Severity"], v.get("FixedVersion") or "No fix reported")

print("\n===== SECURITY GATE SUMMARY =====")
print("Total findings:", len(findings))
print("Blocking findings:", len(blocked))
print("Warning findings:", len(warnings))

if blocked:
    sys.exit("FAIL | Container security gate rejected")

print("PASS | Container security gate passed")
if warnings:
    print("REVIEW REQUIRED | Residual vulnerability risk")
