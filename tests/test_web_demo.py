"""Offline integration checks using loopback servers for the app and Sarvam."""
import base64
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from threading import Thread
import unittest
from unittest.mock import patch
import zipfile
import zlib

import web_demo


class MockSarvam(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, status=200):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.calls.append((self.path, self.headers.get("api-subscription-key"), body))
        if self.path == "/doc-ai/v1/job/parse":
            return self.reply({"job_id": "job-1"})
        data = json.loads(body)
        if self.path == "/v1/chat/completions":
            return self.reply({"choices": [{"message": {"content": self.server.answer}}]})
        if self.path == "/translate":
            return self.reply({"translated_text": "translated"})
        if self.path == "/text-to-speech":
            if data["speaker"] == "ritu":
                return self.reply({"error": "Unsupported speaker"}, 400)
            if data["speaker"] == "mani":
                return self.reply({"error": "bad test-secret"}, 403)
            return self.reply({"audios": [self.server.audio]})
        self.reply({}, 404)

    def do_GET(self):
        self.server.calls.append((self.path, self.headers.get("api-subscription-key"), None))
        if self.path == "/doc-ai/v1/job/job-1/status":
            return self.reply({"job_state": "Partially_Completed"})
        if self.path == "/doc-ai/v1/job/job-1/download-url" and not self.server.fallback:
            return self.reply({"download_url": "/archive"})
        if self.path in ("/archive", "/doc-ai/v1/job/job-1/results"):
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as output:
                output.writestr("chapter/page.html", "<p>Tea &amp; books</p>")
            return self.reply(buf.getvalue())
        self.reply({}, 404)


class QuietHandler(web_demo.Handler):
    def log_message(self, *args):
        pass


class WebDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def start(handler):
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            Thread(target=server.serve_forever, daemon=True).start()
            cls.addClassCleanup(server.server_close)
            cls.addClassCleanup(server.shutdown)
            return server

        cls.mock = start(MockSarvam)
        cls.app = start(QuietHandler)
        cls.enterClassContext(patch.dict(os.environ, SARVAM_API_KEY="test-secret",
                                       SARVAM_BASE_URL=f"http://127.0.0.1:{cls.mock.server_port}/"))

    def setUp(self):
        self.mock.calls = []
        self.mock.fallback = False
        self.mock.audio = "UklGRg=="
        self.mock.answer = 'prefix {"challenge":"Think again.", "follow_up":"Why?", "comprehension_score":110} end'
        self.debate = {"chapter_excerpt": "Read two pages.", "user_takeaway": "Reading is easy."}
        web_demo.reset_rate_limits()

    def request(self, path, body=None, status=200, content_type="application/json"):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        conn = HTTPConnection(*self.app.server_address, timeout=5)
        try:
            conn.request("GET" if body is None else "POST", path, body, {"Content-Type": content_type})
            response = conn.getresponse()
            raw = response.read()
            self.assertEqual(response.status, status, raw[:200])
            self.assertNotIn(b"test-secret", raw)
            return raw if path == "/" or not path.startswith("/api/") else json.loads(raw)
        finally:
            conn.close()

    def upload(self, filename, data, status=200):
        return self.request("/api/extract", {"filename": filename,
                            "content_base64": base64.b64encode(data).decode()}, status)

    def test_home_and_health(self):
        home = self.request("/")
        self.assertIn(b"Marginalia", home)
        self.assertIn(b"tap the red button", home)
        self.assertIn(b"Try the sample chapter", home)
        self.assertIn(b'id="retry"', home)
        self.assertIn(b'id="dictate"', home)
        self.assertIn(b"/og.jpg", home)
        self.assertIn(b"/favicon.svg", home)
        info = self.request("/api/health")
        self.assertEqual(info["app"], "Marginalia")
        self.assertEqual(len(info["supported_languages"]), 11)
        self.assertEqual(len(info["chapters"]), 3)
        self.assertTrue(info["api_key_configured"] and info["sarvam_api_key_configured"])
        og = self.request("/og.jpg")
        self.assertTrue(og.startswith(b"\xff\xd8"))
        icon = self.request("/favicon.svg")
        self.assertIn(b"<svg", icon)

    @patch.object(web_demo, "api_key", return_value="")
    def test_local_files_and_missing_key(self, _):
        self.assertEqual(self.upload("notes.md", b"caf\xe9")["text"], "café")
        body = (b'--abc\r\nContent-Disposition: form-data; name="file"; filename="notes.txt"'
                b'\r\n\r\nHello\r\n--abc--\r\n')
        result = self.request("/api/extract", body, 200, "multipart/form-data; boundary=abc")
        self.assertEqual(result["text"], "Hello")
        stream = zlib.compress(b"BT (Hello\\040reader) Tj [(Look) -20 <20636c6f736572>] TJ ET " * 20)
        pdf = b"%PDF-1.4\n1 0 obj << /Filter /FlateDecode >> stream\n" + stream + b"\nendstream\nendobj"
        layer = self.upload("sample.pdf", pdf)
        self.assertEqual(layer["source"], "pdf_text_layer")
        self.assertIn("Hello reader\nLook closer", layer["text"])
        self.assertEqual(layer["products_used"], [])
        self.upload("scan.pdf", b"%PDF", 503)
        self.request("/api/debate", self.debate, 503)
        self.assertFalse(self.mock.calls)

    def test_document_ai(self):
        for fallback in (False, True):
            self.mock.fallback = fallback
            result = self.upload("scan.pdf", b"%PDF")
            self.assertEqual(result["text"], "Tea & books")
            self.assertIn("Document AI", result["products_used"][0])
            self.assertEqual(self.mock.calls[-1][1], "test-secret" if fallback else None)
            for value in (b'name="file"', b'en-IN', b'output_format', b'md'):
                self.assertIn(value, self.mock.calls[0][2])

    def test_debate_and_speaker_retry(self):
        result = self.request("/api/debate", dict(self.debate, speaker="arya"))
        self.assertEqual(result["challenge_english"], "Think again. Why?")
        self.assertEqual(result["comprehension_score"], 100)
        self.assertEqual(result["challenge_localized"], "translated")
        self.assertEqual(result["speaker"], "shubh")
        self.assertEqual(result["requested_speaker"], "arya")
        self.assertTrue(all(key == "test-secret" for _, key, _ in self.mock.calls))
        payloads = [json.loads(body) for _, _, body in self.mock.calls]
        self.assertEqual([p["model"] for p in payloads], ["sarvam-105b-conversations", "mayura:v1", "bulbul:v3", "bulbul:v3"])
        self.assertEqual(payloads[1]["input"], result["challenge_english"])
        self.assertEqual(payloads[2]["speaker"], "ritu")
        self.assertEqual(payloads[3]["inputs"], ["translated"])

    def test_english_unstructured_reply(self):
        self.mock.answer = "Try a different example."
        result = self.request("/api/debate", dict(self.debate, target_language="en-IN"))
        self.assertEqual(result["challenge_localized"], self.mock.answer)
        self.assertEqual(result["comprehension_score"], 60)
        self.assertEqual(result["speaker"], "pooja")
        self.assertEqual(len(self.mock.calls), 2)

    def test_demo(self):
        result = self.request("/api/demo", {"text": "Hello"})
        self.assertEqual(result["translated_text"], "translated")
        self.assertEqual(result["requested_speaker"], "anushka")
        self.assertEqual(result["speaker"], "pooja")
        self.assertEqual(result["audio_base64"], self.mock.audio)

    def test_bad_requests(self):
        for body in (b"{", b"x"*270000, {}, dict(self.debate, mode=[]),
                     dict(self.debate, chapter_excerpt="x"*12001), dict(self.debate, user_takeaway=" ")):
            self.request("/api/debate", body, 400)
        self.upload("unknown.exe", b"data", 400)
        self.upload("huge.txt", b"x" * (web_demo.MAX_FILE + 1), 400)
        self.assertFalse(self.mock.calls)

    def test_rate_limit_and_brand_assets(self):
        web_demo.reset_rate_limits()
        for _ in range(web_demo.RATE_LIMITS["debate"][0]):
            self.request("/api/debate", self.debate)
        limited = self.request("/api/debate", self.debate, 429)
        self.assertIn("Too many requests", limited["error"])
        hosted = self.request("/static/og.jpg")
        self.assertTrue(hosted.startswith(b"\xff\xd8"))

    def test_listen_address_honors_port(self):
        with patch.dict(os.environ, PORT="9042", HOST=""):
            self.assertEqual(web_demo.listen_address(), ("0.0.0.0", 9042))
        with patch.dict(os.environ, PORT="", HOST=""):
            self.assertEqual(web_demo.listen_address(), ("127.0.0.1", 8765))

    def test_hosted_app(self):
        try:
            from fastapi.testclient import TestClient
            import marginalia_app
        except ImportError:
            self.skipTest("FastAPI is only required for hosted deploys.")
        client = TestClient(marginalia_app.app)
        home = client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"tap the red button", home.content)
        self.assertIn(b"Try the sample chapter", home.content)
        self.assertEqual(client.get("/og.jpg").status_code, 200)
        self.assertEqual(client.get("/favicon.svg").status_code, 200)
        health = client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["app"], "Marginalia")
        debate = client.post("/api/debate", json=self.debate)
        self.assertEqual(debate.status_code, 200)
        self.assertEqual(debate.json()["challenge_localized"], "translated")

    def test_upstream_errors(self):
        result = self.request("/api/debate", dict(self.debate, speaker="mani"), 403)
        self.assertEqual(result["endpoint"], "text-to-speech")
        self.mock.audio = "invalid!"
        result = self.request("/api/debate", self.debate, 502)
        self.assertEqual(result["endpoint"], "text-to-speech")
