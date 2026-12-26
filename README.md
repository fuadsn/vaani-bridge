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

## Day 2: Live web demo (no installs)

Run the demo from the repository root with plain Python 3. Set `SARVAM_API_KEY` in your shell or put `SARVAM_API_KEY=your-key-here` in the repository's `.env` file. A non-empty environment variable takes precedence.

```bash
export SARVAM_API_KEY='your-key-here'  # omit if using .env
python3 web_demo.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765), choose the languages and speaker, then select **Translate & Speak with Sarvam AI**. The server sends your message to Sarvam AI. If your browser blocks autoplay, press play in the audio controls.

The demo maps legacy speaker names to `bulbul:v3` voices. The default is anushka → pooja. The other mappings are abhilash → shubh, manisha → priya, vidya → ishita, arya → ritu, karun → ratan and hitesh → mani. Native v3 names pass through unchanged. If Bulbul rejects a speaker with HTTP 400, the demo retries once with shubh. The response includes both `requested_speaker` and the voice used in `speaker`.

- `GET /api/health` lists supported languages, speakers, `speaker_mapping` and products, and reports whether a key is configured.
- `POST /api/demo` accepts a JSON message of up to 1,000 characters and returns the translation, base64 WAV audio, latency in milliseconds and products used. The example uses the default languages and speaker. Choosing the same language for both skips translation and calls only Bulbul.

```bash
curl http://127.0.0.1:8765/api/health
curl http://127.0.0.1:8765/api/demo \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hi Amma, I reached Kochi safely!","source_language":"en-IN","target_language":"ml-IN","speaker":"anushka"}'
```

## Build Log

- **Day 1 (Dec 25):** Scaffolded FastAPI service, async `SarvamClient` covering 6 Sarvam AI APIs, end-to-end voice relay pipeline, 11-language registry, and unit tests.
- **Day 2 (Dec 26):** Added a zero-dependency web demo (`web_demo.py` + `static/index.html`) wired to the live Sarvam Mayura Translate (`mayura:v1`) and Bulbul TTS (`bulbul:v3`) APIs. Runs with plain `python3` and no installs.
- **Day 3–4 (Dec 27–28):** Add family contact profiles, voice note history, and deploy live demo.
- **Day 5 (Dec 29–30):** Polish demo video, benchmarks, and final submission.
