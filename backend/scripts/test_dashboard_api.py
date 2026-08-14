"""Dashboard API smoke tests (requires running backend + valid JWT)."""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000/api/v1")
EMAIL = os.environ.get("TEST_EMAIL", "phase2test@example.com")
PASSWORD = os.environ.get("TEST_PASSWORD", "secret123")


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


def main():
    print("=== Login ===")
    status, body = request("POST", "/auth/login", {"email": EMAIL, "password": PASSWORD})
    print(status, body)
    if status != 200:
        print("Login failed; set TEST_EMAIL/TEST_PASSWORD or register first.")
        sys.exit(1)

    token = body["access_token"]

    print("\n=== Dashboard without token (expect 401) ===")
    status, body = request("GET", "/dashboard/summary")
    print(status, body)

    endpoints = [
        "/dashboard/summary",
        "/dashboard/performance",
        "/dashboard/recent-interviews",
        "/dashboard/achievements",
    ]

    for path in endpoints:
        print(f"\n=== GET {path} ===")
        status, body = request("GET", path, token=token)
        print(status, json.dumps(body, indent=2) if isinstance(body, (dict, list)) else body)


if __name__ == "__main__":
    main()
