"""Run the VaaniBridge translation and speech demo with Python 3."""

import argparse
import base64
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import time
import urllib.error
from urllib.parse import unquote, urlsplit
import urllib.request

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
LANGUAGES = {
    "ml-IN": "Malayalam", "hi-IN": "Hindi", "ta-IN": "Tamil",
    "kn-IN": "Kannada", "te-IN": "Telugu", "bn-IN": "Bengali",
    "mr-IN": "Marathi", "gu-IN": "Gujarati", "pa-IN": "Punjabi",
    "od-IN": "Odia", "en-IN": "English (India)",
}
SPEAKER_MAPPING = {
    "anushka": "pooja", "abhilash": "shubh", "manisha": "priya",
    "vidya": "ishita", "arya": "ritu", "karun": "ratan", "hitesh": "mani",
}
SPEAKERS = [
    *SPEAKER_MAPPING,
    "shubh", "aditya", "ritu", "priya", "neha", "rahul", "pooja", "rohan",
    "simran", "kavya", "amit", "dev", "ishita", "shreya", "ratan", "varun",
    "manan", "sumit", "roopa", "kabir", "aayan", "ashutosh", "advait", "anand",
    "tanya", "tarun", "sunny", "mani", "gokul", "vijay", "shruti", "suhani",
    "mohit", "kavitha", "rehan", "soham", "rupali",
]
TRANSLATE = "Mayura Translate (mayura:v1)"
SPEECH = "Bulbul TTS (bulbul:v3)"


def api_key():
    key = os.environ.get("SARVAM_API_KEY", "").strip()
    if key:
        return key
    try:
        lines = (ROOT / ".env").read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return ""
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        name, sep, value = line.partition("=")
        if sep and name.strip() == "SARVAM_API_KEY":
            value = value.strip()
            if len(value) >= 2 and value[0] in "'\"" and value[0] == value[-1]:
                value = value[1:-1]
            return value.strip()
    return ""


def sarvam(endpoint, payload, key):
    request = urllib.request.Request(
        "https://api.sarvam.ai/" + endpoint,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    request.add_unredirected_header("api-subscription-key", key)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def error_body(exc):
    with exc:
        try:
            return exc.read(8192).decode("utf-8", errors="replace")
        except (OSError, HTTPException):
            return ""


class Handler(BaseHTTPRequestHandler):
    def send_body(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, http_status, **fields):
        self.send_body(http_status, "application/json; charset=utf-8", json.dumps(fields).encode())

    def missing(self):
        if self.path.startswith("/api/"):
            self.send_json(404, error="Unknown API route.")
        else:
            self.send_error(404)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/health":
            return self.send_json(
                200, status="ok", supported_languages=LANGUAGES, speakers=SPEAKERS,
                speaker_mapping=SPEAKER_MAPPING,
                sarvam_api_key_configured=bool(api_key()), products=[TRANSLATE, SPEECH],
            )
        if path == "/":
            path = "/static/index.html"
        if not path.startswith("/static/"):
            return self.missing()
        try:
            asset = (STATIC / unquote(path[8:])).resolve()
            relative = asset.relative_to(STATIC)
            if any(part.startswith(".") for part in relative.parts) or not asset.is_file():
                return self.missing()
            body = asset.read_bytes()
        except (ValueError, OSError, RuntimeError):
            return self.missing()
        mime = mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
        self.send_body(200, mime, body)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/demo":
            return self.missing()
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                return self.send_json(400, error="Expected a JSON body up to 64 KiB.")
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, RecursionError):
            return self.send_json(400, error="Invalid JSON body.")
        if not isinstance(data, dict):
            return self.send_json(400, error="Expected a JSON object.")

        text = data.get("text")
        source = data.get("source_language", "en-IN")
        target = data.get("target_language", "ml-IN")
        requested_speaker = data.get("speaker", "anushka")
        if not isinstance(text, str) or not text.strip() or len(text) > 1000:
            return self.send_json(400, error="Enter a message of 1–1000 characters.")
        for code in (source, target):
            if not isinstance(code, str) or code not in LANGUAGES:
                return self.send_json(400, error="Unsupported language code.")
        if requested_speaker not in SPEAKERS:
            return self.send_json(400, error="Unsupported speaker.")
        speaker = SPEAKER_MAPPING.get(requested_speaker, requested_speaker)
        key = api_key()
        if not key:
            return self.send_json(503, error="Set SARVAM_API_KEY in the environment or .env.")

        products = []
        translated = text
        start = time.monotonic()
        try:
            if source != target:
                endpoint = "translate"
                translated = sarvam(endpoint, {
                    "input": text, "source_language_code": source,
                    "target_language_code": target, "model": "mayura:v1",
                }, key)["translated_text"]
                if not isinstance(translated, str) or not translated.strip():
                    raise ValueError("Empty translation")
                products.append(TRANSLATE)

            endpoint = "text-to-speech"
            payload = {
                "inputs": [translated], "target_language_code": target,
                "speaker": speaker, "model": "bulbul:v3",
            }
            try:
                audios = sarvam(endpoint, payload, key)["audios"]
            except urllib.error.HTTPError as exc:
                body = error_body(exc)
                if exc.code != 400 or "speaker" not in body.lower():
                    return self.upstream_error(exc.code, body, key, endpoint)
                speaker = "shubh"
                audios = sarvam(endpoint, {**payload, "speaker": speaker}, key)["audios"]
            latency = round((time.monotonic() - start) * 1000)
            if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
                raise ValueError("Missing audio")
            audio = audios[0]
            if not base64.b64decode(audio, validate=True):
                raise ValueError("Empty audio")
            products.append(SPEECH)
        except urllib.error.HTTPError as exc:
            return self.upstream_error(exc.code, error_body(exc), key, endpoint)
        except (OSError, HTTPException):
            return self.send_json(502, error="Could not reach Sarvam AI.", endpoint=endpoint)
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.send_json(502, error="Invalid response from Sarvam AI.", endpoint=endpoint)

        self.send_json(
            200, original_text=text, translated_text=translated, audio_base64=audio,
            source_language=source, target_language=target, speaker=speaker,
            requested_speaker=requested_speaker, latency_ms=latency, products_used=products,
        )

    def upstream_error(self, status, body, key, endpoint):
        self.send_json(
            status if 400 <= status < 600 else 502,
            error="Sarvam rejected the request.", upstream_status=status,
            upstream_body=body.replace(key, "[redacted]")[:2000], endpoint=endpoint,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        print(f"VaaniBridge running at http://{args.host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
