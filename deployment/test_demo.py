"""Smoke tests for the actual trained artifact."""
import unittest
import gradio as gr
from app import analyze
from src.predict_url import predict_url, _load_model


class DemoTests(unittest.TestCase):
    def test_reject_invalid_input(self):
        for value in ("", "https://", "file:///tmp/example.com", "a b", "x" * 2049,
                      "https://me:secret@example.com", "http://["):
            with self.subTest(value=value), self.assertRaises(gr.Error):
                analyze(value)

    def test_score(self):
        summary, flags, components, reasons = analyze("example.org")
        self.assertIn("risk score", summary)
        self.assertEqual(len(components), 3)
        self.assertEqual(len(reasons), 6)
        self.assertIs(_load_model(), _load_model())

    def test_warning_rules(self):
        result = predict_url("http://127.0.0.1/login/verify/account")
        self.assertGreaterEqual(len(result["deception_flags"]), 2)
        self.assertGreaterEqual(result["phishing_probability"], .9)


class LinkLensTests(unittest.TestCase):
    def test_api(self):
        from fastapi.testclient import TestClient
        from app import app
        with TestClient(app) as client:
            self.assertIn("LinkLens", client.get("/").text)
            for path in ("style.css", "main.js", "jsQR.js"):
                self.assertEqual(client.get("/web/" + path).status_code, 200)
            for url in ("https://<xyz>.org", "file:///invalid.com", "https://me:pw@example.org"):
                self.assertEqual(client.post("/scan", json={"url": url}).status_code, 400)
            for url, expected in (("example.org", "low"), ("example.org/login/verify", "review"),
                                  ("http://127.0.0.1/login/verify", "high")):
                response = client.post("/scan", json={"url": url + "?test=private-value"})
                self.assertEqual(response.json()["verdict"], expected)
                self.assertNotIn("private-value", response.text)


class LaunchTest(unittest.TestCase):
    def test_public_entrypoint(self):
        from fastapi.testclient import TestClient
        from deployment.server import application
        with TestClient(application) as client:
            self.assertIn("<title>LinkLens", client.get("/").text)
            self.assertIn("javascript", client.get("/web/main.js").headers["content-type"])
            self.assertEqual(client.post("/scan", json={"url": "example.org"}).json()["verdict"], "low")
            self.assertEqual(client.get("/config").status_code, 200)
