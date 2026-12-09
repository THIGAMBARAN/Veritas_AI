"""Opt-in isolated paper books; marks are server-derived, no brokerage."""

import json
import os
import sqlite3
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path

from backend.risk import CAPITAL, DRAWDOWN_LIMIT


def update(book, mode, prices, target, stress=0):
    if not prices or any(not isfinite(v) or v <= 0 for v in prices.values()):
        raise ValueError("Invalid marks")
    path = Path(os.getenv("VERITAS_DB", "veritas-paper.sqlite3"))
    with sqlite3.connect(path, timeout=10) as db:
        db.execute("CREATE TABLE IF NOT EXISTS books (id TEXT, mode TEXT, state TEXT, PRIMARY KEY(id,mode))")
        db.execute("CREATE TABLE IF NOT EXISTS nav (id TEXT, mode TEXT, nav REAL, drawdown REAL, at TEXT)")
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT state FROM books WHERE id=? AND mode=?", (book, mode)).fetchone()
        state = (
            json.loads(row[0]) if row else {"cash": CAPITAL, "units": {}, "peak": CAPITAL, "halted": False}
        )
        if any(s not in prices for s in state["units"]):
            raise ValueError("Missing mark; book unchanged")
        nav = state["cash"] + sum(q * prices[s] for s, q in state["units"].items())
        peak = max(state["peak"], nav)
        drawdown = max(0, 1 - nav / peak)
        halted = state["halted"] or drawdown >= DRAWDOWN_LIMIT
        # Stress evaluation never mutates actual historical marks.
        stress_nav = state["cash"] + sum(q * prices[s] * (1 - stress) for s, q in state["units"].items())
        if halted:
            units = {}
        else:
            units = {
                p["symbol"]: nav * p["weight"] / prices[p["symbol"]]
                for p in target["positions"]
                if p["symbol"] in prices
            }
        cash = nav - sum(q * prices[s] for s, q in units.items())
        state = {"cash": cash, "units": units, "peak": peak, "halted": halted}
        db.execute("INSERT OR REPLACE INTO books VALUES (?,?,?)", (book, mode, json.dumps(state)))
        db.execute(
            "INSERT INTO nav VALUES (?,?,?,?,?)",
            (book, mode, nav, drawdown, datetime.now(timezone.utc).isoformat()),
        )
        history = db.execute(
            "SELECT nav,drawdown,at FROM nav WHERE id=? AND mode=? ORDER BY rowid DESC LIMIT 30", (book, mode)
        ).fetchall()
    return {
        "nav": nav,
        "peak": peak,
        "drawdown": drawdown,
        "halted": halted,
        "cash": cash,
        "stress_nav": stress_nav,
        "history": [{"nav": n, "drawdown": d, "at": at} for n, d, at in reversed(history)],
    }
