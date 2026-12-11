import os
import sys
import subprocess
import requests
import json
import time
import imageio_ffmpeg

BASE_URL = "http://127.0.0.1:8001"

def generate_sample_test_video(output_path: str, duration_sec: int = 2):
    """Generates a short valid WebM video file with audio track using bundled FFmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "lavfi",
        "-i", f"testsrc=duration={duration_sec}:size=640x360:rate=24",
        "-f", "lavfi",
        "-i", f"sine=frequency=1000:duration={duration_sec}",
        "-c:v", "libvpx",
        "-c:a", "libvorbis",
        output_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        cmd_fallback = [
            ffmpeg_exe,
            "-y",
            "-f", "lavfi",
            "-i", f"testsrc=duration={duration_sec}:size=320x240:rate=15",
            "-f", "lavfi",
            "-i", f"sine=frequency=440:duration={duration_sec}",
            output_path
        ]
        subprocess.run(cmd_fallback, check=True)
    assert os.path.exists(output_path) and os.path.getsize(output_path) > 0, "Video generation failed."

def run_phase2_verification():
    print("=" * 70)
    print("  PHASE 2: AI Voice Interviewer & 5-Question Conversational Flow Test")
    print("=" * 70)

    # 1. Check Backend Health
    print("\n[Step 1] Checking Backend Health...")
    try:
        r = requests.get(f"{BASE_URL}/api/v1/health", timeout=5)
        assert r.status_code == 200, f"Health check failed: {r.status_code}"
        print(f"Backend is online: {r.json()}")
    except Exception as e:
        print(f"Error connecting to backend: {e}")
        sys.exit(1)

    # 2. Authenticate
    print("\n[Step 2] Authenticating test user...")
    login_data = {
        "email": "phase2_voice_tester@example.com",
        "password": "Password123!"
    }
    requests.post(f"{BASE_URL}/api/v1/auth/register", json={
        "email": login_data["email"],
        "password": login_data["password"],
        "full_name": "Phase2 Voice Candidate"
    })
    
    login_r = requests.post(f"{BASE_URL}/api/v1/auth/login", json=login_data)
    if login_r.status_code != 200:
        login_r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "email": "tanvimangal89@gmail.com",
            "password": "Tanvi123@"
        })
    assert login_r.status_code == 200, f"Authentication failed: {login_r.text}"
    token = login_r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("User authenticated successfully. JWT token acquired.")

    # 3. Start 5-Question Mock Interview (Duration: 30 minutes)
    print("\n[Step 3] Initializing 5-Question Voice Interview Session...")
    start_payload = {
        "role": "Senior Fullstack Engineer",
        "company": "Google",
        "difficulty": "Hard",
        "interview_type": "Technical",
        "experience_level": "Senior",
        "persona": "Friendly Mentor",
        "duration": 30  # 30 mins -> exactly 5 questions
    }
    start_r = requests.post(f"{BASE_URL}/api/v1/interview/start", json=start_payload, headers=headers)
    assert start_r.status_code == 201, f"Failed to start interview: {start_r.text}"
    session_info = start_r.json()
    session_id = session_info["session_id"]
    total_q = session_info["total_questions"]
    curr_q_id = session_info["question_id"]
    first_q_text = session_info["first_question"]
    q1_audio_url = session_info.get("question_audio_url")

    print(f"Session Created -> ID: {session_id}, Total Questions: {total_q}")
    print(f"Experience Level: {session_info.get('experience_level')}")
    print(f"Q1 Prompt: \"{first_q_text}\"")
    print(f"Q1 Audio URL: {q1_audio_url}")

    assert total_q == 5, f"Expected 5 questions for 30m interview, got {total_q}"
    assert q1_audio_url, "Initial question must have a spoken TTS audio URL"

    # Verify Q1 spoken audio file is accessible
    q1_audio_resp = requests.get(f"{BASE_URL}{q1_audio_url}")
    assert q1_audio_resp.status_code == 200, f"Q1 audio URL returned {q1_audio_resp.status_code}"
    assert len(q1_audio_resp.content) > 1000, "Q1 audio file is too small or empty"
    print(f"Q1 TTS Audio verified -> Status 200 ({len(q1_audio_resp.content)} bytes)")

    # 4. Test on-demand TTS generation endpoint
    print("\n[Step 4] Verifying On-Demand TTS Endpoint POST /api/v1/interview/question/{id}/tts ...")
    tts_resp = requests.post(f"{BASE_URL}/api/v1/interview/question/{curr_q_id}/tts", headers=headers)
    assert tts_resp.status_code == 200, f"TTS endpoint failed: {tts_resp.text}"
    tts_data = tts_resp.json()
    assert tts_data.get("question_audio_url") == q1_audio_url, "TTS endpoint returned mismatched audio URL"
    print("On-demand TTS endpoint verified successfully.")

    # 5. Conduct full 5-question interview loop
    test_video_path = os.path.join(os.path.dirname(__file__), "temp_phase2_answer.webm")
    generate_sample_test_video(test_video_path, duration_sec=2)

    follow_ups_detected = 0

    for q_idx in range(1, total_q + 1):
        print(f"\n--- [Step 5.{q_idx}] Answering Question {q_idx} of {total_q} (Question ID: {curr_q_id}) ---")
        
        with open(test_video_path, "rb") as vf:
            files = {"file": ("answer.webm", vf, "video/webm")}
            data = {"session_id": session_id}
            upload_r = requests.post(
                f"{BASE_URL}/api/v1/interview/question/{curr_q_id}/record",
                headers=headers,
                files=files,
                data=data
            )
        
        assert upload_r.status_code == 200, f"Upload failed on Q{q_idx}: {upload_r.text}"
        res = upload_r.json()

        # Verify transcription & evaluation
        transcript = res.get("transcript")
        evaluation = res.get("evaluation", {})
        overall_score = evaluation.get("overall_score")
        cat_scores = evaluation.get("category_scores", {})
        
        print(f"[OK] Candidate Transcript: \"{transcript[:100]}...\"")
        print(f"[OK] AI Overall Score: {overall_score}/10")
        print(f"[OK] Category Scores: Relevance={cat_scores.get('relevance')}, Tech={cat_scores.get('technical_correctness')}, Structure={cat_scores.get('answer_structure')}")
        print(f"[OK] Strengths: {evaluation.get('strengths')}")
        print(f"[OK] Suggestions: {evaluation.get('suggestions')}")

        assert overall_score is not None, "Evaluation must provide overall_score"
        assert len(cat_scores) >= 5, "Evaluation must provide detailed category scores"

        is_finished = res.get("is_finished", False)

        if q_idx < total_q:
            assert not is_finished, f"Interview should not finish at question {q_idx}"
            next_q_text = res.get("next_question")
            next_q_id = res.get("next_question_id")
            next_audio_url = res.get("next_question_audio_url")
            is_follow_up = res.get("is_follow_up", False)
            follow_up_ctx = res.get("follow_up_context")

            print(f"[OK] Next Question #{q_idx+1}: \"{next_q_text}\"")
            print(f"[OK] Next Question Audio URL: {next_audio_url}")
            print(f"[OK] Is Follow-Up: {is_follow_up} (Context: {follow_up_ctx})")

            assert next_q_text, f"Expected next question text for Q{q_idx+1}"
            assert next_q_id, f"Expected next question id for Q{q_idx+1}"
            assert next_audio_url, f"Expected TTS voice audio for Q{q_idx+1}"

            # Verify next question TTS audio file
            audio_get = requests.get(f"{BASE_URL}{next_audio_url}")
            assert audio_get.status_code == 200, f"Failed to retrieve TTS audio for Q{q_idx+1}"
            assert len(audio_get.content) > 1000, f"TTS audio for Q{q_idx+1} is empty"

            if is_follow_up:
                follow_ups_detected += 1

            curr_q_id = next_q_id
        else:
            assert is_finished, "Interview must be marked as finished after the 5th question"
            print("[OK] Final question reached: is_finished = True")

    # 6. Verify Session History Preservation
    print("\n[Step 6] Verifying Session History Preservation...")
    session_r = requests.get(f"{BASE_URL}/api/v1/interview/session/{session_id}", headers=headers)
    assert session_r.status_code == 200, f"Failed to fetch session: {session_r.text}"
    session_data = session_r.json()
    questions_list = session_data.get("questions", [])
    print(f"Preserved Questions Count in DB: {len(questions_list)}")
    assert len(questions_list) == 5, f"Expected 5 questions in history, found {len(questions_list)}"
    for q in questions_list:
        assert q.get("user_answer") is not None, f"Question {q['question_number']} answer missing in history"
        assert q.get("score") is not None, f"Question {q['question_number']} score missing in history"
        assert q.get("question_audio_url") is not None, f"Question {q['question_number']} audio URL missing"
    print("Session history integrity verified.")

    # 7. Complete Interview & Generate Final Assessment Report
    print("\n[Step 7] Concluding Session via POST /api/v1/interview/session/{session_id}/finish ...")
    finish_r = requests.post(f"{BASE_URL}/api/v1/interview/session/{session_id}/finish", headers=headers)
    assert finish_r.status_code == 200, f"Finish session failed: {finish_r.text}"
    report_data = finish_r.json()
    print(f"Interview Status: Completed")
    print(f"Overall Candidate Score: {report_data.get('overall_score')}/10")
    print(f"STAR Score: {report_data.get('star_score')}/100")
    print(f"Communication Score: {report_data.get('communication_score')}/10")
    print(f"Technical Score: {report_data.get('technical_score')}/10")
    print(f"Report Strengths: {report_data.get('strengths')}")
    print(f"Report Recommendations: {report_data.get('recommendations')}")

    assert report_data.get("overall_score") is not None, "Report must have overall_score"
    assert len(report_data.get("questions", [])) == 5, "Report must contain all 5 answered questions"

    # 8. Test Downloadable PDF Report
    print("\n[Step 8] Testing PDF Report Download GET /api/v1/interview/report/{session_id}/pdf ...")
    pdf_r = requests.get(f"{BASE_URL}/api/v1/interview/report/{session_id}/pdf", headers=headers)
    assert pdf_r.status_code == 200, f"PDF report download failed: {pdf_r.status_code}"
    assert "application/pdf" in pdf_r.headers.get("Content-Type", ""), "Response is not PDF"
    assert len(pdf_r.content) > 5000, "PDF file is too small or corrupted"
    print(f"PDF Report generated successfully ({len(pdf_r.content)} bytes).")

    # Clean up test file
    if os.path.exists(test_video_path):
        os.remove(test_video_path)

    print("\n" + "=" * 70)
    print("  PHASE 2 ALL TESTS PASSED: 5-Question Voice Interview Flow Complete! ")
    print(f"  Follow-up questions tested: {follow_ups_detected} follow-up(s) triggered")
    print("=" * 70)

if __name__ == "__main__":
    run_phase2_verification()
