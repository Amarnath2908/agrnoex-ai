"""
AgriGuard AI — Voice Service
Sarvam Saaras v3 (STT) + Bulbul V3 (TTS) for regional language I/O.
Falls back to noting audio unavailable if API fails.
"""
import httpx
import base64
import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

# Sarvam language codes
SARVAM_LANGUAGE_CODES = {
    "hi": "hi-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "kn": "kn-IN",
    "mr": "mr-IN",
    "bn": "bn-IN",
    "gu": "gu-IN",
    "ml": "ml-IN",
    "pa": "pa-IN",
    "or": "od-IN",
    "as": "as-IN",
    "en": "en-IN",
}

SARVAM_HEADERS = {
    "api-subscription-key": settings.SARVAM_API_KEY,
    "Content-Type": "application/json",
}


async def text_to_speech(text: str, language: str = "en") -> Optional[str]:
    """
    Convert advisory text to speech using Sarvam Bulbul V3.
    Returns base64-encoded WAV audio string, or None on failure.
    """
    lang_code = SARVAM_LANGUAGE_CODES.get(language, "en-IN")

    # Truncate text to avoid API limits (Sarvam has per-request char limit)
    text_truncated = text[:500] if len(text) > 500 else text

    payload = {
        "inputs": [text_truncated],
        "target_language_code": lang_code,
        "speaker": "kavya",
        "pace": 1.0,
        "speech_sample_rate": 8000,
        "enable_preprocessing": True,
        "model": "bulbul:v3",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                settings.SARVAM_TTS_URL,
                headers=SARVAM_HEADERS,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            audios = data.get("audios", [])
            if audios:
                return audios[0]  # Already base64 from Sarvam
            return None
    except httpx.TimeoutException:
        logger.warning("Sarvam TTS timeout")
        return None
    except httpx.HTTPStatusError as e:
        logger.error(f"Sarvam TTS HTTP error: {e.response.status_code} — {e.response.text}")
        return None
    except Exception as e:
        logger.error(f"Sarvam TTS error: {e}")
        return None


async def speech_to_text(audio_bytes: bytes, language: str = "en") -> Optional[str]:
    """
    Transcribe voice input using Sarvam Saaras v3.
    Accepts audio bytes (WAV/MP3), returns transcribed text.
    """
    lang_code = SARVAM_LANGUAGE_CODES.get(language, "en-IN")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                settings.SARVAM_STT_URL,
                headers={"api-subscription-key": settings.SARVAM_API_KEY},
                files={"file": ("audio.wav", audio_bytes, "audio/wav")},
                data={
                    "language_code": lang_code,
                    "model": "saaras:v2",
                    "with_timestamps": False,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("transcript", "")
    except httpx.TimeoutException:
        logger.warning("Sarvam STT timeout")
        return None
    except httpx.HTTPStatusError as e:
        logger.error(f"Sarvam STT HTTP error: {e.response.status_code}")
        return None
    except Exception as e:
        logger.error(f"Sarvam STT error: {e}")
        return None


def build_tts_text(
    disease_name: str,
    severity_level: str,
    spread_7d: float,
    yield_loss_pct: float,
    treat_now: bool,
    language: str = "en",
    urgency_label: str = "ACT TODAY",
    urgency_text: str = "Treat within 48 hours"
) -> str:
    """Build a concise spoken summary of the scan result with loss framing and urgency label as first sentence."""
    urgency_prefix = f"{urgency_label}: {urgency_text}." if urgency_label else ""

    if language == "hi":
        return (
            f"{urgency_prefix} आपकी फसल में {disease_name} का संक्रमण है। "
            f"बिना इलाज के {int(spread_7d * 100)} प्रतिशत फसल 10 दिनों में खतरे में पड़ जाएगी। "
            f"इलाज में देरी से {yield_loss_pct:.0f} प्रतिशत की न भरी जाने वाली उपज हानि तय हो जाएगी। "
            f"हर दिन बिना इलाज के आपका नुकसान बढ़ता रहेगा।"
        )

    if language == "te":
        return (
            f"{urgency_prefix} మీ పంటలో {disease_name} సోకింది. "
            f"చర్య తీసుకోకపోతే 10 రోజుల్లో {int(spread_7d * 100)} శాతం పొలం ప్రమాదంలో పడుతుంది. "
            f"ఆలస్యం చేస్తే {yield_loss_pct:.0f} శాతం దిగుబడి నష్టం పూడ్చలేనిది అవుతుంది. "
            f"చికిత్స లేని ప్రతి రోజు మీ నష్టాన్ని పెంచుతుంది."
        )

    return (
        f"{urgency_prefix} Your crop shows {disease_name}. "
        f"Without action, {int(spread_7d * 100)} percent of your field is at risk within 10 days. "
        f"Delaying action past Day 5 locks in a {yield_loss_pct:.0f} percent yield loss. "
        f"Every day without treatment increases your unrecoverable loss. "
        f"Please physically inspect the affected leaves."
    )
