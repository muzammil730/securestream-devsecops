import json
import os
import secrets
import time

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from urllib.request import Request, urlopen
from urllib.error import HTTPError


BASE_URL = os.getenv(
    "TEST_BASE_URL", "http://127.0.0.1:8080"
)


def api(path, method="GET", data=None, token=None, key=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    if key:
        headers["Idempotency-Key"] = key

    request = Request(
        BASE_URL + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method,
    )

    try:
        with urlopen(request, timeout=15) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


def check(name, actual, expected):
    assert actual == expected, (
        f"FAIL | {name}: expected {expected}, got {actual}"
    )
    print(f"PASS | {name} | {actual}", flush=True)


def create_user():
    credentials = {
        "email": f"jobs-{uuid4().hex[:12]}@example.com",
        "password": secrets.token_urlsafe(24),
    }

    status, _ = api("/api/register", "POST", credentials)
    check("Test user registration", status, 201)

    status, result = api("/api/login", "POST", credentials)
    check("Test user login", status, 200)

    return result["access_token"]


def profile(token):
    status, result = api("/api/me", token=token)
    assert status == 200
    return result


def submit(token, payload, key):
    status, result = api(
        "/api/generate", "POST", payload, token, key
    )
    assert status == 202, result
    return result["job_id"]


def wait_jobs(token, jobs, timeout=450):
    deadline = time.monotonic() + timeout
    previous = {}
    results = {}

    while time.monotonic() < deadline:
        for name, job_id in jobs.items():
            status, result = api(
                f"/api/jobs/{job_id}", token=token
            )

            assert status == 200, result
            state = (result["status"], result["attempts"])

            if previous.get(name) != state:
                print(
                    f"STATE | {name} | {state[0]} | "
                    f"attempt={state[1]}",
                    flush=True,
                )
                previous[name] = state

            if result["status"] in ("succeeded", "failed"):
                results[name] = result

        if len(results) == len(jobs):
            return results

        time.sleep(3)

    raise AssertionError("Job completion timeout")


token_a = create_user()
token_b = create_user()

payload = {
    "product_name": "Synthetic USB Speaker",
    "description": "Generate a simulated product advertisement",
}

check(
    "Initial credit balance",
    profile(token_a)["credit_balance"],
    100,
)

key = uuid4().hex
started = time.monotonic()

with ThreadPoolExecutor(max_workers=2) as executor:
    futures = [
        executor.submit(submit, token_a, payload, key)
        for _ in range(2)
    ]
    first, duplicate = [future.result() for future in futures]

elapsed = time.monotonic() - started

print(f"METRIC | Concurrent API submission | {elapsed:.3f}s", flush=True)

check("Asynchronous response under 10s", elapsed < 10, True)
check("Duplicate job ID", first, duplicate)

account = profile(token_a)

check("Credit not deducted prematurely", account["credit_balance"], 100)
check("Exactly one credit reserved", account["reserved_credits"], 1)
check("Available credits", account["available_credits"], 99)

status, _ = api(
    "/api/generate", "POST",
    {**payload, "product_name": "Changed product"},
    token_a, key,
)
check("Conflicting idempotency key rejected", status, 409)

status, _ = api(f"/api/jobs/{first}", token=token_b)
check("Cross-user job access denied", status, 404)

status, _ = api(
    f"/api/jobs/{first}/output", token=token_b
)
check("Cross-user output access denied", status, 404)

status, jobs = api("/api/jobs", token=token_b)
check("Other user's job list status", status, 200)
check("Other user's private job list", len(jobs), 0)

retry_job = submit(
    token_a,
    {**payload, "simulation_mode": "retry_once"},
    uuid4().hex,
)

failed_job = submit(
    token_a,
    {**payload, "simulation_mode": "fail"},
    uuid4().hex,
)

results = wait_jobs(token_a, {
    "success": first,
    "transient_failure": retry_job,
    "permanent_failure": failed_job,
})

check("Successful generation", results["success"]["status"], "succeeded")
check("Success attempts", results["success"]["attempts"], 1)

check(
    "Transient failure recovered",
    results["transient_failure"]["status"],
    "succeeded",
)
check("Transient retry attempts", results["transient_failure"]["attempts"], 2)

check(
    "Permanent failure",
    results["permanent_failure"]["status"],
    "failed",
)
check("Maximum total attempts", results["permanent_failure"]["attempts"], 4)

account = profile(token_a)

check("Two successful jobs charged", account["credit_balance"], 98)
check("All reservations settled", account["reserved_credits"], 0)
check("Failed job credit released", account["available_credits"], 98)

status, output = api(
    f"/api/jobs/{first}/output", token=token_a
)

check("Owner output download", status, 200)
check("Output ownership", output["job_id"], first)
check("Output type", output["type"], "simulated_video_generation")

status, _ = api(
    f"/api/jobs/{first}/output", token=token_b
)
check("Completed output access denied to another user", status, 404)

manual_retry = submit(
    token_a,
    {**payload, "retry_of": failed_job},
    uuid4().hex,
)

check("Manual retry creates new job", manual_retry != failed_job, True)

results = wait_jobs(token_a, {"manual_retry": manual_retry})

check("Manual retry succeeds", results["manual_retry"]["status"], "succeeded")
check("Manual retry linked to failed job", results["manual_retry"]["retry_of"], failed_job)

account = profile(token_a)

check("Final credit balance", account["credit_balance"], 97)
check("Final reserved credits", account["reserved_credits"], 0)
check("Other user's credits unaffected", profile(token_b)["credit_balance"], 100)

print("\nAll generation and credit safety tests passed.", flush=True)
