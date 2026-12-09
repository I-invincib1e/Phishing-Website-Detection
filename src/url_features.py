"""Deterministic raw-URL lexical, structural, and deception feature extractor.

Designed for zero-network, pre-fetch inference so URLs can be scored safely
without contacting potentially malicious hosts.
"""

from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from typing import Iterable
from urllib.parse import urlparse

import pandas as pd

MULTI_PART_TLDS = frozenset({
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "net.uk",
    "co.in", "ac.in", "gov.in", "edu.in", "res.in", "org.in", "net.in",
    "com.au", "net.au", "org.au", "edu.au", "gov.au",
    "co.jp", "ne.jp", "or.jp", "ac.jp",
    "com.br", "org.br", "gov.br",
    "co.za", "co.nz", "com.sg", "com.cn", "com.mx", "com.tr", "co.kr",
})

SHORTENER_DOMAINS = frozenset({
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "rb.gy", "cutt.ly", "shorturl.at", "tiny.cc", "rebrand.ly", "bl.ink",
    "soo.gd", "v.gd", "trib.al", "cli.gs", "qr.ae",
})

SUSPICIOUS_TLDS = frozenset({
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "click", "work", "zip",
    "mov", "country", "stream", "kim", "loan", "buzz", "icu", "monster",
    "cfd", "sbs", "quest", "cam", "cyou", "rest", "fit",
})

SUSPICIOUS_TOKENS = (
    "login", "signin", "sign-in", "verify", "update", "secure", "account",
    "banking", "confirm", "wallet", "password", "credential", "webscr",
    "support", "billing", "unlock", "suspend", "recover", "auth", "token",
)

TARGET_BRANDS = (
    "paypal", "apple", "microsoft", "google", "amazon", "netflix", "facebook",
    "instagram", "whatsapp", "chase", "wellsfargo", "bankofamerica", "citibank",
    "sbi", "hdfc", "icici", "axisbank", "paytm", "phonepe", "dhl", "fedex",
    "ups", "usps", "binance", "coinbase", "dropbox", "adobe", "linkedin",
)

URL_FEATURE_NAMES = [
    "url_length",
    "host_length",
    "path_length",
    "query_length",
    "num_dots",
    "num_hyphens",
    "num_underscores",
    "num_slashes",
    "num_digits",
    "host_digits",
    "num_query_params",
    "num_special_chars",
    "digit_ratio",
    "letter_ratio",
    "char_continuation_rate",
    "url_shannon_entropy",
    "host_shannon_entropy",
    "subdomain_count",
    "has_ip_address",
    "has_at_symbol",
    "has_double_slash_redirect",
    "is_https",
    "has_punycode",
    "is_shortener",
    "has_suspicious_tld",
    "suspicious_token_count",
    "brand_impersonation_signal",
    "has_nonstandard_port",
]

DEBIASED_HOST_FEATURE_NAMES = [
    "host_length",
    "host_dots",
    "host_hyphens",
    "host_underscores",
    "host_digits",
    "host_digit_ratio",
    "host_letter_ratio",
    "host_char_continuation_rate",
    "host_shannon_entropy",
    "subdomain_count",
    "tld_length",
    "has_ip_address",
    "has_punycode",
    "is_shortener",
    "has_suspicious_tld",
    "host_suspicious_tokens",
    "brand_in_subdomain",
]

_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")


def _normalize_url(url: str) -> str:
    text = (url or "").strip()
    if not text:
        return "http://"
    if not _SCHEME_RE.match(text):
        return f"http://{text}"
    return text


def _shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _char_continuation_rate(text: str) -> float:
    if not text:
        return 0.0
    max_alpha = max_digit = max_sym = 0
    cur_type = None
    cur_len = 0
    for ch in text:
        if ch.isalpha():
            ctype = "a"
        elif ch.isdigit():
            ctype = "d"
        else:
            ctype = "s"
        if ctype == cur_type:
            cur_len += 1
        else:
            cur_type = ctype
            cur_len = 1
        if ctype == "a" and cur_len > max_alpha:
            max_alpha = cur_len
        elif ctype == "d" and cur_len > max_digit:
            max_digit = cur_len
        elif ctype == "s" and cur_len > max_sym:
            max_sym = cur_len
    return (max_alpha + max_digit + max_sym) / len(text)


