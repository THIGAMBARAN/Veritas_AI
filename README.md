# VERITAS AI — Evidence over influence
PromptWaves 2026 · Signal in the Noise · Round 1 MVP.

## Run locally
Python 3.11+ and Node 20+.
From project root:
```sh
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --port 8000
```
In a second terminal:
```sh
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. API docs: http://localhost:8000/docs.
The explicit Synthetic demo mode requires no API key or internet and never represents actual market data.

## What works
- Eight deterministic specialist agents (Research, Guardian, Bull, Bear, Quant, Judge, Risk Manager, Explainer). These are rule-based software agents rather than an LLM; no hosted AI inference or private API keys.
- Guardian denies forecast influence to **all** arbitrary external text, even if its language looks benign. It flags common injection patterns, formatting controls, sensational language and user-specified duplicate counts. It does not independently authenticate news.
- Logistic regression on 5/20-session relative momentum and volatility, predicting whether stock beats Nifty over the next 20 trading sessions. Chronological held-out Brier score with a 20-session separation between training and validation; final model refits on all matured labels. The synthetic score is not real-world investment performance.
- Evidence ledger includes exact computed inputs, source URL where applicable, retrieval timestamp and SHA-256 text fingerprint. Fingerprints prove integrity of recorded passages, not authenticity of underlying data. Market references are computed summaries, not verified original filing excerpts.
- Paper portfolio uses long-only allocations, 10% stock and 25% sector caps, cash reserve, 25% decline stress test and defensive halving if simulated stress exceeds 8%. Not an execution system or historical drawdown tracker.
- Market Shock Lab accepts arbitrary pasted text. Real rate hike preset is explicitly hypothetical and applies an illustrative 12 percentage-point sensitivity only in simulation. The market-mode forecast never changes on unverified news.
- Plain English and a Tamil risk disclaimer.

## Data and limitations
Synthetic data: seeded NumPy-generated positive price series (750 observations), not NSE prices.
Optional market adapter: Yahoo Finance via yfinance; adjusted daily closes for selected NSE stock and Nifty benchmark (^NSEI), aligned by trading date. https://finance.yahoo.com/ and https://github.com/ranaroussi/yfinance. Data may be delayed, network-dependent, subject to provider terms and unavailable. No automatic synthetic fallback. Verify licensing before any public redistribution. Market mode only allocates the selected stock. A 15-minute cache bucket prevents repeated downloads in that interval.
No live quote stream, verified filings/news retrieval, PDF extraction, LLM deliberation, independent citation entailment, or calibrated real-event shocks in this MVP. These remain work for final round. The guardian's deny-by-default design prioritizes safety over accepting authentic events, and does not claim perfect attack detection. There is no persistent forecast or portfolio history. Research is educational only; no real trading, advice or guaranteed returns.

## Testing
```sh
python -m pytest -q
cd frontend && npm run build
```
Alternatively run the dependency-light test runner with python tests/run_checks.py from project root.
Use fake rumor, poisoned text, repeated hype and rate-hike scenario presets. Notice the forecast stays unchanged for untrusted inputs. Only explicit hypothetical macro scenario adjusts the simulated baseline.

## Deployment
Backend: Render or equivalent Python service, root project, build command pip install -r backend/requirements.txt, start command uvicorn backend.main:app --host 0.0.0.0 --port $PORT. Set CORS_ORIGINS to the exact deployed frontend origin.
Frontend: Vercel or equivalent, root frontend, build npm run build, output dist, environment VITE_API_URL = HTTPS backend base URL (no trailing slash). Redeploy after changes. Verify provider data-use terms before exposing market mode.
Round 1: each member creates their own new non-forked GitHub repository and pushes these files; use repo URL in deployed-link field if not deployed. Round 2 requires deployed link, repository, screenshots and working demo video.

## AI and model disclosure
ChatGPT (OpenAI) generated and tested the source during the hackathon on 9 December 2026. Runtime uses deterministic Python rules and scikit-learn LogisticRegression, not a generative LLM. NumPy generates simulated prices. No API credentials are included.
