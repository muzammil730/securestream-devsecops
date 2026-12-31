import json
import secrets
import subprocess
import uuid

from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = "http://127.0.0.1:8080/api"
run_id = uuid.uuid4().hex[:12]

user_email = f"rbac-user-{run_id}@example.com"
admin_email = f"rbac-admin-{run_id}@example.com"
password = secrets.token_hex(16) + "Aa9!"


def request(path, method="GET", data=None, token=None):
    headers = {"Accept": "application/json"}

    if data is not None:
        headers["Content-Type"] = "application/json"

    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = Request(
        BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method,
    )

    try:
        with urlopen(req, timeout=30) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        return error.code, {}


def check(label, actual, expected):
    assert actual == expected, (
        f"{label}: expected {expected}, received {actual}"
    )
    print(f"PASS | {label} | {actual}")


def db_query(sql):
    return subprocess.check_output(
        [
            "docker", "compose", "exec", "-T", "postgres",
            "sh", "-c",
            'psql -X -qAt -v ON_ERROR_STOP=1 '
            '-U "$POSTGRES_USER" -d "$POSTGRES_DB"'
        ],
        input=sql,
        text=True,
    ).strip()


def create_account(email):
    status, _ = request(
        "/register",
        "POST",
        {"email": email, "password": password},
    )
    check("Test account registration", status, 201)

    status, result = request(
        "/login",
        "POST",
        {"email": email, "password": password},
    )
    check("Test account login", status, 200)

    return result["access_token"]


status, _ = request("/admin/stats")
check("Unauthenticated admin access", status, 401)

user_token = create_account(user_email)
admin_token = create_account(admin_email)

status, _ = request("/admin/stats", token=user_token)
check("Normal user denied administrator access", status, 403)

status, _ = request("/admin/stats", token=admin_token)
check("New account has no administrator access", status, 403)

try:
    role = db_query(
        f"UPDATE public.users SET role='admin' "
        f"WHERE email='{admin_email}' RETURNING role;"
    )
    check("Controlled test account promotion", role, "admin")

    status, result = request("/admin/stats", token=admin_token)
    check("Administrator access permitted", status, 200)

    assert set(result) == {"jobs_by_status", "total_jobs"}
    assert result["total_jobs"] == sum(
        result["jobs_by_status"].values()
    )

    print("PASS | Aggregate statistics only")
    print("PASS | No sensitive account fields")
    print("METRIC | Total jobs |", result["total_jobs"])

finally:
    role = db_query(
        f"UPDATE public.users SET role='user' "
        f"WHERE email='{admin_email}' RETURNING role;"
    )
    check("Test administrator privileges revoked", role, "user")

status, _ = request("/admin/stats", token=admin_token)
check("Previously issued admin token denied after demotion", status, 403)

print("SUCCESS | Admin authorization verified")
