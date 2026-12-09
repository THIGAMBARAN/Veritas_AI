"""VERITAS API: trusted numerical inputs, deterministic agent debate, and audit trail."""

import hashlib
import logging
import os
import sqlite3
import time
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from backend.debate import debate
from backend.documents import inspect
from backend.market import COMPANIES, research
from backend.models import Analysis, Shock
from backend.paper import update
from backend.risk import risk
from backend.security import SecurityMiddleware, guard
from backend.sources import match_reviewed
from backend.verification import available_passages, event_kind, verify

logger = logging.getLogger(__name__)
app = FastAPI(title="VERITAS AI", version="3.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip() and origin.strip() != "*"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.add_middleware(SecurityMiddleware)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def evidence(evidence_id, source, passage, mode, url=None, kind="computed"):
    return dict(
        id=evidence_id,
        source=source,
        passage=passage,
        mode=mode,
        url=url,
        sha256=hashlib.sha256(passage.encode()).hexdigest(),
        retrieved_at=now(),
        kind=kind,
    )


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "engine": "deterministic agents + standardized logistic regression",
        "companies": COMPANIES,
    }


class PDFRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: str = Field(max_length=60000)


@app.post("/api/documents/analyze")
def analyze_pdf(q: PDFRequest):
    try:
        return inspect(q.data)
    except ValueError:
        raise HTTPException(422, "PDF rejected or extraction timed out.") from None


