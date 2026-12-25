import asyncio

from src.languages import SUPPORTED_LANGUAGES, validate_language
from src.pipeline import relay_voice_note


class FakeSarvamClient:
    async def speech_to_text(self, audio_bytes: bytes, **kwargs):
        return {
            "transcript": "Hi Amma, I reached Kochi safely and will call you at 8 PM.",
            "language_code": "en-IN",
        }

    async def identify_language(self, text: str):
        return {"language_code": "en-IN"}

    async def chat_complete(self, messages, **kwargs):
        return {
            "choices": [
                {
                    "message": {
                        "content": "Reached Kochi safely and will call at 8 PM tonight."
                    }
                }
            ]
        }

    async def translate(self, text: str, source_language_code: str, target_language_code: str, **kwargs):
        return {"translated_text": f"[{target_language_code}] {text}"}

    async def text_to_speech(self, text: str, target_language_code: str = "ml-IN", **kwargs):
        return {"audios": ["UklGRiQAAABXQVZF"]}


def test_supported_languages():
    assert len(SUPPORTED_LANGUAGES) == 11
    assert validate_language("ml-IN") == "ml-IN"


def test_relay_voice_note_pipeline():
    result = asyncio.run(
        relay_voice_note(FakeSarvamClient(), b"fake-wav", target_language="ml-IN")
    )
    assert result.source_language == "en-IN"
    assert result.target_language == "ml-IN"
    assert "Kochi" in result.summary_text
    assert result.translated_text.startswith("[ml-IN]")
    assert result.audio_base64 == "UklGRiQAAABXQVZF"
