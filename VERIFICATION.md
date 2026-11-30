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

## 2. Pipeline test (offline, before deployment)

`fetch_data.py` was run twice against a local mock of FRED's CSV endpoint (recent values equal to the real ones
above; older history synthetic). Both runs succeeded, the dashboard values matched the hand calculations, and the
October 2025 gap was handled correctly. The log:

```
run_utc,status,latest_observations,errors
2026-11-30T17:24:18+00:00,success,gdp=2026-Q3; cpi=2026-10; pce=2026-10; unemp=2026-10; payrolls=2026-10; fedfunds=2026-11-26; t10=2026-11-25; usd=2026-11-20,
2026-11-30T17:24:19+00:00,success,gdp=2026-Q3; cpi=2026-10; pce=2026-10; unemp=2026-10; payrolls=2026-10; fedfunds=2026-11-26; t10=2026-11-25; usd=2026-11-20,
```

The second run produced identical values, which is the expected behaviour when no new data has been released.

## 3. Live refresh on GitHub (screenshots to add)

1. Actions tab → green "Refresh US dashboard data" run → open the log. It shows 8 `OK ...` lines and `Refresh success at ...`.
2. The live dashboard header: **Last successful data refresh** next to the per-chart **latest obs** dates.
3. Next day: `data/refresh_log.csv` with a second row from the scheduled 22:00 UTC run.

_[paste screenshots here]_
