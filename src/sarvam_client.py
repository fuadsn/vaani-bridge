"""Thin async wrapper around Sarvam AI REST APIs (STT, Translate, LID, LLM, TTS, Doc AI)."""

from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.sarvam.ai"


class SarvamClient:
    """Async client covering Sarvam AI's multilingual speech, text, and document stack."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key or os.getenv("SARVAM_API_KEY", "")
        self.base_url = (base_url or os.getenv("SARVAM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            raise RuntimeError("SARVAM_API_KEY is not set.")
        return {"api-subscription-key": self.api_key}

    async def speech_to_text(
        self,
        audio_bytes: bytes,
        filename: str = "voice.wav",
        language_code: str = "unknown",
        model: str = "saaras:v3",
    ) -> dict[str, Any]:
        """Transcribe speech using Sarvam Saaras."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/speech-to-text",
                headers=self._headers(),
                data={"model": model, "language_code": language_code},
                files={"file": (filename, audio_bytes, "audio/wav")},
            )
            resp.raise_for_status()
            return resp.json()

    async def identify_language(self, text: str) -> dict[str, Any]:
        """Detect the Indian language of a text snippet."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/text-lid",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={"input": text},
            )
            resp.raise_for_status()
            return resp.json()

    async def translate(
        self,
        text: str,
        source_language_code: str,
        target_language_code: str,
        model: str = "mayura:v1",
    ) -> dict[str, Any]:
        """Translate text between Indian languages using Sarvam Mayura."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/translate",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={
                    "input": text,
                    "source_language_code": source_language_code,
                    "target_language_code": target_language_code,
                    "model": model,
                },
            )
            resp.raise_for_status()
            return resp.json()

    async def chat_complete(
        self,
        messages: list[dict[str, str]],
        model: str = "sarvam-m",
        temperature: float = 0.3,
    ) -> dict[str, Any]:
        """Generate structured summaries or replies with Sarvam LLM."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/v1/chat/completions",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                },
            )
            resp.raise_for_status()
            return resp.json()

    async def text_to_speech(
        self,
        text: str,
        target_language_code: str = "ml-IN",
        speaker: str = "anushka",
        model: str = "bulbul:v3",
    ) -> dict[str, Any]:
        """Synthesize natural Indian-language speech using Sarvam Bulbul."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/text-to-speech",
                headers={**self._headers(), "Content-Type": "application/json"},
                json={
                    "inputs": [text],
                    "target_language_code": target_language_code,
                    "speaker": speaker,
                    "model": model,
                },
            )
            resp.raise_for_status()
            return resp.json()

    async def parse_document(
        self,
        file_bytes: bytes,
        filename: str = "document.pdf",
        language_code: str = "en-IN",
    ) -> dict[str, Any]:
        """Extract text from Indian bills, notices, or prescriptions via Sarvam Document AI."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/document-intelligence/v1/extract",
                headers=self._headers(),
                data={"language_code": language_code},
                files={"file": (filename, file_bytes, "application/pdf")},
            )
            resp.raise_for_status()
            return resp.json()
