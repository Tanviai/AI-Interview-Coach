import requests
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BASE_URL = "http://127.0.0.1:8001/api/v1"

def run_tests():
    print("=== Starting Full MVP Verification Test Suite ===")
    
    # 1. Register / Login test user
    email = "candidate_mvp@test.com"
    password = "Password123!"

    # Try registering
    reg_resp = requests.post(f"{BASE_URL}/auth/register", json={
        "name": "Candidate Jane",
        "email": email,
        "password": password
    })
    print(f"1. Auth Register status: {reg_resp.status_code}")

    # Login to get JWT
    login_resp = requests.post(f"{BASE_URL}/auth/login", json={
        "email": email,
        "password": password
    })
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("2. Auth Login successful, JWT obtained.")

    # 2. Test Profile Endpoints
    prof_get = requests.get(f"{BASE_URL}/profile", headers=headers)
    assert prof_get.status_code == 200, f"Profile get failed: {prof_get.text}"
    print(f"3. Profile GET verified: email={prof_get.json()['email']}")

    prof_put = requests.put(f"{BASE_URL}/profile", headers=headers, json={
        "name": "Jane Candidate",
        "college": "MIT",
        "branch": "Computer Science",
        "graduation_year": "2025",
        "target_company": "Google",
        "target_role": "AI Engineer",
        "skills": "Python, React, PyTorch, FastAPI",
        "github": "https://github.com/janecandidate",
        "bio": "Passionate about full-stack engineering."
    })
    assert prof_put.status_code == 200, f"Profile update failed: {prof_put.text}"
    print(f"4. Profile PUT verified: name={prof_put.json()['name']}, college={prof_put.json()['college']}")

    # 3. Test Interview Start
    start_resp = requests.post(f"{BASE_URL}/interview/start", headers=headers, json={
        "role": "Frontend Developer",
        "company": "Google",
        "difficulty": "Medium",
        "interview_type": "Technical",
        "persona": "Friendly Mentor",
        "duration": 15
    })
    assert start_resp.status_code == 201, f"Interview start failed: {start_resp.text}"
    session_data = start_resp.json()
    session_id = session_data["session_id"]
    question_id = session_data["question_id"]
    print(f"5. Interview Start verified: session_id={session_id}, first_q={session_data['first_question'][:40]}...")

    # 4. Test Interview Answer with STAR evaluator
    answer_resp = requests.post(f"{BASE_URL}/interview/answer", headers=headers, json={
        "session_id": session_id,
        "question_id": question_id,
        "answer": "When I was leading my frontend capstone project, our goal was to optimize page render speed. I implemented code splitting, memoized expensive components, and added Redis caching on the API. As a result, page load times improved by 45% and user retention grew by 20%."
    })
    assert answer_resp.status_code == 200, f"Answer submit failed: {answer_resp.text}"
    ans_json = answer_resp.json()
    print(f"6. Interview Answer submitted: score={ans_json['score']}, progress={ans_json['progress']}%")
    if ans_json.get("star_analysis"):
        print(f"   STAR Score: {ans_json['star_analysis']['star_score']}/100, Missing: {ans_json['star_analysis']['missing_sections']}")

    # 5. Test Interview Finish
    finish_resp = requests.post(f"{BASE_URL}/interview/finish", headers=headers, json={
        "session_id": session_id
    })
    assert finish_resp.status_code == 200, f"Interview finish failed: {finish_resp.text}"
    report = finish_resp.json()
    print(f"7. Interview Finish verified: overall_score={report['overall_score']}%, star_score={report.get('star_score', 'N/A')}%")

    # 6. Test Interview Report & PDF Download
    rep_resp = requests.get(f"{BASE_URL}/interview/report/{session_id}", headers=headers)
    assert rep_resp.status_code == 200, f"Report get failed: {rep_resp.text}"
    print(f"8. Interview Report GET verified: {len(report['strengths'])} strengths, {len(report['recommendations'])} recommendations.")

    pdf_resp = requests.get(f"{BASE_URL}/interview/report/{session_id}/pdf", headers=headers)
    assert pdf_resp.status_code == 200, f"PDF generation failed: {pdf_resp.status_code}"
    assert len(pdf_resp.content) > 1000, "PDF content seems too small"
    print(f"9. Interview PDF Generation verified: {len(pdf_resp.content)} bytes generated successfully via ReportLab.")

    # 7. Test Interview History
    hist_resp = requests.get(f"{BASE_URL}/interview/history", headers=headers)
    assert hist_resp.status_code == 200, f"History get failed: {hist_resp.text}"
    print(f"10. Interview History verified: {len(hist_resp.json())} sessions listed.")

    # 8. Test Coding Practice Endpoints
    code_q_resp = requests.get(f"{BASE_URL}/coding/questions", headers=headers)
    assert code_q_resp.status_code == 200, f"Coding questions failed: {code_q_resp.text}"
    questions = code_q_resp.json()
    print(f"11. Coding Questions verified: {len(questions)} problems available.")

    # Run code
    run_resp = requests.post(f"{BASE_URL}/coding/run", headers=headers, json={
        "question_id": 1,
        "language": "python",
        "code": "print('[0, 1]')"
    })
    assert run_resp.status_code == 200, f"Coding run failed: {run_resp.text}"
    print(f"12. Coding Run verified: time={run_resp.json()['execution_time_ms']}ms, passed={run_resp.json()['passed_tests']}/{run_resp.json()['total_tests']}")

    # Submit code
    submit_resp = requests.post(f"{BASE_URL}/coding/submit", headers=headers, json={
        "question_id": 1,
        "language": "python",
        "code": "print('[0, 1]')"
    })
    assert submit_resp.status_code == 200, f"Coding submit failed: {submit_resp.text}"
    print(f"13. Coding Submit verified: status={submit_resp.json()['status']}")

    # 9. Test Career Mentor Endpoints
    mentor_resp = requests.post(f"{BASE_URL}/mentor/chat", headers=headers, json={
        "message": "What is the best way to structure my resume for placements?"
    })
    assert mentor_resp.status_code == 200, f"Mentor chat failed: {mentor_resp.text}"
    print(f"14. Career Mentor Chat verified: reply={mentor_resp.json()['reply'][:60]}...")

    mentor_hist = requests.get(f"{BASE_URL}/mentor/history", headers=headers)
    assert mentor_hist.status_code == 200, f"Mentor history failed: {mentor_hist.text}"
    print(f"15. Career Mentor History verified: {len(mentor_hist.json())} messages recorded.")

    # 10. Test Dashboard updates
    dash_resp = requests.get(f"{BASE_URL}/dashboard/summary", headers=headers)
    assert dash_resp.status_code == 200, f"Dashboard summary failed: {dash_resp.text}"
    dash_data = dash_resp.json()
    print(f"16. Dashboard Summary verified: interviews={dash_data['total_interviews']}, avg_score={dash_data['average_score']:.1f}%")

    print("\n🎉 ALL 16 TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    run_tests()
