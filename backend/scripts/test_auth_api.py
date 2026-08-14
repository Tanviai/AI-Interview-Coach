"""API smoke tests for Phase 2 auth endpoints."""
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"


def request(method: str, path: str, data: dict | None = None, token: str | None = None):
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{BASE}{path}", data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = raw
        return e.code, body


if __name__ == "__main__":
    print("=== Health ===")
    status, body = request("GET", "/health")
    print(status, body)

    print("=== Register ===")
    status, body = request(
        "POST",
        "/auth/register",
        {"name": "Jane Doe", "email": "phase2test@example.com", "password": "secret123"},
    )
    print(status, body)

    if status == 201:
        print("=== Login ===")
        status, body = request(
            "POST",
            "/auth/login",
            {"email": "phase2test@example.com", "password": "secret123"},
        )
        print(status, body)
        token = body.get("access_token")
        if token:
            print("=== Me ===")
            status, body = request("GET", "/auth/me", token=token)
            print(status, body)

        print("=== Invalid login ===")
        status, body = request(
            "POST",
            "/auth/login",
            {"email": "phase2test@example.com", "password": "wrongpassword"},
        )
        print(status, body)

        print("=== Me without token ===")
        status, body = request("GET", "/auth/me")
        print(status, body)
