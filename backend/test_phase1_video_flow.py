import os
import sys
import subprocess
import requests
import json
import time

# Ensure imageio_ffmpeg can generate test video
import imageio_ffmpeg

BASE_URL = "http://127.0.0.1:8001"

def generate_sample_test_video(output_path: str):
    """Generates a short 2-second valid video file with audio using the bundled FFmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "lavfi",
        "-i", "testsrc=duration=2:size=640x360:rate=24",
        "-f", "lavfi",
        "-i", "sine=frequency=1000:duration=2",
        "-c:v", "libvpx",
        "-c:a", "libvorbis",
        output_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        # Fallback to simple container if libvpx isn't default
        cmd_fallback = [
            ffmpeg_exe,
            "-y",
            "-f", "lavfi",
            "-i", "testsrc=duration=2:size=320x240:rate=15",
            "-f", "lavfi",
            "-i", "sine=frequency=440:duration=2",
            output_path
        ]
        subprocess.run(cmd_fallback, check=True)
    assert os.path.exists(output_path) and os.path.getsize(output_path) > 0, "Test video generation failed."

def run_tests():
    print("=" * 60)
    print("  PHASE 1: End-to-End Automated Verification Test")
    print("=" * 60)

    # 1. Check Backend Health
    print("\n[Step 1] Checking Backend Health on port 8001...")
    try:
        r = requests.get(f"{BASE_URL}/api/v1/health")
        print(f"Health Response ({r.status_code}): {r.json()}")
        assert r.status_code == 200
    except Exception as e:
        print(f"Error connecting to backend: {e}")
        print("Please ensure FastAPI server is running on port 8001.")
        sys.exit(1)

    # 2. Authenticate
    print("\n[Step 2] Authenticating test user...")
    login_data = {
        "email": "test_video_user@example.com",
        "password": "Password123!"
    }
    # Try register first
    reg_r = requests.post(f"{BASE_URL}/api/v1/auth/register", json={
        "email": login_data["email"],
        "password": login_data["password"],
        "full_name": "Video Test Candidate"
    })
    
    login_r = requests.post(f"{BASE_URL}/api/v1/auth/login", json=login_data)
    if login_r.status_code != 200:
        # Try existing credentials
        login_r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "email": "tanvimangal89@gmail.com",
            "password": "Tanvi123@"
        })
    
    assert login_r.status_code == 200, f"Authentication failed: {login_r.text}"
    token = login_r.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
    print("Authentication successful, JWT token obtained.")

    # 3. Start Interview
    print("\n[Step 3] Initializing Interview Session...")
    start_payload = {
        "role": "Fullstack Engineer",
        "company": "Google",
        "difficulty": "Medium",
        "interview_type": "Technical",
        "persona": "Friendly Mentor",
        "duration": 15
    }
    start_r = requests.post(f"{BASE_URL}/api/v1/interview/start", json=start_payload, headers=headers)
    assert start_r.status_code == 201, f"Failed to start interview: {start_r.text}"
    session_data = start_r.json()
    session_id = session_data["session_id"]
    question_id = session_data["question_id"]
    first_q = session_data["first_question"]
    print(f"Interview Started! Session ID: {session_id}, Question ID: {question_id}")
    print(f"Question Prompt: {first_q}")

    # 4. Generate Test Video
    test_video_path = os.path.join(os.path.dirname(__file__), "temp_test_recording.webm")
    print(f"\n[Step 4] Generating test candidate video recording at {test_video_path}...")
    generate_sample_test_video(test_video_path)
    print(f"Generated test video file ({os.path.getsize(test_video_path)} bytes)")

    # 5. Upload Video Recording & Trigger AI Answer Evaluation
    print(f"\n[Step 5] Uploading video to POST /api/v1/interview/question/{question_id}/record ...")
    with open(test_video_path, "rb") as vf:
        files = {"file": ("recording.webm", vf, "video/webm")}
        data = {"session_id": session_id}
        upload_r = requests.post(
            f"{BASE_URL}/api/v1/interview/question/{question_id}/record",
            headers=headers,
            files=files,
            data=data
        )

    assert upload_r.status_code == 200, f"Video upload failed ({upload_r.status_code}): {upload_r.text}"
    upload_res = upload_r.json()
    print("Video upload and processing successful!")
    print(f"- Video URL: {upload_res.get('video_url')}")
    print(f"- Audio URL: {upload_res.get('audio_url')}")
    print(f"- STT Status: {upload_res.get('transcription_status')}")
    print(f"- Candidate Transcript: {upload_res.get('transcript')}")
    
    evaluation = upload_res.get("evaluation", {})
    print(f"- Overall AI Score: {evaluation.get('overall_score')}/10")
    print(f"- Category Scores: {json.dumps(evaluation.get('category_scores', {}), indent=2)}")
    print(f"- Strengths: {evaluation.get('strengths')}")
    print(f"- Weaknesses: {evaluation.get('weaknesses')}")
    print(f"- Missing Concepts: {evaluation.get('missing_concepts')}")
    print(f"- Suggestions: {evaluation.get('suggestions')}")
    print(f"- Next Question: {upload_res.get('next_question')}")

    # 6. Verify Static Video Serving
    video_url = upload_res.get("video_url")
    print(f"\n[Step 6] Testing Static Video Serving via GET {video_url}...")
    video_static_r = requests.get(f"{BASE_URL}{video_url}")
    assert video_static_r.status_code == 200, f"Static video file returned status {video_static_r.status_code}"
    assert len(video_static_r.content) > 0, "Static video file returned empty content"
    print(f"Static video stream accessible (Status 200, {len(video_static_r.content)} bytes).")

    # 7. Verify Feedback Endpoint
    print(f"\n[Step 7] Testing GET /api/v1/interview/question/{question_id}/feedback ...")
    feedback_r = requests.get(f"{BASE_URL}/api/v1/interview/question/{question_id}/feedback", headers=headers)
    assert feedback_r.status_code == 200, f"Feedback endpoint failed: {feedback_r.text}"
    fb = feedback_r.json()
    assert fb["overall_score"] is not None
    assert fb["video_url"] == video_url
    assert fb["user_answer"] is not None
    print("Feedback endpoint verified successfully!")

    # 8. Verify Transcript Endpoint
    print(f"\n[Step 8] Testing GET /api/v1/interview/question/{question_id}/transcript ...")
    transcript_r = requests.get(f"{BASE_URL}/api/v1/interview/question/{question_id}/transcript", headers=headers)
    assert transcript_r.status_code == 200, f"Transcript endpoint failed: {transcript_r.text}"
    tr = transcript_r.json()
    assert tr["transcript"] is not None
    print(f"Transcript endpoint verified: {tr['transcript']}")

    # Clean up test video
    if os.path.exists(test_video_path):
        os.remove(test_video_path)

    print("\n" + "=" * 60)
    print("  ALL PHASE 1 TESTS PASSED SUCCESSFULLY! ")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
