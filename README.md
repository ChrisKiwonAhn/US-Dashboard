# U.S. Economic Monitor

A self-updating dashboard of 8 U.S. macro indicators. Data are produced by official agencies (BEA, BLS,
Federal Reserve Board) and downloaded from FRED (Federal Reserve Bank of St. Louis). GitHub Actions refreshes the data every
day, and GitHub Pages serves the page. **No API key is needed.**

**Question:** Is the U.S. economy achieving a soft landing, with inflation returning to the Fed's 2% target
without a sharp rise in unemployment, and how are interest rates and the dollar responding?

## Indicators (sample: Jan 2015 to latest)

| # | Indicator | FRED ID | Producer | Frequency | Units shown | Transformation |
|---|---|---|---|---|---|---|
| 1 | Real GDP growth | A191RL1Q225SBEA | BEA | Quarterly | % q/q, SAAR | none |
| 2 | CPI inflation | CPIAUCSL | BLS | Monthly | % y/y | 100×(Iₜ/Iₜ₋₁₂−1), index 1982-84=100 |
| 3 | Core PCE inflation | PCEPILFE | BEA | Monthly | % y/y | 100×(Pₜ/Pₜ₋₁₂−1), index 2017=100 |
| 4 | Unemployment rate | UNRATE | BLS | Monthly | %, SA | none |
| 5 | Payroll growth | PAYEMS | BLS | Monthly | change, thousands of jobs | levelₜ − levelₜ₋₁ |
| 6 | Fed funds rate (effective) | DFF | Fed Board H.15 | Daily | % p.a. | none |
| 7 | 10-yr Treasury yield | DGS10 | Fed Board H.15 | Daily | % p.a. | none |
| 8 | Broad dollar index | DTWEXBGS | Fed Board H.10 | Daily | index Jan 2006=100; **higher = stronger USD** | none |

Changes are computed by matching dates. October 2025 CPI was never published (government shutdown), so CPI y/y
has gaps at Oct 2025 and Oct 2026 instead of wrong values.

## Files
- `fetch_data.py`: downloads, transforms, and writes `data/data.json`, `data/refresh_log.csv` and `data/verification.csv`
- `index.html`: the dashboard (no external libraries)
- `.github/workflows/refresh.yml`: the schedule (daily, 22:00 UTC / 5 pm ET, plus a manual "Run workflow" button)
- `PROMPT.md`, `VERIFICATION.md`: submission documents

Run locally: `python fetch_data.py && python -m http.server`, then open http://localhost:8000
