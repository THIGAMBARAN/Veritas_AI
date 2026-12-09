# V3 test report — December 9, 2026
Base: 120849b. The original main branch was not changed or pushed.
- Python: 36 tests passed (28 inherited, 8 new), two dependency deprecation warnings.
- New tests: official URL and exact passage matching through a fictional MockTransport response, altered claim excluded, reference integrity, obfuscated injection, poisoned PDF metadata, malformed PDF rejection, persistent drawdown halt and book separation, attack cannot write book.
- TypeScript and Vite production build passed.
- Actual RBI source request: failed due to DNS resolution; no fake data returned. Official source was found by public search but live fetch remains unverified.
- Browser accessibility tests inherited; run npm test after installing Chromium. No full manual assistive technology certification.
- No deployment or GitHub push.
