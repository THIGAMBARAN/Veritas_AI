# VERITAS AI — Evidence over influence
**PromptWaves 2026 · Signal in the Noise · v2.0 accessibility and security upgrade**

VERITAS is an educational Indian-market research desk with separate research, security, bull, bear, quantitative, judge, risk and explanation agents. It is not investment advice or a brokerage.

## Quick start (Windows PowerShell)
From the repository root:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --port 8000
```
Open another terminal:
```powershell
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173. API docs: http://localhost:8000/docs. Python 3.11+ and Node 22 recommended. Synthetic mode is clearly labeled, deterministic and needs no market credentials.

## Architecture
```mermaid
flowchart TD
  UI[Accessible React UI] --> API[Validated FastAPI contracts]
  API --> Guardian[TrustShield]
  API --> Market[Market adapter and cached model]
  Guardian --> Ledger[Evidence ledger]
  Market --> Ledger
  Ledger --> Debate[Eight deterministic agents]
  Debate --> Risk[Paper risk policy]
  Risk --> UI
```
- `backend/models.py`: bounded Pydantic request and response contracts.
- `backend/security.py`: untrusted-text classification, JSON content checks, request body bounds, response headers.
- `backend/market.py`: historical adapter, shared synthetic benchmark, standardized logistic regression, cache.
- `backend/risk.py`: deterministic concentration and stress constraints.
- `backend/sources.py`: optional operator-reviewed exact-passage registry; no user-controlled fetching.
- `frontend/src/`: separated API adapter and typed presentation, accessible forms, results, evidence and portfolio.
- `tests/` and `frontend/tests/`: regression, HTTP integration, browser and accessibility tests.
- `.github/workflows/ci.yml`: lint, unit/API, TypeScript production build and browser checks.

## Handbook alignment
| Requirement | Implementation and limitation |
|---|---|
| Research | Optional historical NSE and Nifty adjusted daily closes via yfinance; explicit synthetic mode. |
| Debate | Eight deterministic specialist roles, including distinct Bull, Bear and Quant views; not LLM deliberation. |
| Forecast | 20-session probability of outperforming Nifty via standardized logistic regression, held-out Brier vs training-frequency reference. |
| Citations | Computed numerical evidence and source URLs, timestamps, evidence identifiers and SHA-256 fingerprints. Optional exact-passage matching against curated official-source registry. Not independent factual entailment or authentication. |
| Manipulation | External feed cannot affect model or risk inputs; injection, control-character, rumor and duplication warnings. |
| Risk | Long-only paper allocations, 10% stock cap, 25% sector cap, cash reserves, 25% stock loss stress and 8% defensive stress threshold. |
| Explainability | English and Tamil disclaimer, keyboard navigation, responsive layout, accessible status and evidence. |
| Market Shock | Arbitrary pasted text; explicit hypothetical 0–200 bps rate hike. Real authenticated shocks are not automatically modeled. |

## Security boundaries and threat model
No real orders, brokerage links, secrets, shell execution, arbitrary URLs, external LLM calls or public source-registry editing. All feed text is untrusted: matching a source does not establish truth, and even undetected attacks are excluded from forecasting. Unicode normalization and HTML entity decoding detect common instruction-like patterns. Unknown request fields, unsupported symbols/modes, overlarge payloads and non-JSON requests are rejected. CORS accepts explicitly configured origins only. API and frontend deployment use protective HTTP headers; proxy-level rate limits, TLS, identity and traffic controls must be configured before public production use. The API is intentionally anonymous in this demo; it is not designed for confidential data.
A caller can still flood the API; cache and body bounds reduce work but are not denial-of-service guarantees. No claim of perfect security.

## Sources and provenance
- Synthetic data: seeded NumPy-generated positive prices (750 observations), common synthetic benchmark, no market source.
- Market adapter: https://finance.yahoo.com/ and https://github.com/ranaroussi/yfinance . Adjusted closes aligned by date. Latest source date is included; data may be delayed, inaccessible or subject to provider terms. No automatic synthetic fallback. Provider terms must be checked before redistribution.
- Optional reviewed source registry: set VERITAS_REVIEWED_SOURCES to an operator-managed local JSON file containing a list of records with publisher, url, published_at, passage. URL host allowlist includes RBI, NSE, BSE and SEBI; operator is responsible for verifying document source and accurately transcribing complete passages. The API returns source_matched only for an exact whitespace-normalized passage, not an invented URL or modified text. This is provenance matching, not automatic truth verification. No example records are shipped as real announcements.
- Model uses 5/20-session relative momentum and volatility. Only matured labels are used; the 20-session embargo excludes overlapping training targets at the validation boundary. Brier score is compared with a reference probability based on training labels. Synthetic performance is not real investment performance. Actual forecasts are not guaranteed or independently calibrated.
- Risk stress is a hypothetical 25% simultaneous drop, not realized drawdown tracking. Market mode allocates selected stock only to avoid unnecessary network calls.
- Hypothetical rate sensitivity is 12 percentage points per 50 bps, not a calibrated event model. It is isolated from external text and available only in simulation mode.

## Accessibility
The interface uses semantic landmarks and heading hierarchy, a keyboard skip link, visible focus, native labels and input constraints, live status and error announcements, descriptive links, Tamil language metadata, responsive reflow, semantic tables and reduced-motion support. Interactive targets are at least 44px high. Automated axe WCAG A/AA checks cover initial, results and mobile screens; manual assistive-technology testing and full WCAG conformance certification remain pending.

## Tests
From root:
```sh
python -m ruff check backend tests
python -m ruff format --check backend tests
python -m pytest -q
```
In frontend, stop existing local servers if ports are occupied:
```sh
npm ci
npm run build
npx playwright install chromium
npm test
```
Browser tests start both servers automatically. They evaluate keyboard navigation, accessibility, mobile layout, backend integration and prompt-injection invariance. CI runs these checks on pushes and pull requests. See TEST_REPORT.md for measured results; do not interpret these tests as proof of 100% security or accessibility conformance.

## Deployment
Backend: Render or equivalent Python service, project root; build command pip install -r backend/requirements.txt; start command uvicorn backend.main:app --host 0.0.0.0 --port $PORT. CORS_ORIGINS must be exact frontend URL(s), comma-separated. Use an HTTPS reverse proxy with request/rate limits.
Frontend: Vercel, root frontend, build npm run build, output dist; VITE_API_URL is HTTPS backend base URL. Security headers are configured in vercel.json; narrow connect-src further to the deployed backend host when known. Verify data licensing before exposing market mode.
Round 1 allows a GitHub URL in the deployed-link field. Round 2 requires deployed link, repository, screenshots and working demo video.

## Remaining limitations
No live streaming quote service, automated financial filing/news retrieval, PDF extraction, generative LLM deliberation, independent claim entailment, real-event calibration, or persistent forecast/portfolio history. Exact source matching is only as trustworthy as the operator-managed registry. The live network integration is not certified. The project must remain paper-only and explicitly distinguish source data from simulations.

## AI and model disclosure
ChatGPT (OpenAI) generated and upgraded the source during PromptWaves on 9 December 2026. Runtime uses deterministic Python rules, scikit-learn StandardScaler + LogisticRegression and NumPy simulation. No hosted generative AI is currently used; no credentials are committed.
