"""FastAPI entrypoint for VaaniBridge."""

from __future__ import annotations

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from src.languages import SUPPORTED_LANGUAGES, validate_language
from src.pipeline import relay_voice_note
from src.sarvam_client import SarvamClient

load_dotenv()

app = FastAPI(
    title="VaaniBridge",
    description="Multilingual Indian voice note & document companion built for the Sarvam Year-End Hackathon.",
    version="0.1.0",
)


@app.get("/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "supported_languages": SUPPORTED_LANGUAGES,
        "sarvam_products": [
            "saaras:v3 (STT)",
            "text-lid (Language ID)",
            "mayura:v1 (Translate)",
            "sarvam-m (LLM)",
            "bulbul:v3 (TTS)",
            "document-intelligence (Doc AI)",
        ],
    }


@app.post("/relay/voice")
async def relay_voice(
    file: UploadFile = File(...),
    target_language: str = Form("ml-IN"),
    speaker: str = Form("anushka"),
) -> dict[str, object]:
    try:
        validate_language(target_language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    audio_bytes = await file.read()
    client = SarvamClient()
    result = await relay_voice_note(
        client=client,
        audio_bytes=audio_bytes,
        target_language=target_language,
        speaker=speaker,
    )
    return {
        "source_language": result.source_language,
        "target_language": result.target_language,
        "original_text": result.original_text,
        "summary_text": result.summary_text,
        "translated_text": result.translated_text,
        "audio_base64": result.audio_base64,
    }