def _is_ip_host(host: str) -> bool:
    clean = host.strip("[]")
    if not clean:
        return False
    try:
        ipaddress.ip_address(clean)
        return True
    except ValueError:
        return False


def _split_domain(host: str) -> tuple[str, str, int]:
    """Return (registered_domain, tld, subdomain_count) for a lowercase hostname."""
    clean = host.strip(".").lower()
    if not clean:
        return "", "", 0
    if _is_ip_host(clean):
        return clean, "", 0
    labels = [lbl for lbl in clean.split(".") if lbl]
    if len(labels) <= 1:
        return clean, clean, 0
    last_two = f"{labels[-2]}.{labels[-1]}"
    if len(labels) >= 3 and last_two in MULTI_PART_TLDS:
        reg = f"{labels[-3]}.{last_two}"
        tld = last_two
        sub_count = max(len(labels) - 3, 0)
    else:
        reg = last_two
        tld = labels[-1]
        sub_count = max(len(labels) - 2, 0)
    return reg, tld, sub_count


def extract_registered_domain(url: str) -> str:
    """Extract normalized registered domain for domain-grouped splitting."""
    parsed = urlparse(_normalize_url(url))
    host = (parsed.hostname or "").lower()
    reg, _, _ = _split_domain(host)
    return reg or host or "unknown"


def extract_url_features(url: str) -> dict[str, float]:
    """Extract deterministic lexical and structural security features from a raw URL."""
    raw = (url or "").strip()
    norm = _normalize_url(raw)
    parsed = urlparse(norm)

    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    query = parsed.query or ""

    reg_domain, tld, subdomain_count = _split_domain(host)
    is_ip = _is_ip_host(host)

    url_len = len(raw)
    digits = sum(ch.isdigit() for ch in raw)
    letters = sum(ch.isalpha() for ch in raw)
    body_without_scheme = norm.split("://", 1)[-1]
    special_chars = sum(not ch.isalnum() for ch in body_without_scheme)

    lower_raw = raw.lower()
    rest_after_scheme = norm.split("://", 1)[-1]
    has_double_slash_redirect = 1.0 if "//" in (path + ("?" + query if query else "")) else 0.0

    # Check if a targeted brand name appears outside the true registered domain label.
    reg_stem = reg_domain.split(".")[0] if reg_domain else ""
    sub_and_path = f"{host.removesuffix(reg_domain)}/{path}/{query}".lower()
    brand_impersonation = 0.0
    for brand in TARGET_BRANDS:
        if brand in lower_raw and reg_stem != brand:
            if brand in sub_and_path or (brand in reg_stem and reg_stem != brand):
                brand_impersonation = 1.0
                break

    port = None
    try:
        port = parsed.port
    except ValueError:
        port = -1

    denom = max(url_len, 1)
    query_params = query.count("=") if query else 0
    suspicious_tokens = sum(1 for tok in SUSPICIOUS_TOKENS if tok in lower_raw)

    return {
        "url_length": float(url_len),
        "host_length": float(len(host)),
        "path_length": float(len(path)),
        "query_length": float(len(query)),
        "num_dots": float(raw.count(".")),
        "num_hyphens": float(raw.count("-")),
        "num_underscores": float(raw.count("_")),
        "num_slashes": float(rest_after_scheme.count("/")),
        "num_digits": float(digits),
        "host_digits": float(sum(ch.isdigit() for ch in host)),
        "num_query_params": float(query_params),
        "num_special_chars": float(special_chars),
        "digit_ratio": float(digits / denom),
        "letter_ratio": float(letters / denom),
        "char_continuation_rate": float(_char_continuation_rate(body_without_scheme)),
        "url_shannon_entropy": float(_shannon_entropy(raw)),
        "host_shannon_entropy": float(_shannon_entropy(host)),
        "subdomain_count": float(subdomain_count),
        "has_ip_address": 1.0 if is_ip else 0.0,
        "has_at_symbol": 1.0 if "@" in rest_after_scheme else 0.0,
        "has_double_slash_redirect": has_double_slash_redirect,
        "is_https": 1.0 if scheme == "https" else 0.0,
        "has_punycode": 1.0 if "xn--" in host else 0.0,
        "is_shortener": 1.0 if reg_domain in SHORTENER_DOMAINS else 0.0,
        "has_suspicious_tld": 1.0 if tld in SUSPICIOUS_TLDS else 0.0,
        "suspicious_token_count": float(suspicious_tokens),
        "brand_impersonation_signal": brand_impersonation,
        "has_nonstandard_port": 1.0 if (port is not None and port not in (80, 443)) else 0.0,
    }


