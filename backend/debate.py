"""Independent deterministic scoring policies, explicit cross-examination and synthesis."""


def debate(pred, refs, verified, event):
    bull = {
        "id": "B1",
        "agent": "Bull",
        "claim": "Positive relative momentum supports upside."
        if pred.momentum > 0
        else "Negative momentum weakens the upside case.",
        "score": 1 if pred.momentum > 0 else -1,
        "refs": refs,
    }
    bear = {
        "id": "R1",
        "agent": "Bear",
        "claim": "Elevated relative volatility weakens confidence."
        if pred.volatility > 0.01
        else "Low measured volatility does not eliminate downside.",
        "score": -1 if pred.volatility > 0.01 else 0,
        "refs": refs,
    }
    quant = {
        "id": "Q1",
        "agent": "Quant",
        "claim": "Holdout beats naive baseline."
        if pred.brier < pred.reference_brier
        else "Holdout does not beat naive baseline.",
        "score": 1 if pred.brier < pred.reference_brier else -1,
        "refs": ["MODEL"],
    }
    proposals = [bull, bear, quant]
    rebuttals = [
        {
            "agent": "Bull",
            "target": "R1",
            "text": "Volatility is elevated; concede lower confidence but not necessarily negative direction."
            if bear["score"] < 0
            else "Low volatility does not contradict the momentum signal.",
            "refs": refs,
        },
        {
            "agent": "Bear",
            "target": "B1",
            "text": "Challenge the positive momentum claim: reversals remain possible."
            if bull["score"] > 0
            else "Agree momentum is negative; challenge any inference of guaranteed losses.",
            "refs": refs,
        },
        {
            "agent": "Quant",
            "target": "B1",
            "text": "Holdout failed the naive benchmark; discount the momentum argument."
            if quant["score"] < 0
            else "Holdout beats reference; keep the momentum argument provisional.",
            "refs": ["MODEL"],
        },
    ]
    if verified:
        rebuttals.append(
            {
                "agent": "Quant",
                "target": "Q1",
                "text": "Authenticated text is new evidence, but the price-only model has no calibrated event coefficient.",
                "refs": ["OFFICIAL"],
            }
        )
    score = sum(p["score"] for p in proposals)
    if quant["score"] < 0 and bull["score"] > 0:
        score -= bull["score"]
    return {
        "proposals": proposals,
        "rebuttals": rebuttals,
        "decision": "abstain" if event or score <= 0 else "qualified",
        "summary": (
            "Authenticated event requires reassessment; abstaining from an unsupported numerical adjustment."
            if event
            else f"Judge weighs three independent policies (net score {score}); "
            + (
                "evidence is mixed or weak."
                if score <= 0
                else "directional interpretation is qualified, not a guarantee."
            )
        ),
        "engine": "deterministic independent policies; no LLM calls",
    }
