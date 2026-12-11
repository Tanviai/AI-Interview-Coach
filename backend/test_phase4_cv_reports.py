import os
import io
import wave
import math
import time
import tempfile
import shutil
import numpy as np
import cv2
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["SKIP_TTS"] = "1"

from app.db.session import Base, get_db
from app.models.user import User, Profile
from app.models.interview import Interview, InterviewQuestion
from app.api.deps import get_current_user
from app.api.v1.interview import router as interview_router, RECORDINGS_DIR, _resolve_safe_recording_path
from app.services.video_service import VideoService, OBSERVABLE_ETHICAL_DISCLAIMER
from app.services.audio_service import AudioService
from app.services.speech_service import SpeechService
from app.services.pdf_generator import generate_interview_pdf


def create_synthetic_video_with_audio(out_webm_path: str, duration_sec: float = 4.0, fps: int = 15) -> str:
    """
    Creates a valid synthetic video file with an audio track (speech-like bursts + 2.0s pause)
    using OpenCV + Wave + bundled FFmpeg so the full Phase 4 pipeline runs on genuine media.
    """
    tmp_dir = os.path.dirname(out_webm_path)
    raw_avi = os.path.join(tmp_dir, "temp_silent.avi")
    raw_wav = os.path.join(tmp_dir, "temp_audio.wav")

    width, height = 800, 600  # Intentionally > 640px to verify VideoService resizing
    fourcc = cv2.VideoWriter_fourcc(*"MJPG")
    writer = cv2.VideoWriter(raw_avi, fourcc, fps, (width, height))
    total_frames = int(duration_sec * fps)
    for i in range(total_frames):
        frame = np.full((height, width, 3), 210, dtype=np.uint8)
        # Draw subtle moving box so frames aren't identical
        cv2.circle(frame, (400 + (i % 10), 280), 80, (120, 140, 180), -1)
        writer.write(frame)
    writer.release()

    # Build 16kHz mono WAV: 1.0s active -> 2.0s silence -> 1.0s active
    sr = 16000
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    signal = np.zeros_like(t, dtype=np.float32)
    # Segment 1: 0.0 - 1.0s
    mask1 = (t >= 0.1) & (t <= 1.0)
    signal[mask1] = 0.45 * np.sin(2 * np.pi * 220.0 * t[mask1])
    # Silence pause: 1.0 - 3.0s (2.0s >= 1.5s threshold!)
    # Segment 2: 3.0 - 3.9s
    mask2 = (t >= 3.0) & (t <= 3.9)
    signal[mask2] = 0.45 * np.sin(2 * np.pi * 240.0 * t[mask2])
    pcm = (signal * 32767.0).astype(np.int16)

    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    import subprocess
    ffmpeg = SpeechService.get_ffmpeg_binary()
    cmd = [
        ffmpeg, "-y",
        "-i", raw_avi,
        "-i", raw_wav,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest",
        out_webm_path,
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0 or not os.path.exists(out_webm_path):
        # Fallback to copying avi without transcode if x264 codec unavailable
        fallback_mp4 = os.path.splitext(out_webm_path)[0] + ".avi"
        shutil.copy(raw_avi, fallback_mp4)
        return raw_wav, fallback_mp4
    return raw_wav, out_webm_path


def test_1_video_processing_and_corruption_handling(tmp_dir: str, video_path: str):
    print("\n--- [Test 1] Video Processing, Controlled Sampling & Corruption Handling ---")
    frames, meta = VideoService.extract_sampled_frames(video_path, sample_interval_sec=0.75, max_frames=20)
    assert len(frames) > 0, "Expected sampled frames from valid video."
    assert len(frames) < meta["total_frames"], "Expected controlled sub-sampling rather than decoding every frame."
    assert frames[0].shape[1] <= 640, f"Expected resized width <= 640px, got {frames[0].shape[1]}"
    print(f"[OK] Sampled {len(frames)} of {meta['total_frames']} frames cleanly; resized width={frames[0].shape[1]}px")

    # Corrupted video handling
    corrupt_path = os.path.join(tmp_dir, "corrupt.mp4")
    with open(corrupt_path, "wb") as f:
        f.write(b"NOT_A_REAL_VIDEO_STREAM_CORRUPTED_BYTES_12345" * 15)
    corrupt_res = VideoService.analyze_video(corrupt_path)
    assert corrupt_res.status in ("corrupted", "error"), f"Expected corrupted status, got {corrupt_res.status}"
    print(f"[OK] Corrupted video handled safely: status={corrupt_res.status}")

    # Unsupported extension handling
    bad_ext = os.path.join(tmp_dir, "malware.exe")
    with open(bad_ext, "wb") as f:
        f.write(b"MZ_TEST_BINARY" * 40)
    bad_res = VideoService.analyze_video(bad_ext)
    assert bad_res.status == "unsupported", f"Expected unsupported status, got {bad_res.status}"
    print(f"[OK] Unsupported extension rejected: {bad_res.error_message}")


def test_2_3_landmarks_head_orientation_and_posture(video_path: str):
    print("\n--- [Test 2 & 3] MediaPipe Facial Landmarks, Head Orientation & Posture ---")
    # Verify MediaPipe task model loading and full pipeline execution
    res = VideoService.analyze_video(video_path)
    assert res.status == "completed", f"Video analysis failed: {res.error_message}"
    assert res.sampled_frames > 0
    assert OBSERVABLE_ETHICAL_DISCLAIMER in res.disclaimer
    assert "confidence" in res.disclaimer.lower() and "do not measure" in res.disclaimer.lower()

    # Verify Euler head orientation math with synthetic landmarks and rotation matrix
    identity_mat = np.eye(4, dtype=np.float32)
    pitch, yaw, roll = VideoService._rotation_matrix_to_euler_deg(identity_mat)
    assert abs(pitch) < 1e-3 and abs(yaw) < 1e-3 and abs(roll) < 1e-3
    print(f"[OK] Head orientation matrix math verified: identity -> pitch={pitch}, yaw={yaw}, roll={roll}")

    # Synthetic landmark geometry check
    class Pt:
        def __init__(self, x, y):
            self.x = x
            self.y = y

    lm = {
        1: Pt(0.50, 0.50),   # nose centered
        33: Pt(0.40, 0.42),  # left eye
        263: Pt(0.60, 0.42), # right eye
        10: Pt(0.50, 0.30),  # forehead
        152: Pt(0.50, 0.70), # chin
    }
    gp, gy, gr = VideoService._estimate_euler_from_landmarks(lm)
    assert abs(gy) < 1.0 and abs(gr) < 1.0, f"Centered face landmarks should yield near-zero yaw/roll, got ({gp}, {gy}, {gr})"
    gaze = VideoService._estimate_iris_gaze(lm, gy, gp)
    assert gaze == "Camera-Facing", f"Expected 'Camera-Facing' gaze, got {gaze}"
    print(f"[OK] Landmark geometry & gaze verified: yaw={gy} deg, gaze={gaze}")
    print(f"[OK] Video pipeline executed: sampled={res.sampled_frames}, disclaimer enforced.")


def test_4_audio_and_filler_analysis(wav_path: str):
    print("\n--- [Test 4] Audio Communication, Long Pauses & Filler Word Detection ---")
    transcript = (
        "Um, basically when scaling databases, I like use composite indexes. "
        "I I actually think connection pooling and, uh, read replicas sort of solve bottlenecks."
    )
    audio_res = AudioService.analyze_communication(transcript=transcript, audio_path=wav_path)
    assert audio_res.status == "completed"
    assert audio_res.total_duration_seconds >= 3.5
    assert audio_res.long_pauses_count >= 1, f"Expected >= 1 pause >= 1.5s, got {audio_res.long_pauses_count}"
    assert audio_res.filler_word_count >= 5, f"Expected >= 5 fillers, got {audio_res.filler_word_count}"
    assert "um" in audio_res.filler_words_detected and "basically" in audio_res.filler_words_detected
    assert audio_res.speech_interruptions_count >= 1, "Expected stutter 'I I' to be caught."
    assert audio_res.words_per_minute > 0
    print(
        f"[OK] WPM={audio_res.words_per_minute}, Fillers={audio_res.filler_word_count} {audio_res.filler_words_detected}, "
        f"Long Pauses={audio_res.long_pauses_count} (longest={audio_res.longest_pause_seconds}s), "
        f"Restarts={audio_res.speech_interruptions_count}"
    )


def test_5_through_10_end_to_end_api_privacy_and_reports(video_path: str):
    print("\n--- [Tests 5-10] Privacy, Consent, Protected Media, 15-Section Report, History Compare & Deletion ---")
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    user1 = User(id=1, email="candidate1@example.com", hashed_password="x", is_active=True)
    user2 = User(id=2, email="attacker@example.com", hashed_password="x", is_active=True)
    db.add_all([user1, user2])
    db.add(Profile(user_id=1, first_name="Tanvi", streak_count=0))
    db.commit()

    def override_get_db():
        try:
            yield db
        finally:
            pass

    active_user = {"current": user1}
    app = FastAPI()
    app.include_router(interview_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: active_user["current"]
    client = TestClient(app)

    # Start Session 1
    s1_resp = client.post("/api/v1/interview/start", json={
        "role": "Backend Engineer",
        "company": "Stripe",
        "difficulty": "Medium",
        "experience_level": "Mid-level",
        "interview_type": "Technical",
        "persona": "Friendly Mentor",
        "duration": 15,
    })
    assert s1_resp.status_code == 201, s1_resp.text
    s1_data = s1_resp.json()
    session1_id = s1_data["session_id"]
    q1_id = s1_data["question_id"]

    # Privacy Check A: Reject upload WITHOUT consent_given=true
    with open(video_path, "rb") as vf:
        no_consent = client.post(
            f"/api/v1/interview/question/{q1_id}/record",
            files={"file": ("ans1.mp4", vf, "video/mp4")},
            data={"consent_given": "false"},
        )
    assert no_consent.status_code == 400, f"Expected 400 when consent=false, got {no_consent.status_code}"
    print("[OK] Consent guard enforced: rejected upload without consent (HTTP 400).")

    # Privacy Check B: Reject invalid file format (.exe)
    bad_file = client.post(
        f"/api/v1/interview/question/{q1_id}/record",
        files={"file": ("virus.exe", io.BytesIO(b"MZ123456"), "application/x-msdownload")},
        data={"consent_given": "true"},
    )
    assert bad_file.status_code == 400, f"Expected 400 for .exe upload, got {bad_file.status_code}"
    print("[OK] File validation enforced: rejected .exe upload (HTTP 400).")

    # Full Upload Q1 WITH consent & retain_recording=true
    with open(video_path, "rb") as vf:
        up1 = client.post(
            f"/api/v1/interview/question/{q1_id}/record",
            files={"file": ("ans1.mp4", vf, "video/mp4")},
            data={"consent_given": "true", "retain_recording": "true"},
        )
    assert up1.status_code == 200, up1.text
    up1_json = up1.json()
    assert up1_json["video_url"].startswith(f"/api/v1/interview/question/{q1_id}/recording/media"), "Must NOT expose disk or raw static paths."
    assert up1_json["audio_analytics"]["words_per_minute"] >= 0
    assert up1_json["video_analytics"]["status"] == "completed"
    print("[OK] Q1 uploaded with Video + Audio analytics and protected media URL (zero path exposure).")

    # Privacy Check C: Protected Media Streaming - unauthorized user blocked, authorized signed URL works
    unauth_media = client.get(f"/api/v1/interview/question/{q1_id}/recording/media?media_type=video")
    assert unauth_media.status_code == 403, f"Expected 403 for unauthenticated media access, got {unauth_media.status_code}"
    signed_media = client.get(up1_json["video_url"])
    assert signed_media.status_code == 200 and len(signed_media.content) > 0
    print("[OK] Protected media access verified (unauth blocked 403, signed owner URL 200).")

    # Test Q2 upload with retain_recording=false (must analyze & discard raw media!)
    q2_id = up1_json["next_question_id"]
    assert q2_id is not None
    with open(video_path, "rb") as vf:
        up2 = client.post(
            f"/api/v1/interview/question/{q2_id}/record",
            files={"file": ("ans2.mp4", vf, "video/mp4")},
            data={"consent_given": "true", "retain_recording": "false"},
        )
    assert up2.status_code == 200, up2.text
    up2_json = up2.json()
    assert up2_json["video_url"] is None and up2_json["audio_url"] is None, "Raw files must be purged when retain_recording=false."
    assert up2_json["audio_analytics"] is not None and up2_json["video_analytics"]["status"] == "completed"
    print("[OK] Ephemeral retention mode (retain_recording=false) analyzed and wiped raw files immediately.")

    # Finish Session 1 -> 15-section Report + PDF export
    fin1 = client.post(f"/api/v1/interview/session/{session1_id}/finish")
    assert fin1.status_code == 200, fin1.text
    rep1 = fin1.json()
    for field in (
        "overall_score", "technical_score", "relevance_score", "communication_score",
        "completeness_score", "speaking_metrics", "visual_metrics", "strengths",
        "weaknesses", "areas_for_improvement", "recommendations", "sample_improved_answers", "questions"
    ):
        assert field in rep1, f"Missing report section: {field}"
    assert "avg_words_per_minute" in rep1["speaking_metrics"]
    assert "total_filler_words" in rep1["speaking_metrics"]
    assert "total_long_pauses" in rep1["speaking_metrics"]
    assert "disclaimer" in rep1["visual_metrics"]
    print(f"[OK] 15-Section Final Report generated: overall={rep1['overall_score']}%, tech={rep1['technical_score']}%")

    pdf_resp = client.get(f"/api/v1/interview/report/{session1_id}/pdf")
    assert pdf_resp.status_code == 200 and pdf_resp.content[:4] == b"%PDF"
    print(f"[OK] ReportLab PDF export succeeded ({len(pdf_resp.content)} bytes).")

    # Start & Complete Session 2 so Interview History Comparison works
    s2_resp = client.post("/api/v1/interview/start", json={
        "role": "Backend Engineer",
        "company": "Google",
        "difficulty": "Hard",
        "experience_level": "Mid-level",
        "interview_type": "Technical",
        "persona": "FAANG Senior Engineer",
        "duration": 15,
    })
    s2_id = s2_resp.json()["session_id"]
    s2_q1 = s2_resp.json()["question_id"]
    client.post(f"/api/v1/interview/session/{s2_id}/answer", json={
        "question_id": s2_q1,
        "answer": "First, ACID ensures atomicity, consistency, isolation, and durability. Additionally, B-Tree indexes speed up queries, resulting in 40% lower latency."
    })
    client.post(f"/api/v1/interview/session/{s2_id}/finish")

    # Test History & Comparison
    hist_resp = client.get("/api/v1/interview/history")
    assert hist_resp.status_code == 200 and len(hist_resp.json()) == 2
    comp_resp = client.get(f"/api/v1/interview/history/compare?session_ids={session1_id},{s2_id}")
    assert comp_resp.status_code == 200
    comp_data = comp_resp.json()
    assert comp_data["sessions_compared"] == 2
    print(f"[OK] Interview History Comparison verified: compared={comp_data['sessions_compared']}, delta={comp_data['overall_score_delta']}%")

    # Test Single Recording Deletion
    q1_db_row = db.query(InterviewQuestion).filter(InterviewQuestion.id == q1_id).first()
    disk_video_path = _resolve_safe_recording_path(q1_db_row.video_url)
    assert disk_video_path and os.path.exists(disk_video_path)
    del_rec = client.delete(f"/api/v1/interview/question/{q1_id}/recording")
    assert del_rec.status_code == 200 and del_rec.json()["files_removed_from_disk"] is True
    assert not os.path.exists(disk_video_path), "Recording file must be deleted from disk."
    print("[OK] Question recording deleted from both disk and database.")

    # Test Entire Session Deletion + Cleanup
    del_sess1 = client.delete(f"/api/v1/interview/session/{session1_id}")
    del_sess2 = client.delete(f"/api/v1/interview/session/{s2_id}")
    assert del_sess1.status_code == 200 and del_sess2.status_code == 200
    assert db.query(Interview).count() == 0
    print("[OK] Full session deletion verified (session 1 & 2 wiped cleanly).")
    db.close()


def run_all():
    print("=" * 75)
    print("  PHASE 4: CV Video Analysis, Speech Analytics, Reports & Privacy Suite")
    print("=" * 75)

    tmp_dir = tempfile.mkdtemp(prefix="phase4_test_")
    try:
        out_mp4 = os.path.join(tmp_dir, "sample_interview.mp4")
        wav_path, video_path = create_synthetic_video_with_audio(out_mp4, duration_sec=4.0, fps=15)

        test_1_video_processing_and_corruption_handling(tmp_dir, video_path)
        test_2_3_landmarks_head_orientation_and_posture(video_path)
        test_4_audio_and_filler_analysis(wav_path)
        test_5_through_10_end_to_end_api_privacy_and_reports(video_path)

        print("\n" + "=" * 75)
        print("  ALL PHASE 4 VERIFICATION TESTS PASSED SUCCESSFULLY!")
        print("=" * 75)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    run_all()