def extract_url_features_batch(urls: Iterable[str]) -> pd.DataFrame:
    """Vectorized batch helper returning a DataFrame ordered by URL_FEATURE_NAMES."""
    rows = [extract_url_features(u) for u in urls]
    return pd.DataFrame(rows, columns=URL_FEATURE_NAMES)


def extract_debiased_host_features(url: str) -> tuple[dict[str, float], str]:
    """Extract scheme/www/path-invariant hostname features and canonical host string."""
    parsed = urlparse(_normalize_url(url))
    host = (parsed.hostname or "").lower()
    host_no_www = host[4:] if host.startswith("www.") else host
    reg, tld, sub_count = _split_domain(host_no_www)
    digits = sum(ch.isdigit() for ch in host_no_www)
    letters = sum(ch.isalpha() for ch in host_no_www)
    denom = max(len(host_no_www), 1)
    reg_stem = reg.split(".")[0] if reg else ""
    sub_part = host_no_www.removesuffix(reg)
    brand_sub = 1.0 if any(b in sub_part and reg_stem != b for b in TARGET_BRANDS) else 0.0
    if not brand_sub and reg_stem:
        brand_sub = 1.0 if any(b in reg_stem and reg_stem != b for b in TARGET_BRANDS) else 0.0

    feats = {
        "host_length": float(len(host_no_www)),
        "host_dots": float(host_no_www.count(".")),
        "host_hyphens": float(host_no_www.count("-")),
        "host_underscores": float(host_no_www.count("_")),
        "host_digits": float(digits),
        "host_digit_ratio": float(digits / denom),
        "host_letter_ratio": float(letters / denom),
        "host_char_continuation_rate": float(_char_continuation_rate(host_no_www)),
        "host_shannon_entropy": float(_shannon_entropy(host_no_www)),
        "subdomain_count": float(sub_count),
        "tld_length": float(len(tld.replace(".", ""))),
        "has_ip_address": 1.0 if _is_ip_host(host) else 0.0,
        "has_punycode": 1.0 if "xn--" in host else 0.0,
        "is_shortener": 1.0 if reg in SHORTENER_DOMAINS else 0.0,
        "has_suspicious_tld": 1.0 if tld in SUSPICIOUS_TLDS else 0.0,
        "host_suspicious_tokens": float(sum(1 for tok in SUSPICIOUS_TOKENS if tok in host_no_www)),
        "brand_in_subdomain": brand_sub,
    }
    return feats, host_no_www


def extract_debiased_host_batch(urls: Iterable[str]) -> tuple[pd.DataFrame, list[str]]:
    """Batch helper returning (DataFrame of DEBIASED_HOST_FEATURE_NAMES, canonical hosts)."""
    rows = []
    hosts = []
    for u in urls:
        feats, h = extract_debiased_host_features(u)
        rows.append(feats)
        hosts.append(h)
    return pd.DataFrame(rows, columns=DEBIASED_HOST_FEATURE_NAMES), hosts
