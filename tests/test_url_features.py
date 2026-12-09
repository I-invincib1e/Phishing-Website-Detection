"""Unit tests for deterministic URL lexical feature extraction."""

import unittest

from src.url_features import (
    DEBIASED_HOST_FEATURE_NAMES,
    URL_FEATURE_NAMES,
    extract_debiased_host_features,
    extract_registered_domain,
    extract_url_features,
    extract_url_features_batch,
)


class TestUrlFeatures(unittest.TestCase):
    def test_legitimate_https_url(self):
        feats = extract_url_features("https://www.google.com/search?q=cybersecurity")
        self.assertEqual(set(feats.keys()), set(URL_FEATURE_NAMES))
        self.assertEqual(feats["is_https"], 1.0)
        self.assertEqual(feats["has_ip_address"], 0.0)
        self.assertEqual(feats["has_punycode"], 0.0)
        self.assertEqual(feats["brand_impersonation_signal"], 0.0)
        self.assertEqual(feats["subdomain_count"], 1.0)

    def test_ip_punycode_brand_impersonation(self):
        phish = "http://paypal.login.verify-account.xn--p1ai/webscr?cmd=1&id=2"
        feats = extract_url_features(phish)
        self.assertEqual(feats["is_https"], 0.0)
        self.assertEqual(feats["has_punycode"], 1.0)
        self.assertEqual(feats["brand_impersonation_signal"], 1.0)
        self.assertGreaterEqual(feats["suspicious_token_count"], 3.0)
        self.assertEqual(feats["num_query_params"], 2.0)

        ip_feats = extract_url_features("http://192.168.1.45:8080/login//redirect")
        self.assertEqual(ip_feats["has_ip_address"], 1.0)
        self.assertEqual(ip_feats["has_nonstandard_port"], 1.0)
        self.assertEqual(ip_feats["has_double_slash_redirect"], 1.0)

    def test_registered_domain_multipart_tld(self):
        self.assertEqual(extract_registered_domain("https://portal.sbi.co.in/login"), "sbi.co.in")
        self.assertEqual(extract_registered_domain("https://accounts.google.com"), "google.com")
        self.assertEqual(extract_registered_domain("http://bit.ly/3xyz"), "bit.ly")
        self.assertEqual(extract_url_features("http://bit.ly/3xyz")["is_shortener"], 1.0)

    def test_batch_order(self):
        df = extract_url_features_batch(["https://example.org", "http://login.evil.xyz/auth"])
        self.assertEqual(list(df.columns), URL_FEATURE_NAMES)
        self.assertEqual(len(df), 2)
        self.assertEqual(df.loc[1, "has_suspicious_tld"], 1.0)

    def test_debiased_trailing_slash_invariance(self):
        f1, h1 = extract_debiased_host_features("https://www.bamu.ac.in/")
        f2, h2 = extract_debiased_host_features("http://bamu.ac.in")
        self.assertEqual(h1, "bamu.ac.in")
        self.assertEqual(h1, h2)
        self.assertEqual(f1, f2)
        self.assertEqual(set(f1.keys()), set(DEBIASED_HOST_FEATURE_NAMES))


if __name__ == "__main__":
    unittest.main()
