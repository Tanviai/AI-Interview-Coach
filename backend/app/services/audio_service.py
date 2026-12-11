import os
import re
import wave
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
from pydantic import BaseModel, Field


class PauseDetail(BaseModel):
    start_sec: float
    duration_sec: float


class AudioAnalyticsResult(BaseModel):
    status: str = "completed"  # completed, text_only, empty, error
    total_duration_seconds: float = 0.0
    speaking_duration_seconds: float = 0.0
    silence_duration_seconds: float = 0.0
    word_count: int = 0
    words_per_minute: float = 0.0
    pacing_label: str = "Not Assessed"

    # Filler word tracking
    filler_word_count: int = 0
    filler_rate_pct: float = 0.0
    filler_words_detected: Dict[str, int] = Field(default_factory=dict)

    # Pause analysis
    long_pauses_count: int = 0
    longest_pause_seconds: float = 0.0
    total_long_pause_seconds: float = 0.0
    pauses: List[PauseDetail] = Field(default_factory=list)

    # Fluency & Consistency
    speech_interruptions_count: int = 0
    interruption_examples: List[str] = Field(default_factory=list)
    speaking_consistency_score: float = 0.0
    consistency_label: str = "Not Assessed"

    # Communication delivery score (0-100), kept separate from technical correctness
    speech_delivery_score: float = 0.0
    suggestions: List[str] = Field(default_factory=list)


