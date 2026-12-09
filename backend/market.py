"""Historical data and leakage-aware forecasting, with bounded caching."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

COMPANIES = {
    "RELIANCE.NS": ("Reliance", "Energy"),
    "TCS.NS": ("TCS", "Technology"),
    "INFY.NS": ("Infosys", "Technology"),
    "HDFCBANK.NS": ("HDFC Bank", "Banking"),
    "ITC.NS": ("ITC", "Consumer"),
}
HORIZON = 20


@dataclass(frozen=True)
class MarketData:
    stock: np.ndarray
    benchmark: np.ndarray
    source: str
    url: str | None
    as_of: str


@dataclass(frozen=True)
class Prediction:
    probability: float
    brier: float
    reference_brier: float
    validation_samples: int
    momentum: float
    volatility: float


@lru_cache(maxsize=16)
def market(symbol: str, mode: str, bucket: int = 0) -> MarketData:
    """Cache synthetic data indefinitely within LRU; market data by 15-minute bucket."""
    if symbol not in COMPANIES:
        raise ValueError("Unsupported symbol")
    if mode == "simulation":
        bench_rng = np.random.default_rng(17)
        stock_rng = np.random.default_rng(sum(map(ord, symbol)))
        benchmark = np.exp(np.cumsum(bench_rng.normal(0.0004, 0.009, 750))) * 100
        stock = np.exp(np.cumsum(stock_rng.normal(0.0006, 0.014, 750))) * 100
        return MarketData(stock, benchmark, "Seeded synthetic price series", None, "Synthetic session 750")
    if mode != "market":
        raise ValueError("Unsupported mode")

    import pandas as pd
    import yfinance as yf

    def close(ticker: str):
        frame = yf.download(ticker, period="5y", auto_adjust=True, progress=False, threads=False, timeout=12)
        if frame.empty:
            raise ValueError("No market history")
        return (
            frame["Close"].squeeze("columns") if isinstance(frame["Close"], pd.DataFrame) else frame["Close"]
        )

    aligned = pd.concat([close(symbol), close("^NSEI")], axis=1).dropna().sort_index()
    if len(aligned) < 250:
        raise ValueError("Insufficient aligned historical observations")
    return MarketData(
        aligned.iloc[:, 0].to_numpy(),
        aligned.iloc[:, 1].to_numpy(),
        "Yahoo Finance adjusted daily closes (may be delayed)",
        f"https://finance.yahoo.com/quote/{symbol}/history/",
        str(aligned.index[-1].date()),
    )


def forecast(stock: np.ndarray, benchmark: np.ndarray) -> Prediction:
    """Train on matured labels; embargo overlapping 20-day targets at split."""
    if (
        stock.ndim != 1
        or benchmark.ndim != 1
        or len(stock) != len(benchmark)
        or len(stock) < 250
        or not np.isfinite(stock).all()
        or not np.isfinite(benchmark).all()
        or (stock <= 0).any()
        or (benchmark <= 0).any()
    ):
        raise ValueError("Invalid price history")
    relative = np.log(stock / benchmark)
    features = np.array(
        [
            [
                relative[i] - relative[i - 5],
                relative[i] - relative[i - 20],
                np.std(np.diff(relative[i - 20 : i + 1])),
            ]
            for i in range(HORIZON, len(relative))
        ]
    )
    labels = (relative[2 * HORIZON :] > relative[HORIZON:-HORIZON]).astype(int)
    matured = features[:-HORIZON]
    cut = int(len(labels) * 0.75)
    training_end = cut - HORIZON
    train_labels = labels[:training_end]
    if len(np.unique(train_labels)) < 2:
        raise ValueError("Insufficient class diversity")
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500, C=1))
    model.fit(matured[:training_end], train_labels)
    validation = labels[cut:]
    probabilities = model.predict_proba(matured[cut:])[:, 1]
    brier = brier_score_loss(validation, probabilities)
    reference = brier_score_loss(validation, np.full(len(validation), train_labels.mean()))
    model.fit(matured, labels)
    return Prediction(
        float(model.predict_proba(features[-1:])[0, 1]),
        float(brier),
        float(reference),
        len(validation),
        float(features[-1, 1]),
        float(features[-1, 2]),
    )


@lru_cache(maxsize=32)
def research(symbol: str, mode: Literal["simulation", "market"], bucket: int = 0):
    data = market(symbol, mode, bucket)
    return data, forecast(data.stock, data.benchmark)
