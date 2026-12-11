import os
import math
from typing import Dict, Any, List, Optional, Tuple
import cv2
import numpy as np
from pydantic import BaseModel, Field

try:
    import mediapipe as mp
    from mediapipe.tasks.python import vision
    from mediapipe.tasks.python.core import base_options
    MEDIAPIPE_AVAILABLE = True
except Exception as e:
    print(f"[VideoService] MediaPipe import warning: {e}")
    MEDIAPIPE_AVAILABLE = False

SERVICES_DIR = os.path.dirname(os.path.abspath(__file__))
CV_MODELS_DIR = os.path.join(SERVICES_DIR, "cv_models")
FACE_MODEL_PATH = os.path.join(CV_MODELS_DIR, "face_landmarker.task")
POSE_MODEL_PATH = os.path.join(CV_MODELS_DIR, "pose_landmarker_lite.task")

OBSERVABLE_ETHICAL_DISCLAIMER = (
    "Visual indicators measure observable camera framing, head orientation, approximate gaze direction, "
    "and upper-body posture stability only. They do not measure or infer psychological confidence, "
    "personality traits, honesty, or emotional state."
)


class HeadOrientationMetrics(BaseModel):
    mean_yaw_deg: float = 0.0
    mean_pitch_deg: float = 0.0
    mean_roll_deg: float = 0.0
    orientation_label: str = "Not Detected"
    camera_aligned_pct: float = 0.0


class PostureMetrics(BaseModel):
    head_alignment: str = "Not Assessed"
    shoulder_alignment: str = "Not Visible"
    shoulder_tilt_deg: float = 0.0
    upper_body_positioning: str = "Not Assessed"
    excessive_movement_detected: bool = False
    posture_stability_score: float = 0.0
    suggestions: List[str] = Field(default_factory=list)


class VideoAnalyticsResult(BaseModel):
    status: str = "completed"  # completed, no_video, corrupted, unsupported, error
    error_message: Optional[str] = None
    duration_seconds: float = 0.0
    total_frames: int = 0
    sampled_frames: int = 0
    frame_resolution: Optional[str] = None

    # Facial Landmark Indicators
    face_detected_frames: int = 0
    face_visibility_pct: float = 0.0
    head_orientation: HeadOrientationMetrics = Field(default_factory=HeadOrientationMetrics)
    approximate_gaze_direction: str = "Not Detected"
    camera_gaze_pct: float = 0.0
    head_movement_level: str = "Not Assessed"
    head_movement_score: float = 0.0
    face_positioning: str = "Not Detected"
    face_center_offset: Tuple[float, float] = (0.0, 0.0)

    # Posture Indicators
    posture: PostureMetrics = Field(default_factory=PostureMetrics)

    # Overall observable communication delivery score (kept strictly separate from technical correctness)
    visual_presence_score: float = 0.0
    observations: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    disclaimer: str = OBSERVABLE_ETHICAL_DISCLAIMER


