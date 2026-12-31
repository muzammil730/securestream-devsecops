import re
import time
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.error import HTTPError

BASE = "http://127.0.0.1:8080"

def get(path):
    try:
        with urlopen(BASE + path, timeout=10) as r:
            return r.status, r.read().decode(errors="replace")
    except HTTPError as e:
        return e.code, ""

for path in ["/", "/static/app.js"]:
    status, body = get(path)
    assert status == 200
    assert "localhost:8000" not in body
    pattern = r"""(?i)(?:api[_-]?key|client[_-]?secret|jwt[_-]?secret|password)\s*[:=]\s*["'][A-Za-z0-9_-]{20,}["']"""
    assert not re.search(pattern, body)
    print("PASS | Frontend inspection |", path)

for path in ["/.env", "/metrics", "/docs", "/openapi.json"]:
    status, _ = get(path)
    assert status in (403, 404)
    print("PASS | Restricted path |", path, status)

for path in ["/api/jobs", "/api/admin/stats"]:
    status, _ = get(path)
    assert status == 401
    print("PASS | Unauthorized access denied |", path)

for service in ["api", "postgres", "redis", "worker", "reconciler", "waf", "edge_metrics"]:
    cid = subprocess.check_output(["docker", "compose", "ps", "-q", service], text=True).strip()
    assert cid
    ports = subprocess.check_output(["docker", "port", cid], text=True)
    assert not ports.strip()
    print("PASS | Private service |", service)

time.sleep(5)
with ThreadPoolExecutor(max_workers=30) as pool:
    results = list(pool.map(lambda _: get("/api/jobs")[0], range(30)))

print("METRIC | Scraping responses |", dict(Counter(results)))
assert all(s in (401, 429) for s in results)
assert 429 in results
print("SUCCESS | Attack surface verification completed")
