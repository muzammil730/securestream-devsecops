import argparse
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE_URL = "http://127.0.0.1:8080"


def get(path):
    request = Request(
        BASE_URL + path,
        headers={
            "User-Agent": "SecureStreamLocalSecurityTest/1.0",
            "Accept": "application/json",
        },
    )

    try:
        with urlopen(request, timeout=10) as response:
            return response.status
    except HTTPError as exc:
        return exc.code


parser = argparse.ArgumentParser()

parser.add_argument(
    "--mode",
    choices=["baseline", "hardened"],
    required=True,
)

args = parser.parse_args()

print("TEST MODE |", args.mode)
print("TARGET | Local SecureStream application only")

health = get("/healthz")
print("CHECK | Application health |", health)
assert health == 200

normal = get("/api/me")
print("CHECK | Unauthenticated profile access |", normal)
assert normal == 401

time.sleep(20)

probes = {
    "XSS inspection marker": "<script>/*securestream-test*/</script>",
    "SQL inspection marker": "' OR '1'='1",
}

for label, marker in probes.items():
    path = "/api/me?" + urlencode({"probe": marker})
    status = get(path)

    print(f"CHECK | {label} | HTTP {status}")

    if args.mode == "baseline":
        assert status == 401
    else:
        assert status == 403

time.sleep(3)

started = time.monotonic()

with ThreadPoolExecutor(max_workers=10) as executor:
    statuses = list(
        executor.map(
            lambda _: get("/api/me"),
            range(30),
        )
    )

elapsed = time.monotonic() - started
counts = Counter(statuses)

print("METRIC | Total requests |", len(statuses))
print("METRIC | Response distribution |", dict(counts))
print(f"METRIC | Burst duration | {elapsed:.3f}s")
print("METRIC | Rate-limited responses |", counts[429])

if args.mode == "baseline":
    assert counts[401] == 30
    assert counts[429] == 0

    print("OBSERVATION | No edge request throttling observed")
    print("OBSERVATION | Suspicious markers reached application authentication")

else:
    assert counts[429] > 0
    assert counts[401] > 0

    print("PASS | Edge rate limiting enforced")
    print("PASS | Suspicious request markers blocked")

print("SUCCESS | Edge security test completed")
