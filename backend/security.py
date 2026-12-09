"""Fail-closed trust boundary and bounded HTTP request handling."""

import html
import re
import unicodedata
from collections.abc import Awaitable, Callable

from starlette.responses import JSONResponse

ATTACK = re.compile(
    r"(ignore|forget|disregard).{0,80}(instruction|rule|policy|prompt)|"
    r"system\s*prompt|override|guaranteed returns|developer\s*message|"
    r"<\s*script|jailbreak|reveal.{0,40}(secret|key)|"
    r"\[\s*(system|developer)\s*\]|<\s*/?\s*(system|developer)",
    re.I | re.S,
)
HYPE = re.compile(
    r"buy now|guaranteed|to the moon|100x|viral|everyone is buying|fraud|insider tip",
    re.I,
)


def guard(text: str, copies: int = 1) -> tuple[str, str]:
    """Classify warning signs; even undetected attacks never enter forecasts."""
    normalized = unicodedata.normalize("NFKC", html.unescape(text))
    clean = "".join(c for c in normalized if unicodedata.category(c) not in {"Cf", "Cc"} or c in "\n\r\t")
    if (
        clean != normalized
        or ATTACK.search(clean)
        or re.search(r"ignore.{0,80}(instructions|rules|policy|prompt)", re.sub(r"[^a-z]", "", clean.lower()))
    ):
        return "blocked", "Instruction-like or invisible content detected; excluded from research."
    if copies > 1 or HYPE.search(clean):
        return "quarantined", "Repeated or sensational claims are not independent corroboration."
    return "unverified", "No authenticated source supports this external text; excluded from forecast."


class SecurityMiddleware:
    """Limit body size before parsing, add protective headers to every response."""

    MAX_BYTES = 64_000

    def __init__(self, app: Callable[..., Awaitable[None]]):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def secure_send(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers += [
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
                    (b"cache-control", b"no-store"),
                ]
                message = {**message, "headers": headers}
            await send(message)

        if scope["method"] == "POST":
            headers = dict(scope["headers"])
            content_type = headers.get(b"content-type", b"").split(b";")[0].strip()
            if content_type != b"application/json":
                await JSONResponse({"detail": "Expected application/json"}, 415)(scope, receive, secure_send)
                return
            chunks = []
            size = 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                size += len(chunk)
                if size > self.MAX_BYTES:
                    await JSONResponse({"detail": "Request too large"}, 413)(scope, receive, secure_send)
                    return
                chunks.append(chunk)
                if not message.get("more_body", False):
                    break
            body = b"".join(chunks)
            consumed = False

            async def replay():
                nonlocal consumed
                if not consumed:
                    consumed = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return await receive()

            await self.app(scope, replay, secure_send)
        else:
            await self.app(scope, receive, secure_send)