class VideoService:
    """
    Computer Vision video analytics service built with OpenCV and MediaPipe.
    Samples uploaded interview recordings at controlled intervals, extracts
    observable facial landmarks (visibility, head orientation, gaze approximation,
    framing, movement) and upper-body posture indicators without inspecting every frame.
    """

    ALLOWED_VIDEO_EXTENSIONS = {".webm", ".mp4", ".mkv", ".mov", ".avi"}
    DEFAULT_SAMPLE_INTERVAL_SEC = 0.75
    MAX_SAMPLED_FRAMES = 60
    MAX_FRAME_WIDTH = 640

    @classmethod
    def _create_face_landmarker(cls):
        if not MEDIAPIPE_AVAILABLE or not os.path.exists(FACE_MODEL_PATH):
            return None
        options = vision.FaceLandmarkerOptions(
            base_options=base_options.BaseOptions(model_asset_path=FACE_MODEL_PATH),
            running_mode=vision.RunningMode.IMAGE,
            output_facial_transformation_matrixes=True,
            num_faces=1,
            min_face_detection_confidence=0.45,
            min_face_presence_confidence=0.45,
        )
        return vision.FaceLandmarker.create_from_options(options)

    @classmethod
    def _create_pose_landmarker(cls):
        if not MEDIAPIPE_AVAILABLE or not os.path.exists(POSE_MODEL_PATH):
            return None
        options = vision.PoseLandmarkerOptions(
            base_options=base_options.BaseOptions(model_asset_path=POSE_MODEL_PATH),
            running_mode=vision.RunningMode.IMAGE,
            num_poses=1,
            min_pose_detection_confidence=0.45,
            min_pose_presence_confidence=0.45,
        )
        return vision.PoseLandmarker.create_from_options(options)

    @staticmethod
    def _resize_frame(frame: np.ndarray, max_width: int = 640) -> np.ndarray:
        """Downscales wide frames cleanly while maintaining aspect ratio."""
        h, w = frame.shape[:2]
        if w <= max_width or w == 0:
            return frame
        scale = max_width / float(w)
        new_h = max(1, int(round(h * scale)))
        return cv2.resize(frame, (max_width, new_h), interpolation=cv2.INTER_AREA)

    @staticmethod
    def _rotation_matrix_to_euler_deg(mat: np.ndarray) -> Tuple[float, float, float]:
        """Extracts approximate (pitch, yaw, roll) in degrees from a 4x4 transform matrix."""
        r = mat[:3, :3]
        sy = math.sqrt(float(r[0, 0]) ** 2 + float(r[1, 0]) ** 2)
        singular = sy < 1e-6
        if not singular:
            pitch = math.atan2(float(r[2, 1]), float(r[2, 2]))
            yaw = math.atan2(-float(r[2, 0]), sy)
            roll = math.atan2(float(r[1, 0]), float(r[0, 0]))
        else:
            pitch = math.atan2(-float(r[1, 2]), float(r[1, 1]))
            yaw = math.atan2(-float(r[2, 0]), sy)
            roll = 0.0
        return (
            round(math.degrees(pitch), 2),
            round(math.degrees(yaw), 2),
            round(math.degrees(roll), 2),
        )

    @staticmethod
    def _estimate_euler_from_landmarks(landmarks) -> Tuple[float, float, float]:
        """Fallback geometric head orientation estimate from nose and eyes."""
        nose = landmarks[1]
        left_eye = landmarks[33]
        right_eye = landmarks[263]
        chin = landmarks[152]
        forehead = landmarks[10]

        eye_mid_x = (left_eye.x + right_eye.x) / 2.0
        eye_dist = max(1e-4, abs(right_eye.x - left_eye.x))
        yaw_deg = ((nose.x - eye_mid_x) / eye_dist) * 65.0

        face_h = max(1e-4, abs(chin.y - forehead.y))
        face_mid_y = (forehead.y + chin.y) / 2.0
        pitch_deg = ((nose.y - face_mid_y) / face_h) * 55.0

        dy = right_eye.y - left_eye.y
        dx = right_eye.x - left_eye.x
        roll_deg = math.degrees(math.atan2(dy, max(1e-4, abs(dx))))
        return round(pitch_deg, 2), round(yaw_deg, 2), round(roll_deg, 2)

    @staticmethod
    def _estimate_iris_gaze(landmarks, yaw_deg: float, pitch_deg: float) -> str:
        """
        Approximates gaze direction relative to camera using iris centers (when present)
        combined with head yaw/pitch alignment.
        """
        if abs(yaw_deg) > 18.0:
            return "Looking Away (Side)"
        if pitch_deg > 18.0:
            return "Looking Downward"
        if pitch_deg < -18.0:
            return "Looking Upward"

        # FaceLandmarker outputs 478 landmarks including iris centers (468 left, 473 right)
        if len(landmarks) >= 474:
            left_outer = landmarks[33].x
            left_inner = landmarks[133].x
            left_iris = landmarks[468].x
            span = max(1e-4, abs(left_inner - left_outer))
            ratio = (left_iris - min(left_outer, left_inner)) / span
            if ratio < 0.32:
                return "Glancing Right"
            if ratio > 0.68:
                return "Glancing Left"
        return "Camera-Facing"

    @classmethod
    def extract_sampled_frames(
        cls,
        video_path: str,
        sample_interval_sec: float = DEFAULT_SAMPLE_INTERVAL_SEC,
        max_frames: int = MAX_SAMPLED_FRAMES,
    ) -> Tuple[List[np.ndarray], Dict[str, Any]]:
        """
        Opens a video recording with OpenCV, validates stream integrity, and samples resized frames
        at controlled intervals without decoding/processing every frame unnecessarily.
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video file not found: {video_path}")

        ext = os.path.splitext(video_path)[1].lower()
        if ext and ext not in cls.ALLOWED_VIDEO_EXTENSIONS:
            raise ValueError(f"Unsupported video container format: '{ext}'")

        if os.path.getsize(video_path) < 256:
            raise ValueError("Video file is empty or corrupted (too small).")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            cap.release()
            raise RuntimeError("Corrupted or unreadable video stream: failed to open capture.")

        try:
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            if not math.isfinite(fps) or fps <= 0.1 or fps > 240.0:
                fps = 24.0

            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)

            step_frames = max(1, int(round(fps * sample_interval_sec)))
            if frame_count > 0:
                est_samples = frame_count // step_frames
                if est_samples > max_frames:
                    step_frames = max(1, frame_count // max_frames)

            sampled: List[np.ndarray] = []
            frame_idx = 0
            decoded_frames = 0

            while len(sampled) < max_frames:
                if frame_idx % step_frames == 0:
                    ret, frame = cap.read()
                    if not ret or frame is None or frame.size == 0:
                        break
                    decoded_frames += 1
                    sampled.append(cls._resize_frame(frame, cls.MAX_FRAME_WIDTH))
                else:
                    grabbed = cap.grab()
                    if not grabbed:
                        break
                    decoded_frames += 1
                frame_idx += 1

                # Guard against infinite streams with invalid metadata
                if frame_idx > 18000:
                    break

            effective_total = max(frame_count, decoded_frames)
            duration_sec = round(effective_total / fps, 2) if fps > 0 else 0.0
            meta = {
                "fps": round(fps, 2),
                "total_frames": effective_total,
                "duration_seconds": duration_sec,
                "resolution": f"{width}x{height}" if width > 0 and height > 0 else "unknown",
            }
            return sampled, meta
        finally:
            cap.release()

    @classmethod
    def analyze_video(cls, video_path: str) -> VideoAnalyticsResult:
        """
        Runs complete OpenCV frame extraction + MediaPipe face landmark & posture analysis
        on an interview video recording. Handles corrupted or audio-only inputs safely.
        """
        if not video_path or not os.path.exists(video_path):
            return VideoAnalyticsResult(
                status="no_video",
                error_message="No video recording file available for visual analysis."
            )

        ext = os.path.splitext(video_path)[1].lower()
        if ext in {".wav", ".mp3", ".ogg"}:
            return VideoAnalyticsResult(
                status="no_video",
                error_message="Audio-only recording uploaded; visual indicators skipped."
            )

        try:
            frames, meta = cls.extract_sampled_frames(video_path)
        except ValueError as ve:
            return VideoAnalyticsResult(status="unsupported", error_message=str(ve))
        except Exception as e:
            return VideoAnalyticsResult(status="corrupted", error_message=f"Video processing error: {e}")

        if not frames:
            return VideoAnalyticsResult(
                status="corrupted",
                error_message="No decodable video frames found in recording.",
                duration_seconds=meta.get("duration_seconds", 0.0),
                total_frames=meta.get("total_frames", 0),
                frame_resolution=meta.get("resolution"),
            )

        face_landmarker = cls._create_face_landmarker()
        pose_landmarker = cls._create_pose_landmarker()

        yaws: List[float] = []
        pitches: List[float] = []
        rolls: List[float] = []
        gaze_labels: List[str] = []
        face_centers: List[Tuple[float, float]] = []
        face_heights: List[float] = []
        nose_points: List[Tuple[float, float]] = []

        shoulder_tilts: List[float] = []
        shoulder_mids: List[Tuple[float, float]] = []
        head_shoulder_offsets: List[float] = []
        upper_body_visible_count = 0

        try:
            for bgr in frames:
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb) if MEDIAPIPE_AVAILABLE else None

                # --- Facial Landmark Processing ---
                if face_landmarker is not None and mp_img is not None:
                    face_res = face_landmarker.detect(mp_img)
                    if face_res.face_landmarks:
                        lm = face_res.face_landmarks[0]

                        if face_res.facial_transformation_matrixes:
                            mat = np.array(face_res.facial_transformation_matrixes[0])
                            pitch, yaw, roll = cls._rotation_matrix_to_euler_deg(mat)
                        else:
                            pitch, yaw, roll = cls._estimate_euler_from_landmarks(lm)

                        pitches.append(pitch)
                        yaws.append(yaw)
                        rolls.append(roll)

                        gaze_labels.append(cls._estimate_iris_gaze(lm, yaw, pitch))

                        xs = [p.x for p in lm]
                        ys = [p.y for p in lm]
                        cx = (min(xs) + max(xs)) / 2.0
                        cy = (min(ys) + max(ys)) / 2.0
                        face_centers.append((cx, cy))
                        face_heights.append(max(ys) - min(ys))
                        nose_points.append((lm[1].x, lm[1].y))

                # --- Upper-Body Posture Processing ---
                if pose_landmarker is not None and mp_img is not None:
                    pose_res = pose_landmarker.detect(mp_img)
                    if pose_res.pose_landmarks:
                        plm = pose_res.pose_landmarks[0]
                        # 0: nose, 11: left shoulder, 12: right shoulder
                        l_sh = plm[11]
                        r_sh = plm[12]
                        nose = plm[0]

                        # Check shoulders are reasonably within or near frame bounds
                        if (0.0 <= l_sh.x <= 1.0 and 0.0 <= r_sh.x <= 1.0 and l_sh.y <= 1.15 and r_sh.y <= 1.15):
                            upper_body_visible_count += 1
                            dx = abs(r_sh.x - l_sh.x)
                            dy = l_sh.y - r_sh.y
                            tilt_deg = math.degrees(math.atan2(dy, max(1e-4, dx)))
                            shoulder_tilts.append(abs(tilt_deg))

                            mid_x = (l_sh.x + r_sh.x) / 2.0
                            mid_y = (l_sh.y + r_sh.y) / 2.0
                            shoulder_mids.append((mid_x, mid_y))
                            head_shoulder_offsets.append(abs(nose.x - mid_x))
        finally:
            if face_landmarker is not None:
                face_landmarker.close()
            if pose_landmarker is not None:
                pose_landmarker.close()

        num_sampled = len(frames)
        face_count = len(face_centers)
        face_vis_pct = round((face_count / num_sampled) * 100.0, 1)

        observations: List[str] = []
        suggestions: List[str] = []

        # Aggregate Facial Metrics
        if face_count > 0:
            mean_yaw = round(float(np.mean(yaws)), 1)
            mean_pitch = round(float(np.mean(pitches)), 1)
            mean_roll = round(float(np.mean(rolls)), 1)

            aligned_frames = sum(1 for y, p in zip(yaws, pitches) if abs(y) <= 15.0 and abs(p) <= 15.0)
            camera_aligned_pct = round((aligned_frames / face_count) * 100.0, 1)

            if camera_aligned_pct >= 80:
                orient_label = "Centered & Facing Camera"
            elif abs(mean_yaw) > 15:
                orient_label = "Turned Slightly Off-Axis"
                suggestions.append("Position your primary interview window near your webcam lens to minimize side head turns.")
            elif mean_pitch > 12:
                orient_label = "Tilted Downward"
                suggestions.append("Elevate your laptop or monitor closer to eye level to reduce downward head angle.")
            else:
                orient_label = "Moderately Aligned"

            head_orient = HeadOrientationMetrics(
                mean_yaw_deg=mean_yaw,
                mean_pitch_deg=mean_pitch,
                mean_roll_deg=mean_roll,
                orientation_label=orient_label,
                camera_aligned_pct=camera_aligned_pct,
            )

            cam_gaze_count = sum(1 for g in gaze_labels if g == "Camera-Facing")
            camera_gaze_pct = round((cam_gaze_count / face_count) * 100.0, 1)
            dominant_gaze = max(set(gaze_labels), key=gaze_labels.count)

            # Frame-to-frame nose movement
            if len(nose_points) >= 2:
                diffs = [
                    math.hypot(nose_points[i][0] - nose_points[i - 1][0], nose_points[i][1] - nose_points[i - 1][1])
                    for i in range(1, len(nose_points))
                ]
                avg_step = float(np.mean(diffs))
                head_movement_score = round(max(0.0, min(100.0, 100.0 - (avg_step * 900.0))), 1)
                if avg_step < 0.025:
                    head_movement_level = "Steady"
                elif avg_step < 0.06:
                    head_movement_level = "Natural Movement"
                else:
                    head_movement_level = "Frequent Movement"
                    suggestions.append("Reduce rapid head shifts while speaking to maintain steady camera framing.")
            else:
                avg_step = 0.0
                head_movement_score = 80.0
                head_movement_level = "Steady"

            # Face positioning within frame
            avg_cx = float(np.mean([c[0] for c in face_centers]))
            avg_cy = float(np.mean([c[1] for c in face_centers]))
            avg_fh = float(np.mean(face_heights))

            dx_center = round(avg_cx - 0.5, 3)
            dy_center = round(avg_cy - 0.42, 3)

            if avg_fh < 0.14:
                framing = "Too Far From Camera"
                suggestions.append("Move slightly closer so your head and shoulders fill a clear portion of the frame.")
            elif avg_fh > 0.65:
                framing = "Too Close to Camera"
                suggestions.append("Step back slightly so your head and upper shoulders fit comfortably within the frame.")
            elif abs(dx_center) > 0.18:
                framing = "Off-Center Horizontally"
                suggestions.append("Center yourself horizontally within the webcam viewport before starting.")
            elif avg_cy > 0.62:
                framing = "Positioned Too Low in Frame"
                suggestions.append("Tilt the camera slightly down or raise your seat so your eyes align near the upper third.")
            else:
                framing = "Well-Centered"

            observations.append(f"Face remained visible in {face_vis_pct}% of sampled frames ({framing}).")
            observations.append(f"Camera-facing orientation recorded in {camera_aligned_pct}% of visible frames.")
        else:
            head_orient = HeadOrientationMetrics()
            camera_gaze_pct = 0.0
            dominant_gaze = "Not Detected"
            head_movement_score = 0.0
            head_movement_level = "Not Assessed"
            framing = "Face Not Detected"
            dx_center, dy_center = 0.0, 0.0
            observations.append("No human face landmarks were clearly detected in the sampled frames.")
            suggestions.append("Ensure adequate front lighting and keep your face centered inside the webcam frame.")

        # Aggregate Posture Metrics
        posture_suggestions: List[str] = []
        if upper_body_visible_count > 0:
            mean_sh_tilt = round(float(np.mean(shoulder_tilts)), 1)
            mean_hs_offset = float(np.mean(head_shoulder_offsets))

            head_align_label = "Aligned Over Shoulders" if mean_hs_offset < 0.07 else "Leaning Sideways"
            if head_align_label != "Aligned Over Shoulders":
                posture_suggestions.append("Keep your head centered vertically above your shoulders rather than leaning to one side.")

            sh_align_label = "Level Shoulders" if mean_sh_tilt < 6.0 else f"Tilted ({mean_sh_tilt}° avg)"
            if mean_sh_tilt >= 6.0:
                posture_suggestions.append("Square your chair directly toward the camera to keep shoulders level.")

            if len(shoulder_mids) >= 2:
                sways = [
                    math.hypot(shoulder_mids[i][0] - shoulder_mids[i - 1][0], shoulder_mids[i][1] - shoulder_mids[i - 1][1])
                    for i in range(1, len(shoulder_mids))
                ]
                avg_sway = float(np.mean(sways))
                excessive_sway = avg_sway > 0.055
                stability = round(max(0.0, min(100.0, 100.0 - (avg_sway * 850.0))), 1)
                if excessive_sway:
                    posture_suggestions.append("Anchor your posture in a stationary chair to minimize noticeable side-to-side sway.")
            else:
                excessive_sway = False
                stability = 85.0

            avg_sh_y = float(np.mean([m[1] for m in shoulder_mids]))
            if avg_sh_y > 0.88:
                upper_pos = "Low in Frame (Shoulders Near Bottom Edge)"
                posture_suggestions.append("Adjust camera framing slightly wider so your upper torso is comfortably visible.")
            else:
                upper_pos = "Balanced Upper-Body Framing"

            posture = PostureMetrics(
                head_alignment=head_align_label,
                shoulder_alignment=sh_align_label,
                shoulder_tilt_deg=mean_sh_tilt,
                upper_body_positioning=upper_pos,
                excessive_movement_detected=excessive_sway,
                posture_stability_score=stability,
                suggestions=posture_suggestions,
            )
            observations.append(f"Upper-body posture: {sh_align_label}, {upper_pos.lower()}.")
        else:
            posture = PostureMetrics(
                head_alignment="Centered" if face_count > 0 else "Not Assessed",
                shoulder_alignment="Not Visible in Frame",
                upper_body_positioning="Close Headshot Framing",
                excessive_movement_detected=False,
                posture_stability_score=round(head_movement_score * 0.9, 1) if face_count > 0 else 0.0,
                suggestions=["Step back slightly so your shoulders are visible for fuller posture framing."] if face_count > 0 else [],
            )

        # Combine observable suggestions cleanly
        for s in posture.suggestions:
            if s not in suggestions:
                suggestions.append(s)

        if not suggestions and face_count > 0:
            suggestions.append("Maintain your current lighting, camera angle, and steady centered framing.")

        # Observable Visual Presence Score (0-100): purely framing, visibility, orientation, stability
        if face_count > 0:
            center_bonus = max(0.0, 100.0 - (abs(dx_center) + abs(dy_center)) * 180.0)
            visual_score = round(
                (face_vis_pct * 0.30)
                + (head_orient.camera_aligned_pct * 0.25)
                + (camera_gaze_pct * 0.15)
                + (center_bonus * 0.15)
                + (posture.posture_stability_score * 0.15),
                1,
            )
            visual_score = max(0.0, min(100.0, visual_score))
        else:
            visual_score = 0.0

        return VideoAnalyticsResult(
            status="completed",
            duration_seconds=meta.get("duration_seconds", 0.0),
            total_frames=meta.get("total_frames", 0),
            sampled_frames=num_sampled,
            frame_resolution=meta.get("resolution"),
            face_detected_frames=face_count,
            face_visibility_pct=face_vis_pct,
            head_orientation=head_orient,
            approximate_gaze_direction=dominant_gaze,
            camera_gaze_pct=camera_gaze_pct,
            head_movement_level=head_movement_level,
            head_movement_score=head_movement_score,
            face_positioning=framing,
            face_center_offset=(dx_center, dy_center),
            posture=posture,
            visual_presence_score=visual_score,
            observations=observations,
            suggestions=suggestions,
            disclaimer=OBSERVABLE_ETHICAL_DISCLAIMER,
        )
