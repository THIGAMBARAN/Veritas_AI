"""Validated API contracts; arbitrary request fields cannot alter policy."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Symbol = Literal["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ITC.NS"]
Mode = Literal["simulation", "market"]


class Shock(BaseModel):
    model_config = ConfigDict(extra="forbid")
    symbol: Symbol = "RELIANCE.NS"
    mode: Mode = "simulation"
    text: str = Field(default="", max_length=12_000)
    scenario: Literal["none", "rate_hike"] = "none"
    copies: int = Field(default=1, ge=1, le=100)
    book: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    rate_bps: int = Field(default=50, ge=0, le=200)


class Evidence(BaseModel):
    id: str
    source: str
    passage: str
    mode: Mode
    url: str | None = None
    sha256: str
    retrieved_at: str
    kind: str
    locator: str | None = None
    document_sha256: str | None = None


class Agent(BaseModel):
    name: str
    position: str
    text: str
    refs: list[str]


class Position(BaseModel):
    symbol: Symbol
    sector: str
    amount: float
    weight: float


class Portfolio(BaseModel):
    capital: float
    cash: float
    positions: list[Position]
    stress_loss: float
    stress_drawdown: float
    drawdown_limit: float
    defensive: bool
    policy: str


class SecurityVerdict(BaseModel):
    status: str
    reason: str


class Analysis(BaseModel):
    symbol: Symbol
    mode: Mode
    at: str
    baseline: float = Field(ge=0, le=1)
    probability: float = Field(ge=0, le=1)
    brier: float = Field(ge=0, le=1)
    reference_brier: float = Field(ge=0, le=1)
    validation_samples: int
    agents: list[Agent]
    evidence: list[Evidence]
    security: SecurityVerdict
    portfolio: Portfolio
    disclaimer: str
    debate: dict
    paper: dict | None = None
    tamil: str
    event: str | None = None
