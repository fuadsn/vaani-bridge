"""End-to-end multilingual voice note & document relay pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from src.languages import SUPPORTED_LANGUAGES, validate_language
if TYPE_CHECKING:
    from src.sarvam_client import SarvamClient


@dataclass
class RelayResult:
    source_language: str
    target_language: str
    original_text: str
    summary_text: str
    translated_text: str
    audio_base64: str | None


async def relay_voice_note(
    client: SarvamClient,
    audio_bytes: bytes,
    target_language: str = "ml-IN",
    speaker: str = "anushka",
) -> RelayResult:
    """Transcribe a voice note, summarize key takeaways, translate, and synthesize speech."""
    validate_language(target_language)

    stt = await client.speech_to_text(audio_bytes)
    transcript = stt.get("transcript", "").strip()
    source_lang = stt.get("language_code") or "en-IN"

    if source_lang == "unknown" and transcript:
        lid = await client.identify_language(transcript)
        source_lang = lid.get("language_code", "en-IN")

    summary_resp = await client.chat_complete(
        messages=[
            {
                "role": "system",
                "content": (
                    "You help families stay close across languages. "
                    "Summarize the voice note warmly in 2 short sentences and list any action item."
                ),
            },
            {"role": "user", "content": transcript},
        ]
    )
    summary = (
        summary_resp.get("choices", [{}])[0]
        .get("message", {})
        .get("content", transcript)
        .strip()
    )

    translated = summary
    if source_lang != target_language:
        tr = await client.translate(
            text=summary,
            source_language_code=source_lang if source_lang in SUPPORTED_LANGUAGES else "en-IN",
            target_language_code=target_language,
        )
        translated = tr.get("translated_text", summary)

    tts = await client.text_to_speech(
        text=translated,
        target_language_code=target_language,
        speaker=speaker,
    )
    audios: list[Any] = tts.get("audios") or []
    audio_b64 = audios[0] if audios else None

    return RelayResult(
        source_language=source_lang,
        target_language=target_language,
        original_text=transcript,
        summary_text=summary,
        translated_text=translated,
        audio_base64=audio_b64,
    )
