import json
import secrets
from urllib.request import Request, urlopen
from urllib.error import HTTPError


BASE_URL = "http://127.0.0.1:8080"


def api(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(
        BASE_URL + path,
        data=json.dumps(data).encode() if data else None,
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
        f"{name}: expected {expected}, got {actual}"
    )
    print(f"PASS | {name} | {actual}")


suffix = secrets.token_hex(5)
email = f"test-{suffix}@example.com"
password = secrets.token_urlsafe(24)

account = {
    "email": email,
    "password": password,
}

code, result = api("GET", "/healthz")
check("Application health", code, 200)

code, result = api("POST", "/api/register", account)
check("User registration", code, 201)

code, result = api("POST", "/api/register", account)
check("Duplicate account rejection", code, 409)

code, result = api("POST", "/api/register", {
    **account, "role": "admin"
})
check("Admin role injection rejected", code, 422)

code, result = api("POST", "/api/login", {
    "email": email,
    "password": "incorrect-password",
})
check("Incorrect password rejected", code, 401)

code, result = api("POST", "/api/login", account)
check("Valid user login", code, 200)

token = result["access_token"]

code, result = api("GET", "/api/me")
check("Unauthenticated access rejected", code, 401)

code, result = api("GET", "/api/me", token="invalid-token")
check("Invalid token rejected", code, 401)

code, result = api("GET", "/api/me", token=token)
check("Authenticated profile access", code, 200)
check("Initial available credits", result["available_credits"], 100)
check("Default user role", result["role"], "user")
check("Correct profile", result["email"], email)
check("Password hash not exposed", "password_hash" in result, False)

print("\nAll authentication smoke tests passed.")
