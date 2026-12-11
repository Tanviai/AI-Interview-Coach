import os
import time
import asyncio
from typing import Optional
import edge_tts
from gtts import gTTS

from app.core.config import settings
from app.services.ai_provider import AIProviderService

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPLOAD_DIR = os.path.join(BACKEND_DIR, "uploads")
QUESTIONS_DIR = os.path.join(UPLOAD_DIR, "questions")
os.makedirs(QUESTIONS_DIR, exist_ok=True)

class TTSService:
    """
    Modular Text-to-Speech (TTS) service for AI voice interviewer.
    Supports Microsoft Edge Neural TTS, OpenAI TTS, and Google TTS fallback.
    """

    # Persona-specific voice map for realistic interviewer voice personas
    PERSONA_VOICES = {
        "Friendly": "en-US-JennyNeural",
        "Friendly Mentor": "en-US-JennyNeural",
        "Strict HR": "en-US-GuyNeural",
        "Strict": "en-US-GuyNeural",
        "FAANG": "en-US-ChristopherNeural",
        "FAANG Tech Lead": "en-US-ChristopherNeural",
        "Startup": "en-US-SteffanNeural",
        "Startup Founder": "en-US-SteffanNeural"
    }

    @classmethod
    def get_voice_for_persona(cls, persona: Optional[str]) -> str:
        """Returns the appropriate neural voice for the interviewer persona."""
        if not persona:
            return "en-US-AriaNeural"
        return cls.PERSONA_VOICES.get(persona, "en-US-AriaNeural")

    @classmethod
    async def generate_speech_async(
        cls,
        text: str,
        session_id: int,
        question_number: int,
        persona: str = "Friendly"
    ) -> Optional[str]:
        """
        Asynchronously converts the interview question text into a natural MP3 audio file.
        Returns the web-accessible URL path or None if TTS fails.
        """
        clean_text = (text or "").strip()
        if not clean_text:
            return None

        timestamp = int(time.time() * 1000)
        filename = f"q_{session_id}_num{question_number}_{timestamp}.mp3"
        filepath = os.path.join(QUESTIONS_DIR, filename)
        voice = cls.get_voice_for_persona(persona)

        # 1. Primary: Edge Neural TTS (Studio-grade realistic voices, zero cost)
        try:
            communicate = edge_tts.Communicate(clean_text, voice)
            await asyncio.wait_for(communicate.save(filepath), timeout=3.0)
            if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                return f"/uploads/questions/{filename}"
        except Exception as e:
            print(f"[TTSService] Edge TTS generation failed, falling back: {e}")

        # 2. Secondary: OpenAI TTS if active
        if AIProviderService.is_ai_active():
            try:
                client = AIProviderService.get_client()
                response = client.audio.speech.create(
                    model="tts-1",
                    voice="alloy",
                    input=clean_text
                )
                response.stream_to_file(filepath)
                if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                    return f"/uploads/questions/{filename}"
            except Exception as e:
                print(f"[TTSService] OpenAI TTS failed: {e}")

        # 3. Tertiary: gTTS Fallback
        try:
            loop = asyncio.get_event_loop()
            def _run_gtts():
                import socket
                old_timeout = socket.getdefaulttimeout()
                try:
                    socket.setdefaulttimeout(2.0)
                    tts = gTTS(text=clean_text, lang="en", tld="com")
                    tts.save(filepath)
                finally:
                    socket.setdefaulttimeout(old_timeout)
            await asyncio.wait_for(loop.run_in_executor(None, _run_gtts), timeout=2.5)
            if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                return f"/uploads/questions/{filename}"
        except Exception as e:
            print(f"[TTSService] gTTS fallback failed or timed out: {e}")

        return None

    @classmethod
    def generate_speech(
        cls,
        text: str,
        session_id: int,
        question_number: int,
        persona: str = "Friendly"
    ) -> Optional[str]:
        """Synchronous wrapper for generate_speech_async."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Running inside existing event loop (e.g. FastAPI / Uvicorn)
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    return pool.submit(
                        asyncio.run,
                        cls.generate_speech_async(text, session_id, question_number, persona)
                    ).result()
            else:
                return loop.run_until_complete(
                    cls.generate_speech_async(text, session_id, question_number, persona)
                )
        except Exception:
            return asyncio.run(
                cls.generate_speech_async(text, session_id, question_number, persona)
            )
