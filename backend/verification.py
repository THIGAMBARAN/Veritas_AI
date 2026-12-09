"""Bounded retrieval from operator-configured official document URLs.

Transport and literal passage matching authenticate provenance, not factual truth.
Untrusted feeds never select network destinations or numerical inputs.
"""

import hashlib
import os
import re
from datetime import datetime, timezone
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import urlsplit

import httpx

from backend.security import guard
from backend.sources import TRUSTED_HOSTS

RATE = re.compile(
    r"(?:increase|raise|hike|reduce|cut|decrease)(?:d|s)?\s+(?:the\s+)?(?:policy\s+)?repo rate[^.;]{0,100}?\s+by\s+(\d{1,3})\s+basis points",
    re.I,
)


class DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.current = []
        self.skip = 0
        self.blocks = {"p", "li", "h1", "h2", "h3", "td", "br", "div"}

    def flush(self):
        value = " ".join(" ".join(self.current).split())
        if value:
            self.parts.append(value)
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "template", "iframe", "noscript"}:
            self.skip += 1
        if tag in self.blocks and not self.skip:
            self.flush()

    def handle_endtag(self, tag):
        if tag in {"script", "style", "template", "iframe", "noscript"}:
            self.skip = max(0, self.skip - 1)
        if tag in self.blocks and not self.skip:
            self.flush()

    def handle_data(self, data):
        if not self.skip:
            self.current.append(data)


def allowed(url):
    parsed = urlsplit(url)
    return (
        parsed.scheme == "https"
        and parsed.hostname in TRUSTED_HOSTS
        and not parsed.username
        and not parsed.password
        and parsed.port in (None, 443)
        and parsed.path not in ("", "/")
        and not parsed.fragment
    )


@lru_cache(maxsize=16)
def retrieve(url, bucket):
    if not allowed(url):
        raise ValueError("Official document URL required")
    with httpx.Client(timeout=8, follow_redirects=False, trust_env=False) as client:
        with client.stream("GET", url, headers={"Accept": "text/html"}) as response:
            response.raise_for_status()
            if "text/html" not in response.headers.get("content-type", "").lower():
                raise ValueError("Only official HTML documents supported")
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > 1_000_000:
                    raise ValueError("Document too large")
            encoding = response.encoding or "utf-8"
    parser = DocumentParser()
    parser.feed(body.decode(encoding, errors="replace"))
    parser.flush()
    return tuple(parser.parts), hashlib.sha256(body).hexdigest(), datetime.now(timezone.utc).isoformat()


DEFAULT_DOCUMENT = "https://www.rbi.org.in/scripts/FS_Notification.aspx?Id=12854&Mode=0&fn=2752"


def official_urls():
    return [
        u.strip()
        for u in os.getenv("VERITAS_OFFICIAL_DOCUMENTS", DEFAULT_DOCUMENT).split(",")[:6]
        if u.strip()
    ]


def available_passages(bucket):
    results = []
    for url in official_urls():
        try:
            parts, _, _ = retrieve(url, bucket)
        except (ValueError, httpx.HTTPError, UnicodeError):
            continue
        results.extend(
            {"url": url, "passage": p}
            for p in parts
            if 20 <= len(p) <= 12000 and event_kind(p) and guard(p)[0] != "blocked"
        )
    return results[:12]


def verify(text, copies, bucket):
    """Exact complete normalized paragraph match, not fuzzy semantic entailment."""
    if copies != 1 or guard(text)[0] == "blocked" or len(text.strip()) < 20:
        return None
    wanted = " ".join(text.split())
    urls = official_urls()
    for url in urls:
        if not url.strip():
            continue
        try:
            parts, digest, fetched = retrieve(url.strip(), bucket)
        except (ValueError, httpx.HTTPError, UnicodeError):
            continue
        for index, passage in enumerate(parts, 1):
            if passage == wanted and guard(passage)[0] != "blocked":
                return {
                    "url": url.strip(),
                    "passage": passage,
                    "locator": f"Extracted HTML block {index}",
                    "document_sha256": digest,
                    "retrieved_at": fetched,
                }
    return None


def event_kind(passage):
    match = RATE.search(passage)
    if not match or not 0 < int(match.group(1)) <= 200:
        return None
    # Only classify the event. No calibrated causal model exists.
    return "rate_change"
