# Verification report
- Eight backend assertions passed using tests/run_checks.py.
- FastAPI health endpoint responded successfully.
- POST /api/analyze returned eight agents and blocked injected text; baseline and updated probability matched (0.42434216933575086).
- npm install succeeded; TypeScript type check and Vite production build passed.
- Browser end-to-end verification was attempted but Chromium executable was missing. UI interaction is not certified.
- Real market network retrieval is not certified. Synthetic results are not evidence of real market performance.
