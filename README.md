# VERITAS AI V3 — Evidence over influence

Round 2 upgrade for PromptWaves. Based on commit 120849b. Educational Indian market research, not advice or a trading system. No real orders or broker connections.

## Quick start (Windows PowerShell)
From the repository root:
```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --port 8000
```
In a separate PowerShell window:
```powershell
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173. API docs: http://127.0.0.1:8000/docs.

## Round 2 capabilities
- Yahoo Finance via yfinance: five-year adjusted daily Indian stock and Nifty histories, 20-session relative-outperformance model. Explicit seeded synthetic demo and no silent fallback on provider failure.
- Eight specialist roles, including three independently scored deterministic positions; counterarguments consume proposal results and Judge discounts weak arguments. No autonomous LLM or generative model is used.
- Official evidence: HTTPS fetch from a bounded operator-configured list of official RBI/NSE/BSE/SEBI HTML document URLs. Redirects disabled, size bounded, exact whitespace-normalized block matching, document and passage SHA-256 fingerprints, extracted block ordinal and retrieval timestamp. No fuzzy claim entailment or automatic fresh-event detection.
- Real event replay: retrieved exact official rate-change passage triggers reconsideration, abstention from unsupported numerical change, and a conservative paper allocation proposal. Historical announcements are not fresh news. Existing quantitative model has no calibrated macro shock coefficient. Hypothetical rate hikes retain the explicitly illustrative V2 sensitivity.
- Fake news and poisoned inputs are quarantined or blocked; neither affects forecasts, risk policy or persistent books. The old operator-reviewed registry is separate and is not authenticated evidence.
- Small PDF inspection: JSON base64, at most 45 KB, eight pages, subprocess timeout; no embedded instructions/links executed, no trust elevation. Only text and metadata extracted, no OCR or complete malware analysis.
- Optional paper book: browser-generated unguessable token, SQLite, separate market/simulation state, server-derived price marks, 10% position cap and 25% sector cap on proposals/rebalance, 8% peak-to-trough drawdown halt permanently moves book to cash. Rebalance only on clean baseline runs, explicit opt-in. No actual price movement in repeated seeded simulation; loss progression tested with controlled price fixtures. Sampled NAV, not continuous marks; no transaction costs or corporate action accounting.
- Responsive interface, debate rounds, exact evidence links, source and PDF controls, portfolio history, dynamic Tamil probability explanation, accessible form labels.

## Source configuration
Default historical RBI circular: https://www.rbi.org.in/scripts/FS_Notification.aspx?Id=12854&Mode=0&fn=2752 (June 6, 2025).
Set VERITAS_OFFICIAL_DOCUMENTS to comma-separated official document URLs (maximum six); blank disables it. Only allowlisted official HTTPS hosts, non-homepage paths, HTML content accepted. Use 'Retrieve official event' and select returned passage. No invented quote is supplied if provider fails. The upstream URL is confirmed by public search, but direct retrieval failed with DNS in this development environment. Test fixture is explicitly fictional. Production host may have different connectivity; confirm before demo. News/sentiment discovery and live filings feeds are NOT implemented; operator may configure specific official HTML filing pages. Publication dates must be interpreted from the source itself.
Market sources: https://finance.yahoo.com/ and https://github.com/ranaroussi/yfinance; daily data may be delayed. Check provider terms before redistribution. No streaming price feed. Forecasting uses scikit-learn logistic regression with a chronological holdout and 20-session embargo, Brier vs naive base rate. Historical model quality is not guaranteed.

## Deployment
Backend: Dockerfile at repository root, Python 3.12, port 8000; or a Python service using pip install -r backend/requirements.txt and uvicorn backend.main:app --host 0.0.0.0 --port $PORT. Configure CORS_ORIGINS to exact frontend HTTPS origins. Set VERITAS_DB to a writable persistent-volume path (e.g. /data/veritas-paper.sqlite3). Do not use ephemeral storage for persistent books. Use one service instance with persistent SQLite or migrate to a shared DB. HTTPS proxy, rate limits, access controls and quotas are required for public production; this is an anonymous hackathon demo, not production-grade security. Do not upload confidential PDFs.
Frontend: Vercel project root frontend, npm run build, output dist; VITE_API_URL must point to backend HTTPS origin. Vercel headers already configured. Public deployment not performed by this patch.
Run the four required Round 2 deliverables: deployment link, repository, screenshots, working video. Cite real vs synthetic inputs and AI disclosure honestly.

## Tests
```sh
python -m ruff check backend tests
python -m ruff format --check backend tests
python -m pytest -q
cd frontend
npm ci
npm run build
npx playwright install chromium
npm test
```
See TEST_REPORT.md and AI_DISCLOSURE.md. Existing CI runs lint/tests/build/browser checks.
