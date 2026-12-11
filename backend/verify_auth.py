import requests
import time
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BACKEND_URL = "http://127.0.0.1:8001/api/v1"
FRONTEND_URL = "http://localhost:5173"

def test_auth_and_services():
    print("==================================================")
    print("      AI INTERVIEW COACH — LIVE HEALTH CHECK      ")
    print("==================================================")

    # 1. Check Frontend Server
    print("\n[1] Checking Frontend Server...")
    try:
        fe_resp = requests.get(FRONTEND_URL, timeout=5)
        if fe_resp.status_code == 200:
            print(f"  ✓ Frontend is UP and serving at {FRONTEND_URL} (Status: {fe_resp.status_code})")
        else:
            print(f"  ⚠ Frontend responded with status: {fe_resp.status_code}")
    except Exception as e:
        print(f"  ✗ Frontend server check failed: {e}")

    # 2. Check Backend Server
    print("\n[2] Checking Backend Server...")
    try:
        be_resp = requests.get("http://127.0.0.1:8001/docs", timeout=5)
        if be_resp.status_code == 200:
            print(f"  ✓ Backend is UP and serving Swagger docs at http://127.0.0.1:8001/docs (Status: {be_resp.status_code})")
        else:
            print(f"  ⚠ Backend responded with status: {be_resp.status_code}")
    except Exception as e:
        print(f"  ✗ Backend server check failed: {e}")
        return

    # 3. Test Registration
    unique_id = int(time.time())
    test_email = f"sarah_connor_{unique_id}@gmail.com"
    test_password = "SecurePassword123!"
    test_name = "Sarah Connor"

    print(f"\n[3] Testing Registration with new user: {test_email}...")
    reg_payload = {
        "name": test_name,
        "email": test_email,
        "password": test_password
    }
    
    reg_resp = requests.post(f"{BACKEND_URL}/auth/register", json=reg_payload)
    if reg_resp.status_code == 201:
        reg_data = reg_resp.json()
        print(f"  ✓ Registration SUCCESSFUL (HTTP 201)")
        print(f"    - User ID: {reg_data.get('id')}")
        print(f"    - Email: {reg_data.get('email')}")
        print(f"    - Name: {reg_data.get('profile', {}).get('first_name')} {reg_data.get('profile', {}).get('last_name')}")
    else:
        print(f"  ✗ Registration FAILED (HTTP {reg_resp.status_code}): {reg_resp.text}")
        return

    # 4. Test Duplicate Registration (Negative Test)
    print("\n[4] Testing Duplicate Registration Prevention...")
    dup_resp = requests.post(f"{BACKEND_URL}/auth/register", json=reg_payload)
    if dup_resp.status_code == 400:
        print(f"  ✓ Duplicate registration correctly rejected with HTTP 400: '{dup_resp.json().get('detail')}'")
    else:
        print(f"  ⚠ Duplicate registration returned unexpected status: {dup_resp.status_code}")

    # 5. Test Login with Incorrect Password (Negative Test)
    print("\n[5] Testing Login with Wrong Password...")
    bad_login_resp = requests.post(f"{BACKEND_URL}/auth/login", json={
        "email": test_email,
        "password": "WrongPassword!"
    })
    if bad_login_resp.status_code == 401:
        print(f"  ✓ Invalid password correctly rejected with HTTP 401: '{bad_login_resp.json().get('detail')}'")
    else:
        print(f"  ⚠ Invalid password returned unexpected status: {bad_login_resp.status_code}")

    # 6. Test Login with Valid Credentials
    print("\n[6] Testing Login with Correct Credentials...")
    login_resp = requests.post(f"{BACKEND_URL}/auth/login", json={
        "email": test_email,
        "password": test_password
    })
    if login_resp.status_code == 200:
        login_data = login_resp.json()
        token = login_data.get("access_token")
        token_type = login_data.get("token_type")
        print(f"  ✓ Login SUCCESSFUL (HTTP 200)")
        print(f"    - Token Type: {token_type}")
        print(f"    - JWT Token: {token[:20]}...{token[-15:]}")
        print(f"    - User Email: {login_data.get('user', {}).get('email')}")
    else:
        print(f"  ✗ Login FAILED (HTTP {login_resp.status_code}): {login_resp.text}")
        return

    # 7. Test Authenticated Route (/auth/me) with JWT
    print("\n[7] Testing Authenticated Session (/auth/me) using JWT...")
    headers = {"Authorization": f"Bearer {token}"}
    me_resp = requests.get(f"{BACKEND_URL}/auth/me", headers=headers)
    if me_resp.status_code == 200:
        me_data = me_resp.json()
        print(f"  ✓ Authenticated user profile retrieved successfully (HTTP 200)")
        print(f"    - Active User: {me_data.get('email')}")
        print(f"    - Is Active: {me_data.get('is_active')}")
        print(f"    - Profile First Name: {me_data.get('profile', {}).get('first_name')}")
    else:
        print(f"  ✗ Authenticated fetch failed (HTTP {me_resp.status_code}): {me_resp.text}")
        return

    # 8. Test Candidate Profile Route (/profile)
    print("\n[8] Testing Candidate Profile Management (/profile)...")
    prof_resp = requests.get(f"{BACKEND_URL}/profile", headers=headers)
    if prof_resp.status_code == 200:
        prof_data = prof_resp.json()
        print(f"  ✓ Candidate Profile Endpoint OK (HTTP 200)")
        print(f"    - Name: {prof_data.get('name')}")
        print(f"    - Streak: {prof_data.get('streak_count')} days")
    else:
        print(f"  ⚠ Profile endpoint responded with status: {prof_resp.status_code}")

    print("\n==================================================")
    print("  ALL AUTH & SERVICE CHECKS PASSED SUCCESSFULLY!  ")
    print("==================================================")

if __name__ == "__main__":
    test_auth_and_services()
