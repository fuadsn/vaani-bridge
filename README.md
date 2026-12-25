# VaaniBridge

**Multilingual Indian voice note & document companion** built for the **Sarvam Year-End Hackathon (Dec 25–30, 2026)**.

Speak in your language or upload a household bill/prescription, and VaaniBridge transcribes, summarizes, translates, and speaks it back in your family member's preferred Indian language.

## Architecture

```mermaid
flowchart LR
    A[Voice Note / PDF] --> B[Sarvam Saaras STT / Doc AI]
    B --> C[Sarvam Language ID]
    C --> D[Sarvam LLM Summary & Action Items]
    D --> E[Sarvam Mayura Translation]
    E --> F[Sarvam Bulbul TTS Audio Reply]
```

## Sarvam AI Products Used

- **Speech-to-Text (`saaras:v3`)** — transcribes Indian-accented and regional voice notes.
- **Language Identification (`text-lid`)** — detects the source language automatically.
- **LLM (`sarvam-m`)** — summarizes voice notes and extracts reminders/action items.
- **Translation (`mayura:v1`)** — translates across 11 Indian languages.
- **Text-to-Speech (`bulbul:v3`)** — generates natural regional-language voice replies.
- **Document Intelligence** — extracts text from bills, prescriptions, and notices to read aloud.

## Supported Languages (11)

Malayalam (`ml-IN`), Hindi (`hi-IN`), Tamil (`ta-IN`), Kannada (`kn-IN`), Telugu (`te-IN`), Bengali (`bn-IN`), Marathi (`mr-IN`), Gujarati (`gu-IN`), Punjabi (`pa-IN`), Odia (`od-IN`), and English (`en-IN`).

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # add your SARVAM_API_KEY
uvicorn app:app --reload
```

## Build Log

- **Day 1 (Dec 25):** Scaffolded FastAPI service, async `SarvamClient` covering 6 Sarvam AI APIs, end-to-end voice relay pipeline, 11-language registry, and unit tests.
- **Day 2 (Dec 26):** Wire live Sarvam API credits, add Document AI bill/prescription reader endpoint, and build web UI.
- **Day 3–4 (Dec 27–28):** Add family contact profiles, voice note history, and deploy live demo.
- **Day 5 (Dec 29–30):** Polish demo video, benchmarks, and final submission.
