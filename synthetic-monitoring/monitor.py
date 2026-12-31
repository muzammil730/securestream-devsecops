import json
import os
import secrets
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from prometheus_client import Gauge, Counter, start_http_server

BASE_URL = os.getenv(
    "SYNTHETIC_BASE_URL", "http://nginx:8080"
).rstrip("/")

INTERVAL = int(os.getenv("SYNTHETIC_INTERVAL_SECONDS", "60"))

SUCCESS = Gauge(
    "securestream_synthetic_success",
    "Whether the latest browser journey passed",
)

CONSECUTIVE_FAILURES = Gauge(
    "securestream_synthetic_consecutive_failures",
    "Number of consecutive failed browser journeys",
)

DURATION = Gauge(
    "securestream_synthetic_duration_seconds",
    "Duration of the latest browser journey",
)

LAST_RUN = Gauge(
    "securestream_synthetic_last_run_timestamp_seconds",
    "Unix timestamp of latest completed browser journey",
)

RUNS = Counter(
    "securestream_synthetic_runs_total",
    "Browser journey results",
    ["result"],
)

account = None
account_runs = 0
stage = "startup"


def log(event, **fields):
    print(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "synthetic",
        "event": event,
        **fields,
    }), flush=True)


def journey():
    global account, account_runs, stage

    with sync_playwright() as playwright:

        if account is None or account_runs >= 50:
            stage = "test_account_registration"

            email = f"synthetic-{secrets.token_hex(6)}@example.com"
            password = "Aa1!" + secrets.token_hex(16)

            client = playwright.request.new_context(
                base_url=BASE_URL,
                timeout=10000,
            )

            try:
                response = client.post(
                    "/api/register",
                    data={
                        "email": email,
                        "password": password,
                    },
                )
                if response.status != 201:
                    raise RuntimeError("Registration failed")
            finally:
                client.dispose()

            account = (email, password)
            account_runs = 0

        account_runs += 1

        stage = "browser_launch"
        browser = playwright.chromium.launch(headless=True)

        try:
            page = browser.new_page()
            page.set_default_timeout(15000)

            stage = "homepage"
            page.goto(BASE_URL, wait_until="domcontentloaded")

            stage = "frontend_login"
            page.locator('input[type="email"]').fill(account[0])
            page.locator('input[type="password"]').fill(account[1])

            page.get_by_role(
                "button", name="Sign in", exact=True
            ).click()

            stage = "generation_form"

            page.locator("#product-name").fill(
                "Synthetic Monitoring Product"
            )

            page.locator("#product-description").fill(
                "Automated frontend generation availability test."
            )

            stage = "frontend_generation_request"

            with page.expect_response(
                lambda response:
                    urlsplit(response.url).path == "/api/generate"
                    and response.request.method == "POST",
                timeout=15000,
            ) as pending:
                page.locator("#generate-button").click()

            response = pending.value

            if response.status != 202:
                raise RuntimeError("Generation request rejected")

            job_id = str(
                uuid.UUID(str(response.json()["job_id"]))
            )

            stage = "frontend_job_confirmation"

            expect(
                page.locator("#generation-jobs").get_by_text(
                    job_id, exact=False
                ).first
            ).to_be_visible(timeout=20000)

            return job_id

        finally:
            browser.close()


def main():
    start_http_server(9200, addr="0.0.0.0")

    failures = 0

    while True:
        started = time.monotonic()

        try:
            job_id = journey()

            SUCCESS.set(1)
            failures = 0
            RUNS.labels(result="success").inc()

            log(
                "synthetic_passed",
                job_id=job_id,
                duration_seconds=round(
                    time.monotonic() - started, 3
                ),
            )

        except Exception as exc:
            SUCCESS.set(0)
            failures += 1
            RUNS.labels(result="failure").inc()

            log(
                "synthetic_failed",
                stage=stage,
                error_type=type(exc).__name__,
                consecutive_failures=failures,
            )

        finally:
            CONSECUTIVE_FAILURES.set(failures)
            DURATION.set(time.monotonic() - started)
            LAST_RUN.set(time.time())

        time.sleep(max(
            1, INTERVAL - (time.monotonic() - started)
        ))


if __name__ == "__main__":
    main()
