"""Supported Indian languages for VaaniBridge."""

SUPPORTED_LANGUAGES = {
    "ml-IN": "Malayalam",
    "hi-IN": "Hindi",
    "ta-IN": "Tamil",
    "kn-IN": "Kannada",
    "te-IN": "Telugu",
    "bn-IN": "Bengali",
    "mr-IN": "Marathi",
    "gu-IN": "Gujarati",
    "pa-IN": "Punjabi",
    "od-IN": "Odia",
    "en-IN": "English (India)",
}


def validate_language(code: str) -> str:
    if code not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Unsupported language '{code}'. Choose one of: {', '.join(SUPPORTED_LANGUAGES)}"
        )
    return code