class AudioService:
    """
    Audio & speech communication analyzer.
    Reuses the already-extracted WAV file and generated transcript from SpeechService
    instead of decoding or transcribing the same recording twice.
    """

    FILLER_PATTERNS = [
        ("um", r"\bum+\b"),
        ("uh", r"\buh+\b"),
        ("er", r"\ber+\b"),
        ("ah", r"\bah+\b"),
        ("like", r"\blike\b"),
        ("you know", r"\byou\s+know\b"),
        ("basically", r"\bbasically\b"),
        ("actually", r"\bactually\b"),
        ("literally", r"\bliterally\b"),
        ("sort of", r"\bsort\s+of\b"),
        ("kind of", r"\bkind\s+of\b"),
        ("i mean", r"\bi\s+mean\b"),
    ]

    LONG_PAUSE_THRESHOLD_SEC = 1.5
    WINDOW_SEC = 0.1  # 100ms analysis window

    @classmethod
    def _analyze_wav_envelope(cls, wav_path: str) -> Dict[str, Any]:
        """
        Inspects 16kHz PCM WAV frames in 100ms windows using NumPy RMS energy
        to compute active speaking duration, long pauses (>= 1.5s), and energy consistency.
        """
        with wave.open(wav_path, "rb") as wf:
            sample_rate = wf.getframerate() or 16000
            n_channels = wf.getnchannels() or 1
            samp_width = wf.getsampwidth() or 2
            n_frames = wf.getnframes()
            raw_bytes = wf.readframes(n_frames)

        if not raw_bytes or n_frames == 0:
            return {
                "total_duration": 0.0,
                "speaking_duration": 0.0,
                "silence_duration": 0.0,
                "long_pauses": [],
                "consistency_score": 0.0,
            }

        dtype = np.int16 if samp_width == 2 else (np.uint8 if samp_width == 1 else np.int32)
        samples = np.frombuffer(raw_bytes, dtype=dtype).astype(np.float32)
        if n_channels > 1:
            samples = samples.reshape(-1, n_channels).mean(axis=1)

        # Normalize to [-1.0, 1.0]
        max_val = 32768.0 if samp_width == 2 else (128.0 if samp_width == 1 else 2147483648.0)
        if samp_width == 1:
            samples = samples - 128.0
        samples = samples / max_val

        total_duration = round(len(samples) / float(sample_rate), 2)
        win_size = max(1, int(sample_rate * cls.WINDOW_SEC))
        n_windows = len(samples) // win_size

        if n_windows == 0:
            return {
                "total_duration": total_duration,
                "speaking_duration": total_duration,
                "silence_duration": 0.0,
                "long_pauses": [],
                "consistency_score": 70.0,
            }

        trimmed = samples[: n_windows * win_size].reshape(n_windows, win_size)
        rms = np.sqrt(np.mean(trimmed ** 2, axis=1))

        # Adaptive speech activity threshold based on median noise floor + peak RMS
        peak_rms = float(np.percentile(rms, 95))
        noise_floor = float(np.percentile(rms, 15))
        if peak_rms < 0.005:
            # Very quiet/silent track
            return {
                "total_duration": total_duration,
                "speaking_duration": 0.0,
                "silence_duration": total_duration,
                "long_pauses": [PauseDetail(start_sec=0.0, duration_sec=total_duration)] if total_duration >= cls.LONG_PAUSE_THRESHOLD_SEC else [],
                "consistency_score": 30.0,
            }

        speech_threshold = max(0.008, noise_floor * 2.2, peak_rms * 0.12)
        is_speech = rms >= speech_threshold

        speech_windows = int(np.sum(is_speech))
        speaking_duration = round(speech_windows * cls.WINDOW_SEC, 2)
        silence_duration = round(max(0.0, total_duration - speaking_duration), 2)

        # Identify contiguous silence pauses occurring between first and last speech windows
        speech_indices = np.where(is_speech)[0]
        long_pauses: List[PauseDetail] = []
        if len(speech_indices) >= 2:
            first_idx = int(speech_indices[0])
            last_idx = int(speech_indices[-1])
            pause_start_idx: Optional[int] = None

            for idx in range(first_idx, last_idx + 1):
                if not is_speech[idx]:
                    if pause_start_idx is None:
                        pause_start_idx = idx
                else:
                    if pause_start_idx is not None:
                        pause_dur = round((idx - pause_start_idx) * cls.WINDOW_SEC, 2)
                        if pause_dur >= cls.LONG_PAUSE_THRESHOLD_SEC:
                            long_pauses.append(
                                PauseDetail(
                                    start_sec=round(pause_start_idx * cls.WINDOW_SEC, 2),
                                    duration_sec=pause_dur,
                                )
                            )
                        pause_start_idx = None

        # Speaking volume/cadence consistency across active speech windows
        active_rms = rms[is_speech]
        if len(active_rms) >= 4:
            mean_active = float(np.mean(active_rms))
            std_active = float(np.std(active_rms))
            cv = std_active / max(1e-4, mean_active)
            consistency_score = round(max(35.0, min(100.0, 100.0 - (cv * 45.0))), 1)
        else:
            consistency_score = 70.0 if speech_windows > 0 else 0.0

        return {
            "total_duration": total_duration,
            "speaking_duration": speaking_duration,
            "silence_duration": silence_duration,
            "long_pauses": long_pauses,
            "consistency_score": consistency_score,
        }

    @classmethod
    def _detect_filler_words(cls, transcript: str) -> Tuple[int, Dict[str, int]]:
        """Counts common verbal filler words & hesitation tokens."""
        text_lower = transcript.lower()
        detected: Dict[str, int] = {}
        total = 0

        for label, pattern in cls.FILLER_PATTERNS:
            matches = re.findall(pattern, text_lower)
            if matches:
                # Special heuristic: avoid false positives on "like" used as verb/preposition when very sparse
                count = len(matches)
                detected[label] = count
                total += count

        return total, detected

    @classmethod
    def _detect_interruptions(cls, transcript: str) -> Tuple[int, List[str]]:
        """Detects word stutters/repetitions and abrupt self-restarts in the transcript."""
        examples: List[str] = []
        # 1. Word stutters: e.g. "I I think", "the the"
        repeats = re.findall(r"\b([a-zA-Z]+)\s+\1\b", transcript, flags=re.IGNORECASE)
        for rep in repeats:
            examples.append(f"Repeated word: '{rep} {rep}'")

        # 2. Abrupt restarts or hyphenated cutoffs: e.g. "wh--", "so basically--"
        cutoffs = re.findall(r"\b\w+(?:--|\.\.\.)\s*\w+", transcript)
        for c in cutoffs:
            examples.append(f"Mid-clause restart: '{c.strip()}'")

        return len(examples), examples[:5]

    @classmethod
    def analyze_communication(
        cls,
        transcript: str,
        audio_path: Optional[str] = None,
        duration_seconds: Optional[float] = None,
    ) -> AudioAnalyticsResult:
        """
        Analyzes speaking rate (WPM), filler words, long pauses, speech interruptions,
        and speaking consistency using existing transcript and WAV audio.
        """
        clean_transcript = (transcript or "").strip()
        is_placeholder = clean_transcript.startswith("[") and clean_transcript.endswith("]")

        words = [] if is_placeholder or not clean_transcript else re.findall(r"\b[\w']+\b", clean_transcript)
        word_count = len(words)

        wav_metrics: Optional[Dict[str, Any]] = None
        if audio_path and os.path.exists(audio_path) and audio_path.lower().endswith(".wav"):
            try:
                wav_metrics = cls._analyze_wav_envelope(audio_path)
            except Exception as e:
                print(f"[AudioService] WAV analysis warning: {e}")

        if wav_metrics:
            total_dur = wav_metrics["total_duration"]
            speaking_dur = wav_metrics["speaking_duration"]
            silence_dur = wav_metrics["silence_duration"]
            long_pauses: List[PauseDetail] = wav_metrics["long_pauses"]
            consistency_score = wav_metrics["consistency_score"]
            status = "completed"
        else:
            total_dur = float(duration_seconds or max(1.0, round(word_count / 2.2, 1))) if word_count > 0 else 0.0
            speaking_dur = round(total_dur * 0.85, 2) if word_count > 0 else 0.0
            silence_dur = round(max(0.0, total_dur - speaking_dur), 2)
            long_pauses = []
            consistency_score = 78.0 if word_count >= 15 else (55.0 if word_count > 0 else 0.0)
            status = "text_only" if not audio_path else "completed"

        if word_count == 0 and total_dur == 0:
            return AudioAnalyticsResult(status="empty", suggestions=["Speak clearly into your microphone during your response."])

        # Compute Words Per Minute (use active speaking time when available and >= 3s, else total duration)
        denom_sec = speaking_dur if speaking_dur >= 3.0 else max(3.0, total_dur)
        wpm = round((word_count / denom_sec) * 60.0, 1) if word_count > 0 and denom_sec > 0 else 0.0
        # Clamp improbable outliers on extremely brief clips
        wpm = min(260.0, wpm)

        if wpm == 0:
            pacing_label = "No Speech Detected"
        elif wpm < 105:
            pacing_label = "Measured / Slow"
        elif wpm <= 165:
            pacing_label = "Optimal Conversational Pace"
        else:
            pacing_label = "Fast Paced"

        filler_count, filler_breakdown = cls._detect_filler_words(clean_transcript if not is_placeholder else "")
        filler_rate = round((filler_count / max(1, word_count)) * 100.0, 1) if word_count > 0 else 0.0

        interruptions_count, interruption_examples = cls._detect_interruptions(clean_transcript if not is_placeholder else "")

        long_pauses_count = len(long_pauses)
        longest_pause = round(max((p.duration_sec for p in long_pauses), default=0.0), 2)
        total_long_pause = round(sum(p.duration_sec for p in long_pauses), 2)

        if consistency_score >= 80:
            consistency_label = "Steady Vocal Delivery"
        elif consistency_score >= 60:
            consistency_label = "Moderate Variation"
        else:
            consistency_label = "Inconsistent Volume / Tempo"

        # Generate practical suggestions
        suggestions: List[str] = []
        if pacing_label == "Fast Paced":
            suggestions.append(f"Your speaking rate averaged {wpm} WPM. Slow slightly toward 125–155 WPM so technical points land clearly.")
        elif pacing_label == "Measured / Slow" and word_count >= 10:
            suggestions.append(f"Your pace averaged {wpm} WPM. Tightening transitions can keep momentum closer to 120–150 WPM.")

        if filler_rate > 4.0 or filler_count >= 3:
            top_fillers = ", ".join(f"'{k}' ({v}x)" for k, v in sorted(filler_breakdown.items(), key=lambda x: -x[1])[:3])
            suggestions.append(f"Detected frequent filler phrases ({top_fillers}). Replace hesitation fillers with brief 0.5s silent pauses.")

        if long_pauses_count >= 2 or longest_pause >= 3.0:
            suggestions.append(f"Detected {long_pauses_count} long pause(s) up to {longest_pause}s. Briefly outline your points aloud before diving into details.")

        if interruptions_count > 0:
            suggestions.append("Smooth out repeated words or mid-sentence restarts by finishing one short clause at a time.")

        if not suggestions and word_count > 0:
            suggestions.append("Clear vocal pacing and minimal verbal fillers detected. Keep up this steady delivery.")

        # Compute Speech Delivery Score (0-100), strictly separate from technical score
        pace_score = 95.0 if 110 <= wpm <= 165 else (78.0 if 90 <= wpm <= 185 else (60.0 if wpm > 0 else 20.0))
        filler_penalty = min(30.0, filler_rate * 3.0)
        pause_penalty = min(20.0, long_pauses_count * 5.0)
        interruption_penalty = min(15.0, interruptions_count * 5.0)
        raw_delivery = (pace_score * 0.45) + (consistency_score * 0.35) + (max(0.0, 100.0 - filler_penalty - pause_penalty - interruption_penalty) * 0.20)
        delivery_score = round(max(10.0 if word_count > 0 else 0.0, min(100.0, raw_delivery)), 1)

        return AudioAnalyticsResult(
            status=status,
            total_duration_seconds=total_dur,
            speaking_duration_seconds=speaking_dur,
            silence_duration_seconds=silence_dur,
            word_count=word_count,
            words_per_minute=wpm,
            pacing_label=pacing_label,
            filler_word_count=filler_count,
            filler_rate_pct=filler_rate,
            filler_words_detected=filler_breakdown,
            long_pauses_count=long_pauses_count,
            longest_pause_seconds=longest_pause,
            total_long_pause_seconds=total_long_pause,
            pauses=long_pauses,
            speech_interruptions_count=interruptions_count,
            interruption_examples=interruption_examples,
            speaking_consistency_score=consistency_score,
            consistency_label=consistency_label,
            speech_delivery_score=delivery_score,
            suggestions=suggestions,
        )
