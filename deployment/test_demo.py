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
