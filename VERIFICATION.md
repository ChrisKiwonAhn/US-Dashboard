# Evidence of verification

## 1. Data checks: one observation per series

Values were read directly from FRED's CSV downloads on **30 Nov 2026**. To complete the check, open the
"original release" link for each row and confirm the same number on the BEA, BLS or Fed page.

| Indicator | Period | Raw value (FRED) | Shown on dashboard | Original source to check |
|---|---|---|---|---|
| Real GDP growth | 2026 Q3 | 4.3 | +4.3% (SAAR) | BEA GDP release: https://www.bea.gov/data/gdp/gross-domestic-product |
| CPI (index) | 2026-09 / 2025-09 | 336.298 / 324.245 | **+3.7% y/y** (latest y/y is Sep 2026, see note) | BLS CPI: https://www.bls.gov/cpi/ |
| Core PCE (index) | 2026-10 / 2025-10 | 131.312 / 127.165 | **+3.3% y/y** | BEA PCE: https://www.bea.gov/data/personal-consumption-expenditures-price-index-excluding-food-and-energy |
| Unemployment rate | 2026-10 | 4.1 | 4.1% | BLS Employment Situation: https://www.bls.gov/news.release/empsit.toc.htm |
| Nonfarm payrolls | 2026-10 / 2026-09 | 159,293 / 159,128 (thous.) | **+165k** | BLS Employment Situation (same link) |
| Effective fed funds | 2026-11-26 | 3.88 | 3.88% | Fed H.15: https://www.federalreserve.gov/releases/h15/ |
| 10-yr Treasury | 2026-11-25 | 4.85 | 4.85% | Fed H.15 (same link) |
| Broad dollar index | 2026-11-20 | 123.5978 | 123.6 | Fed H.10: https://www.federalreserve.gov/releases/h10/current/ |

**Transformation checks (by hand):**
- CPI: 100 × (336.298 / 324.245 − 1) = 3.72%
- Core PCE: 100 × (131.312 / 127.165 − 1) = 3.26%
- Payrolls: 159,293 − 159,128 = +165 thousand

**Note on CPI:** FRED shows a blank for October 2025, because BLS did not publish that month during the government
shutdown. The script matches dates, so October 2026 y/y is left blank instead of being compared with the wrong month.
The latest CPI y/y shown is therefore September 2026, even though the latest index value is October 2026 (337.476).

After the first live refresh, `data/verification.csv` lists the same fields for every series, and it is regenerated on
every run.

## 2. Pipeline tests and failures along the way

- Before deployment, the download and transformation code was tested against a local mock of the FRED API. The mock used the real recent values above and synthetic older history. The results matched the hand calculations, and the October 2025 gap was handled correctly.
- **Failed attempt 1:** a GitHub Actions cron using FRED's no-key CSV download. All requests timed out (`The read operation timed out`).
- **Failed attempt 2:** the same download from my Mac also timed out (`[Errno 60] Operation timed out`).
- **Fix:** the official FRED API with a free key, which is designed for programs.

## 3. Successful refresh on Streamlit (screenshots to add)

1. The deployed app header: **Last successful data refresh** (ET/UTC) next to each chart's **Latest observation** date.
2. The **Refresh log** table at the bottom of the app, after pressing 🔄 *Refresh now* at least once. A new row with
   identical values shows a successful refresh with no new data released.
3. Optional: Streamlit's *Manage app → logs* panel, showing the `[refresh] OK ...` lines for all 8 series.
4. Optional: compare the app's **Verification** table with the table in section 1 and with the original-source pages.

_[paste screenshots here]_
