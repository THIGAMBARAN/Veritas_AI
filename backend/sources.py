"""Optional operator-reviewed source registry, isolated from untrusted feed text.

A match confirms that a passage exists in the curated registry, not that the
publisher's claim is true. The public API cannot create trusted records.
"""

import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field

from backend.security import guard

logger = logging.getLogger(__name__)
TRUSTED_HOSTS = {
    "rbi.org.in",
    "www.rbi.org.in",
    "nseindia.com",
    "www.nseindia.com",
    "bseindia.com",
    "www.bseindia.com",
    "sebi.gov.in",
    "www.sebi.gov.in",
    "archives.nseindia.com",
}


class ReviewedPassage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    publisher: str = Field(min_length=1, max_length=120)
    url: str = Field(max_length=2048)
    published_at: str = Field(min_length=1, max_length=40)
    passage: str = Field(min_length=20, max_length=12000)


@lru_cache(maxsize=2)
def load_registry(path: str) -> tuple[ReviewedPassage, ...]:
    if not path:
        return ()
    try:
        file = Path(path)
        if file.stat().st_size > 1_000_000:
            raise ValueError("Registry too large")
        raw = json.loads(file.read_text(encoding="utf-8"))
        if not isinstance(raw, list) or len(raw) > 100:
            raise ValueError("Registry must contain at most 100 records")
        records = [ReviewedPassage.model_validate(item) for item in raw]
        for record in records:
            parsed = urlparse(record.url)
            if (
                parsed.scheme != "https"
                or parsed.hostname not in TRUSTED_HOSTS
                or parsed.username
                or parsed.password
            ):
                raise ValueError("Unsupported publisher URL")
            if guard(record.passage)[0] == "blocked":
                raise ValueError("Instruction-like content in registry")
        return tuple(records)
    except (OSError, ValueError):
        logger.warning("Reviewed passage registry unavailable or invalid")
        return ()


def match_reviewed(text: str) -> ReviewedPassage | None:
    """Require full normalized passage equality; never grant trust by URL alone."""
    if len(text.strip()) < 20 or guard(text)[0] == "blocked":
        return None
    key = " ".join(text.split())
    for record in load_registry(os.getenv("VERITAS_REVIEWED_SOURCES", "")):
        if key == " ".join(record.passage.split()):
            return record
    return None
