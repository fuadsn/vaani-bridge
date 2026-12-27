# Marginalia — Author-Debate Voice Companion

**Sarvam Year-End Hackathon · Track 01 · Read More Books**

Pick a chapter, put its argument in your own words, and press **Challenge Me**. An AI persona questions one assumption in your reading, then asks a follow-up in your chosen language. Listen on the cassette deck, switch the transcript to English, and revise your takeaway for another round.

## Quickstart

Put your key in a file named `.env` in the repository root.

```dotenv
SARVAM_API_KEY=your-key-here
```

Run the standard-library server with Python 3.13.

```bash
python3 web_demo.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). The first chapter and takeaway are ready. Press **Challenge Me** for a skeptical response in Malayalam with Pooja’s voice. If autoplay is blocked, press play beneath the transcript.

- Choose *Atomic Habits* by James Clear, *Zero to One* by Peter Thiel, or *The Psychology of Money* by Morgan Housel. The short readings are original paraphrases. Click a highlighted sentence to copy it into your note.
- Drop a PDF, TXT, or Markdown file onto the shelf to use your own chapter. Write a takeaway before starting a debate.
- The score and blind-spot tag reflect the model’s assessment of this reading. Debate history lasts until you reload the page.

Use `--host` and `--port` to change the listening address. If `PORT` is set, the server binds `0.0.0.0` on that port unless you pass `--host` or `--port`. Hosted deploys load `marginalia_app:app`. For a local mock, set `SARVAM_BASE_URL` to its base URL and use a dummy key. The default upstream is `https://api.sarvam.ai`. Nonempty environment variables take precedence over `.env`.

## Architecture

```mermaid
flowchart TD
    A[Chapter PDF] --> B[Local PDF text layer]
    B -->|Under 200 characters| C[Sarvam Document AI parse job]
    B -->|Readable text| D[Chapter excerpt]
    C --> D
    E[TXT, Markdown or shelf selection] --> D
    D --> F[Sarvam-M debate]
    G[Takeaway and persona] --> F
    F -->|English challenge and question| H[Mayura translation]
    F -->|English selected| I[Bulbul v3 TTS]
    H --> I
    I --> J[Cassette deck playback]
    F --> K[Score and blind spot]
```

### Sarvam products and data flow

| Product | Role |
| --- | --- |
| Document AI | Receives the full PDF only when local extraction finds too little text. The server polls the parse job for about 90 seconds and reads text from the result ZIP in memory. |
| Sarvam-M (`sarvam-m`) | Receives the excerpt, title, author, persona and takeaway. Returns an English challenge, follow-up question, tag and score. |
| Mayura (`mayura:v1`) | Translates the spoken challenge and question for languages other than English. |
| Bulbul (`bulbul:v3`) | Speaks the result in the selected voice. The server returns base64 audio to the browser. |

Browsing and local text extraction work without a key. The PDF reader handles simple text operators and Flate-compressed streams. Scans and complex font encodings may need Document AI. The API key stays on the server.

### Debate modes

| Mode | Approach |
| --- | --- |
| Skeptical Author (`skeptical_author`) | Speaks in the author’s role and challenges your interpretation against the passage. |
| Socratic Mentor (`socratic_mentor`) | Uses gentle questions to uncover gaps in your reasoning. |
| Devil’s Advocate (`devils_advocate`) | Makes a forceful case for the opposing position. |

### Supported languages

Malayalam (`ml-IN`), Hindi (`hi-IN`), Tamil (`ta-IN`), Kannada (`kn-IN`), Telugu (`te-IN`), Bengali (`bn-IN`), Marathi (`mr-IN`), Gujarati (`gu-IN`), Punjabi (`pa-IN`), Odia (`od-IN`), and English (India) (`en-IN`).

The deck offers Pooja, Priya, Ishita, Ritu, Shubh, Ratan and Mani. The API also accepts legacy speaker names. When Bulbul returns HTTP 400 mentioning the speaker, the server retries once with `shubh`.

## HTTP API

### GET / and GET /api/health

The root serves the desk. Health returns chapter data, languages, speakers and mappings, modes, products, and the equivalent flags `api_key_configured` and `sarvam_api_key_configured`.

```bash
curl http://127.0.0.1:8765/
curl http://127.0.0.1:8765/api/health
```

### POST /api/extract

Send up to 15 MiB using a multipart `file` or JSON with base64 content. The response contains `filename`, `text` (first 12,000 characters), `source` and `products_used`.

```bash
curl http://127.0.0.1:8765/api/extract -F 'file=@chapter.pdf'

curl http://127.0.0.1:8765/api/extract \
  -H 'Content-Type: application/json' \
  -d '{"filename":"chapter.txt","content_base64":"UmVhZCB0d28gcGFnZXMu"}'
```

### POST /api/debate

Provide a nonempty `chapter_excerpt` (up to 12,000 characters) and `user_takeaway` (up to 2,000). The example uses the default mode, language and voice.

```bash
curl http://127.0.0.1:8765/api/debate \
  -H 'Content-Type: application/json' \
  -d '{
    "book_title":"Atomic Habits",
    "author":"James Clear",
    "chapter_excerpt":"A book beside the kettle makes it easy to read two pages every morning.",
    "user_takeaway":"Consistency alone will make me a better reader.",
    "mode":"skeptical_author",
    "target_language":"ml-IN",
    "speaker":"pooja"
  }'
```

`challenge_english` and `challenge_localized` contain the full spoken response. The English question is also available in `follow_up`. The result includes `blind_spot_tag`, `comprehension_score` (0–100), `audio_base64`, `target_language`, `mode`, `requested_speaker`, `speaker`, `latency_ms` and `products_used`.

### POST /api/demo

The original translation and speech endpoint accepts up to 1,000 characters. Matching source and target languages skip translation.

```bash
curl http://127.0.0.1:8765/api/demo \
  -H 'Content-Type: application/json' \
  -d '{"text":"I finished the chapter.","source_language":"en-IN","target_language":"ml-IN","speaker":"anushka"}'
```

Invalid requests return HTTP 400. A missing key returns 503 when a Sarvam call is needed. Upstream errors identify the affected endpoint.

## Offline checks

```bash
python3 -m py_compile web_demo.py
python3 -m unittest discover -s tests -v
PYTHONPATH=tests python3 -c 'import test_pipeline as t; t.test_supported_languages(); t.test_relay_voice_note_pipeline()'
```

The web tests use local mock servers. The last command runs the original standalone test functions, which unittest discovery skips.

## Build Log

- **Day 1 · Dec 25** — Built the FastAPI scaffold, async client, voice relay pipeline, language registry and tests. The original scaffold remains in `src/` and `app.py`.
- **Day 2 · Dec 26** — Added a standard-library web demo for translation and speech.
- **Day 2 · Dec 26** — Pivoted to Marginalia with chapter extraction, three debate personas, multilingual playback and a reading history.
