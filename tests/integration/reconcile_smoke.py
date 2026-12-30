import json
import subprocess
import time

from uuid import uuid4


user_id = str(uuid4())
queued_id = str(uuid4())
running_id = str(uuid4())
lease = str(uuid4())


def sql(query):
    result = subprocess.run(
        [
            "docker", "compose", "exec", "-T", "postgres",
            "psql", "-X", "-qAt",
            "-U", "securestream_owner",
            "-d", "securestream",
            "-v", "ON_ERROR_STOP=1",
        ],
        input=query,
        text=True,
        capture_output=True,
        check=True,
    )
    return result.stdout.strip()


def check(name, actual, expected):
    assert actual == expected, (
        f"FAIL | {name}: expected {expected}, got {actual}"
    )
    print(f"PASS | {name} | {actual}", flush=True)


sql(f"""
BEGIN;

INSERT INTO users (
    id, email, password_hash,
    role, credit_balance, reserved_credits
)
VALUES (
    '{user_id}',
    'recovery-{user_id}@example.com',
    'non-login-test-fixture',
    'user', 100, 2
);

INSERT INTO jobs (
    id, user_id, product_name, description,
    status, cost, idempotency_key,
    attempts, simulation_mode, updated_at
)
VALUES (
    '{queued_id}', '{user_id}',
    'Recovery test product',
    'Simulated missing queue message',
    'queued', 1, '{queued_id}',
    0, 'success', NOW() - INTERVAL '5 minutes'
);

INSERT INTO jobs (
    id, user_id, product_name, description,
    status, cost, idempotency_key,
    attempts, simulation_mode,
    lease_token, heartbeat_at, updated_at
)
VALUES (
    '{running_id}', '{user_id}',
    'Abandoned test product',
    'Simulated worker crash state',
    'running', 1, '{running_id}',
    1, 'success', '{lease}',
    NOW() - INTERVAL '5 minutes',
    NOW() - INTERVAL '5 minutes'
);

INSERT INTO credit_transactions (
    user_id, job_id, transaction_type, amount
)
VALUES
    ('{user_id}', '{queued_id}', 'reserve', 1),
    ('{user_id}', '{running_id}', 'reserve', 1);

COMMIT;
""")

print("FIXTURE | Stale queued job created", flush=True)
print("FIXTURE | Abandoned running job created", flush=True)
print("FIXTURE | Two credits reserved", flush=True)


def snapshot():
    return json.loads(sql(f"""
        SELECT json_build_object(
            'queued_state',
            (SELECT status FROM jobs WHERE id = '{queued_id}'),

            'running_state',
            (SELECT status FROM jobs WHERE id = '{running_id}'),

            'balance',
            (SELECT credit_balance FROM users WHERE id = '{user_id}'),

            'reserved',
            (SELECT reserved_credits FROM users WHERE id = '{user_id}'),

            'captures',
            (SELECT COUNT(*) FROM credit_transactions
             WHERE user_id = '{user_id}'
               AND transaction_type = 'capture'),

            'releases',
            (SELECT COUNT(*) FROM credit_transactions
             WHERE user_id = '{user_id}'
               AND transaction_type = 'release')
        );
    """))


started = time.monotonic()
deadline = started + 210
previous = None

while time.monotonic() < deadline:
    result = snapshot()

    if result != previous:
        print("STATE |", json.dumps(result), flush=True)
        previous = result

    if (
        result["queued_state"] == "succeeded"
        and result["running_state"] == "failed"
    ):
        break

    time.sleep(5)

else:
    raise AssertionError("Automatic recovery timed out")


check("Missing queue message recovered", result["queued_state"], "succeeded")
check("Abandoned job finalized", result["running_state"], "failed")
check("Final credit balance", result["balance"], 99)
check("Remaining reserved credits", result["reserved"], 0)
check("Exactly one credit captured", result["captures"], 1)
check("Exactly one credit released", result["releases"], 1)

print(
    f"METRIC | Total fixture recovery time | "
    f"{time.monotonic() - started:.2f}s",
    flush=True,
)

subprocess.run(
    [
        "docker", "compose", "exec", "-T",
        "reconciler", "python", "-m",
        "worker.reconciler", "--once",
    ],
    check=True,
)

check(
    "Repeated reconciliation causes no double settlement",
    snapshot(),
    result,
)

print("\nAll reconciliation tests passed.", flush=True)