@app.get("/api/official-passages")
def official_passages():
    return {"passages": available_passages(int(time.time() // 900))}


@app.post("/api/analyze", response_model=Analysis)
def analyze(q: Shock):
    bucket = int(time.time() // 900) if q.mode == "market" else 0
    try:
        data, pred = research(q.symbol, q.mode, bucket)
    except Exception:
        logger.exception("Research data unavailable; mode=%s symbol=%s", q.mode, q.symbol)
        raise HTTPException(503, "Market data unavailable. Choose simulation explicitly or retry.") from None

    ev = [
        evidence(
            "E1",
            data.source,
            f"{q.symbol}, through {data.as_of}; adjusted close {data.stock[-1]:.4f}; "
            f"aligned observations {len(data.stock)}; 20-session relative log return "
            f"{pred.momentum:.6f}; daily relative volatility {pred.volatility:.6f}.",
            q.mode,
            data.url,
        )
    ]
    if q.mode == "market":
        ev.append(
            evidence(
                "E2",
                "Yahoo Finance Nifty 50 history",
                f"Benchmark adjusted close {data.benchmark[-1]:.4f} through {data.as_of}.",
                q.mode,
                "https://finance.yahoo.com/quote/%5ENSEI/history/",
            )
        )
    ev.append(
        evidence(
            "MODEL",
            "VERITAS model evaluation",
            f"Baseline {pred.probability:.8f}; holdout Brier {pred.brier:.8f}; "
            f"naive training-frequency Brier {pred.reference_brier:.8f}; "
            f"{pred.validation_samples} validation labels; 20-session embargo.",
            q.mode,
            kind="model",
        )
    )
    status, reason = guard(q.text, q.copies) if q.text else ("none", "No external claim submitted.")
    reviewed = match_reviewed(q.text) if q.text and q.copies == 1 else None
    if reviewed and status != "blocked":
        status = "source_matched"
        reason = (
            "Exact match in operator-reviewed source registry. This is passage provenance, "
            "not independent truth verification; the price-only model does not ingest the text."
        )
        ev.append(
            evidence(
                "REVIEWED",
                reviewed.publisher,
                f"Published {reviewed.published_at}: {reviewed.passage}",
                q.mode,
                reviewed.url,
                kind="operator_reviewed",
            )
        )
    official = verify(q.text, q.copies, int(time.time() // 900)) if q.text else None
    event = None
    if official:
        event = event_kind(official["passage"])
        status = "authenticated_passage"
        reason = "Exact paragraph retrieved from configured official HTTPS document; historical replay/context, not proof of a fresh event or causal impact."
        record = evidence(
            "OFFICIAL", "Official publisher", official["passage"], q.mode, official["url"], "official_passage"
        )
        record.update({k: official[k] for k in ("locator", "document_sha256", "retrieved_at")})
        ev.append(record)
    updated = pred.probability
    shock = 0
    # External text is NEVER trusted and cannot affect either model or risk policy.
    if q.scenario == "rate_hike" and q.mode == "simulation" and not q.text.strip():
        shock = int(q.rate_bps > 0)
        delta = 0.12 * q.rate_bps / 50
        updated = max(0, updated - delta)
        ev.append(
            evidence(
                "SHOCK",
                "Explicit hypothetical rate shock",
                f"Assumed +{q.rate_bps} bps; illustrative sensitivity "
                f"−{delta * 100:.1f} percentage points, not a calibrated event model.",
                q.mode,
                kind="hypothesis",
            )
        )
        status, reason = "scenario", "User-selected hypothetical scenario, not verified news."
    elif q.scenario != "none":
        reason += " Scenario not applied: choose simulation with an empty external feed."

    probabilities = {q.symbol: updated}
    prices = {q.symbol: float(data.stock[-1])}
    if q.mode == "simulation" or q.book:
        for symbol in COMPANIES:
            if symbol == q.symbol:
                continue
            try:
                other_data, other = research(symbol, q.mode, bucket)
            except Exception:
                raise HTTPException(503, "Portfolio market marks unavailable; no paper update.") from None
            prices[symbol] = float(other_data.stock[-1])
            probabilities[symbol] = other.probability
            ev.append(
                evidence(
                    f"PORT-{symbol}",
                    "VERITAS portfolio model",
                    f"{symbol}: probability {other.probability:.8f}.",
                    q.mode,
                    kind="model",
                )
            )
    portfolio = risk(probabilities, shock or int(event is not None))
    paper = None
    if q.book:
        # Untrusted feeds may not trigger a paper rebalance.
        if not q.text and q.scenario == "none":
            try:
                paper = update(q.book, q.mode, prices, portfolio, stress=0.25 if shock else 0)
            except (ValueError, OSError, sqlite3.Error):
                raise HTTPException(409, "Paper book could not be updated.") from None
    ev.append(
        evidence("POLICY", "VERITAS deterministic risk policy", portfolio["policy"], q.mode, kind="policy")
    )
    research_refs = [e["id"] for e in ev if e["id"] in {"E1", "E2"}]
    discussion = debate(pred, research_refs, bool(official), event)
    judge_refs = research_refs + ["MODEL"] + (["SHOCK"] if shock else [])
    if official:
        judge_refs.append("OFFICIAL")
    trend = "positive" if pred.momentum > 0 else "non-positive"
    agents = [
        dict(name="Research", position="Evidence", text=ev[0]["passage"], refs=research_refs),
        dict(
            name="Guardian",
            position=status,
            text=reason,
            refs=["OFFICIAL"] if official else ["REVIEWED"] if reviewed else [],
        ),
        dict(
            name="Bull",
            position="Upside",
            text=(
                f"Relative momentum {pred.momentum:.2%} is {trend}. "
                "A recovery or continuation is possible; the evidence does not guarantee gains."
            ),
            refs=research_refs,
        ),
        dict(
            name="Bear",
            position="Downside",
            text=(
                f"Daily relative volatility is {pred.volatility:.2%}. "
                "Even positive momentum can reverse, and the model may not generalize."
            ),
            refs=research_refs,
        ),
        dict(
            name="Quant",
            position="Model",
            text=(
                f"Baseline {pred.probability:.1%}; holdout Brier {pred.brier:.4f} "
                f"versus reference {pred.reference_brier:.4f}."
            ),
            refs=["MODEL"],
        ),
        dict(
            name="Judge",
            position="Thesis",
            text=(
                f"Estimated chance of outperforming Nifty over 20 sessions: {updated:.1%}. "
                + discussion["summary"]
            ),
            refs=judge_refs,
        ),
        dict(name="Risk Manager", position="Policy", text=portfolio["policy"], refs=["POLICY"]),
        dict(
            name="Explainer",
            position="Plain language",
            text=("An uncertain educational estimate, not advice. Paper money only."),
            refs=judge_refs,
        ),
    ]
    return dict(
        symbol=q.symbol,
        mode=q.mode,
        at=now(),
        baseline=pred.probability,
        probability=updated,
        brier=pred.brier,
        reference_brier=pred.reference_brier,
        validation_samples=pred.validation_samples,
        agents=agents,
        evidence=ev,
        security=dict(status=status, reason=reason),
        portfolio=portfolio,
        debate=discussion,
        paper=paper,
        event=event,
        tamil=f"நிஃப்டியை விட சிறப்பாக செயல்படும் மதிப்பிடப்பட்ட வாய்ப்பு {updated:.1%}. இது உறுதியான லாபம் அல்ல. ஆதாரம் போதவில்லை என்றால் கணிப்பை மாற்றுவதில்லை. காகிதப் பணம் மட்டுமே.",
        disclaimer="Educational paper simulation only. No investment advice or guaranteed returns.",
    )
