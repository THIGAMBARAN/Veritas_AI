"""VERITAS API: trusted numerical inputs, deterministic agent debate, and audit trail."""

import hashlib
import logging
import os
import time
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.market import COMPANIES, research
from backend.models import Analysis, Shock
from backend.risk import risk
from backend.security import SecurityMiddleware, guard
from backend.sources import match_reviewed

logger = logging.getLogger(__name__)
app = FastAPI(title="VERITAS AI", version="2.0.0")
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
    if q.mode == "simulation":
        for symbol in COMPANIES:
            if symbol == q.symbol:
                continue
            _, other = research(symbol, q.mode)
            probabilities[symbol] = other.probability
            ev.append(
                evidence(
                    f"PORT-{symbol}",
                    "VERITAS synthetic portfolio model",
                    f"{symbol}: probability {other.probability:.8f}.",
                    q.mode,
                    kind="model",
                )
            )
    portfolio = risk(probabilities, shock)
    ev.append(
        evidence("POLICY", "VERITAS deterministic risk policy", portfolio["policy"], q.mode, kind="policy")
    )
    research_refs = [e["id"] for e in ev if e["id"] in {"E1", "E2"}]
    judge_refs = research_refs + ["MODEL"] + (["SHOCK"] if shock else [])
    trend = "positive" if pred.momentum > 0 else "non-positive"
    agents = [
        dict(name="Research", position="Evidence", text=ev[0]["passage"], refs=research_refs),
        dict(name="Guardian", position=status, text=reason, refs=["REVIEWED"] if reviewed else []),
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
                "Unauthorized feed text cannot change model inputs."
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
        disclaimer="Educational paper simulation only. No investment advice or guaranteed returns.",
    )
