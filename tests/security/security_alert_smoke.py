import json
import time

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "http://127.0.0.1:8080"
PROM = "http://127.0.0.1:9090"
ALERTMANAGER = "http://127.0.0.1:9093"

EXPECTED = {
    "SecureStreamEdgeRateLimitSpike",
    "SecureStreamEdgeForbiddenSpike",
}


def get_json(url):
    with urlopen(url, timeout=10) as response:
        return json.load(response)


def query(expression):
    return get_json(
        PROM + "/api/v1/query?" +
        urlencode({"query": expression})
    )["data"]["result"]


def request(path):
    req = Request(
        BASE + path,
        headers={
            "User-Agent": "SecureStreamLocalSecurityTest/1.0",
            "Accept": "application/json",
        },
    )

    try:
        with urlopen(req, timeout=15) as response:
            return response.status
    except HTTPError as error:
        return error.code


result = query('up{job="edge"}')

assert result and float(result[0]["value"][1]) == 1
print("PASS | Prometheus edge scrape target UP")

print("WAITING | Establishing metric baseline")
time.sleep(20)

probe = "/api/me?" + urlencode({
    "probe": "<script>/*securestream-test*/</script>"
})

forbidden = []

for _ in range(6):
    forbidden.append(request(probe))
    time.sleep(0.4)

print("METRIC | Forbidden responses |", forbidden)

assert forbidden.count(403) == 6

time.sleep(4)

with ThreadPoolExecutor(max_workers=10) as pool:
    statuses = list(
        pool.map(lambda _: request("/api/me"), range(30))
    )

counts = Counter(statuses)

print("METRIC | Burst response distribution |", dict(counts))
assert counts[429] > 5

print("WAITING | Prometheus and Alertmanager alerts")

deadline = time.monotonic() + 100

while time.monotonic() < deadline:
    alerts = query('ALERTS{alertstate="firing"}')

    firing = {
        item["metric"]["alertname"]
        for item in alerts
    }

    received = {
        item["labels"]["alertname"]
        for item in get_json(ALERTMANAGER + "/api/v2/alerts")
        if item.get("status", {}).get("state") == "active"
    }

    if EXPECTED <= firing and EXPECTED <= received:
        for name in sorted(EXPECTED):
            print(f"PASS | Prometheus firing | {name}")
            print(f"PASS | Alertmanager received | {name}")

        print("SUCCESS | Both edge security alerts verified")
        break

    time.sleep(5)
else:
    raise AssertionError(
        f"Alert verification timeout: "
        f"Prometheus={firing}, Alertmanager={received}"
    )
