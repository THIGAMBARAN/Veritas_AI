"""Untrusted small PDF inspection in a timeout-bounded subprocess."""

import base64
import binascii
import json
import subprocess
import sys

from backend.security import guard

SCRIPT = """
import io, json, sys
from pypdf import PdfReader
reader = PdfReader(io.BytesIO(sys.stdin.buffer.read()), strict=True)
if reader.is_encrypted or len(reader.pages) > 8:
    raise ValueError('Unsupported PDF')
parts = []
for page in reader.pages:
    parts.append((page.extract_text() or '')[:12000])
metadata = str(reader.metadata or '')[:12000]
print(json.dumps({'text': '\\n'.join(parts)[:12000], 'metadata': metadata}))
"""


def inspect(encoded):
    try:
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > 45000 or not raw.startswith(b"%PDF-"):
            raise ValueError("Only small PDFs supported")
        # Never execute embedded scripts, attachments, or links. No trust elevation.
        proc = subprocess.run(
            [sys.executable, "-I", "-c", SCRIPT], input=raw, capture_output=True, timeout=5, check=True
        )
        data = json.loads(proc.stdout)
        verdict, reason = guard(data["text"] + "\n" + data["metadata"])
        return {"status": verdict, "reason": reason, "text": data["text"], "trusted": False}
    except (ValueError, binascii.Error, subprocess.SubprocessError, OSError):
        raise ValueError("PDF rejected or extraction timed out") from None
