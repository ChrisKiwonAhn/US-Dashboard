#!/usr/bin/env python3
"""
U.S. Economic Dashboard - data refresh script.

Downloads 8 indicators as CSV from FRED (Federal Reserve Bank of St. Louis), which
republishes official data from BEA, BLS and the Federal Reserve Board. No API key
needed. Writes:
  data/data.json         - everything the dashboard (index.html) needs
  data/refresh_log.csv   - one row per run (evidence of scheduled refreshes)
  data/verification.csv  - latest observation of each series + links to check it

Standard library only.  Run:  python3 fetch_data.py   (no key needed from a home connection)
"""
import csv
import datetime as dt
import io
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

BASE = os.environ.get("FRED_BASE", "https://fred.stlouisfed.org")
API_BASE = os.environ.get("FRED_API_BASE", "https://api.stlouisfed.org")
API_KEY = os.environ.get("FRED_API_KEY", "").strip()   # free key: https://fredaccount.stlouisfed.org/apikeys
_KEYFILE = Path(__file__).parent / "fred_key.txt"
if not API_KEY and _KEYFILE.exists():
    API_KEY = _KEYFILE.read_text().strip()
OUT = Path(__file__).parent / "data"
START = "2015-01-01"

SERIES = [
    {"id": "gdp", "fred": "A191RL1Q225SBEA", "title": "Real GDP growth",
     "frequency": "Quarterly", "transform": "none", "chart": "bar", "ref_line": 0,
     "units": "% change from previous quarter, seasonally adjusted annual rate",
     "transform_note": "None. BEA publishes it as an annualized q/q growth rate.",
     "source": "U.S. Bureau of Economic Analysis (BEA), National Income and Product Accounts, via FRED",
     "original_url": "https://www.bea.gov/data/gdp/gross-domestic-product",
     "decimals": 1, "suffix": "%", "signed": True},
    {"id": "cpi", "fred": "CPIAUCSL", "title": "CPI inflation (headline)",
     "frequency": "Monthly", "transform": "yoy", "chart": "line", "ref_line": None,
     "units": "% change from same month a year earlier",
     "transform_note": "Computed: 100 x (CPI_t / CPI_t-12 - 1) from the CPI-U all-items index (1982-84=100, SA). Oct 2025 was never published (government shutdown), so Oct 2025 and Oct 2026 y/y are left blank.",
     "source": "U.S. Bureau of Labor Statistics (BLS), Consumer Price Index, via FRED",
     "original_url": "https://www.bls.gov/cpi/",
     "decimals": 1, "suffix": "%", "signed": True},
    {"id": "pce", "fred": "PCEPILFE", "title": "Core PCE inflation",
     "frequency": "Monthly", "transform": "yoy", "chart": "line", "ref_line": 2,
     "units": "% change from same month a year earlier",
     "transform_note": "Computed: 100 x (P_t / P_t-12 - 1) from the PCE price index excluding food and energy (2017=100, SA). Dashed line = Fed's 2% inflation target (defined on PCE).",
     "source": "U.S. Bureau of Economic Analysis (BEA), Personal Income and Outlays, via FRED",
     "original_url": "https://www.bea.gov/data/personal-consumption-expenditures-price-index-excluding-food-and-energy",
     "decimals": 1, "suffix": "%", "signed": True},
    {"id": "unemp", "fred": "UNRATE", "title": "Unemployment rate",
     "frequency": "Monthly", "transform": "none", "chart": "line", "ref_line": None,
     "units": "% of labor force, seasonally adjusted",
     "transform_note": "None.",
     "source": "U.S. Bureau of Labor Statistics (BLS), Current Population Survey, via FRED",
     "original_url": "https://www.bls.gov/news.release/empsit.toc.htm",
     "decimals": 1, "suffix": "%", "signed": False},
    {"id": "payrolls", "fred": "PAYEMS", "title": "Nonfarm payroll growth",
     "frequency": "Monthly", "transform": "diff", "chart": "bar", "ref_line": 0,
     "units": "change from previous month, thousands of jobs, seasonally adjusted",
     "transform_note": "Computed: level_t - level_t-1 from total nonfarm employment (thousands, SA). The 2020 COVID swing (-20.5m, +4.6m) dominates the full-sample scale; use 'Last 5 yrs'.",
     "source": "U.S. Bureau of Labor Statistics (BLS), Current Employment Statistics, via FRED",
     "original_url": "https://www.bls.gov/news.release/empsit.toc.htm",
     "decimals": 0, "suffix": "k", "signed": True},
    {"id": "fedfunds", "fred": "DFF", "title": "Federal funds rate (effective)",
     "frequency": "Daily (7 days a week)", "transform": "none", "chart": "step", "ref_line": None,
     "units": "% per annum",
     "transform_note": "None.",
     "source": "Board of Governors of the Federal Reserve System, H.15 Selected Interest Rates (computed by the NY Fed), via FRED",
     "original_url": "https://www.federalreserve.gov/releases/h15/",
     "decimals": 2, "suffix": "%", "signed": False},
    {"id": "t10", "fred": "DGS10", "title": "10-year Treasury yield",
     "frequency": "Daily (business days)", "transform": "none", "chart": "line", "ref_line": None,
     "units": "% per annum, constant maturity",
     "transform_note": "None.",
     "source": "Board of Governors of the Federal Reserve System, H.15 Selected Interest Rates, via FRED",
     "original_url": "https://www.federalreserve.gov/releases/h15/",
     "decimals": 2, "suffix": "%", "signed": False},
    {"id": "usd", "fred": "DTWEXBGS", "title": "U.S. dollar, broad trade-weighted index",
     "frequency": "Daily (business days)", "transform": "none", "chart": "line", "ref_line": None,
     "units": "Index, Jan 2006 = 100",
     "transform_note": "None (Fed's own base, not rebased). Quotation: value of the USD against a trade-weighted basket of 26 currencies, i.e. foreign currency per dollar. A HIGHER number = STRONGER dollar.",
     "source": "Board of Governors of the Federal Reserve System, H.10 Foreign Exchange Rates, via FRED",
     "original_url": "https://www.federalreserve.gov/releases/h10/current/",
     "decimals": 1, "suffix": "", "signed": False},
]


UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    last = None
    for attempt in range(2):                       # retry transient errors
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            last = e
            try:   # fallback: system curl (handles macOS certificates/proxies)
                out = subprocess.run(["curl", "-fsSL", "--max-time", "20", "-A", UA, url],
                                     capture_output=True, text=True, timeout=30)
                if out.returncode == 0 and out.stdout:
                    return out.stdout
            except Exception:
                pass
            time.sleep(3 * (attempt + 1))
    raise last


def fetch(s):
    if API_KEY:   # official FRED API (works from GitHub Actions)
        url = (f"{API_BASE}/fred/series/observations?series_id={s['fred']}"
               f"&api_key={API_KEY}&file_type=json&observation_start={START}")
        js = json.loads(_get(url))
        if "observations" not in js:
            raise RuntimeError(f"FRED API error: {js.get('error_message', js)}")
        pts = [(o["date"], float(o["value"])) for o in js["observations"] if o["value"] not in ("", ".")]
        if not pts:
            raise RuntimeError("no observations")
        return pts
    # fallback without a key: public CSV download (often blocked from cloud servers)
    text = _get(f"{BASE}/graph/fredgraph.csv?id={s['fred']}&cosd={START}")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) < 2 or rows[0][1] != s["fred"]:
        raise RuntimeError(f"unexpected response: {text[:120]!r}")
    pts = []
    for d, v in rows[1:]:
        if v not in ("", "."):          # FRED marks missing values as blank or "."
            pts.append((d, float(v)))
    if not pts:
        raise RuntimeError("no observations")
    return pts


def shift(date, months):
    y, m = int(date[:4]), int(date[5:7]) + months
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}-01"


def transform(s, raw):
    """Changes are computed by matching dates, so a missing month gives a gap, never a wrong comparison."""
    lookup = dict(raw)
    if s["transform"] == "yoy":
        return [(d, round(100 * (v / lookup[shift(d, -12)] - 1), 2))
                for d, v in raw if shift(d, -12) in lookup]
    if s["transform"] == "diff":
        return [(d, round(v - lookup[shift(d, -1)], 1))
                for d, v in raw if shift(d, -1) in lookup]
    return raw


def label(d, freq):
    if freq == "Quarterly":
        return f"{d[:4]}-Q{(int(d[5:7]) - 1) // 3 + 1}"
    if freq == "Monthly":
        return d[:7]
    return d


def main():
    OUT.mkdir(exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    prev = json.loads((OUT / "data.json").read_text()) if (OUT / "data.json").exists() else {}
    old = {x["id"]: x for x in prev.get("series", [])}

    out_series, ver_rows, errors = [], [], []
    for s in SERIES:
        try:
            raw = fetch(s)
            pts = transform(s, raw)
            rec = dict(s)
            rec.update({
                "stat": s["fred"], "ecos_items": [],   # kept for page compatibility
                "latest_obs": label(pts[-1][0], s["frequency"]),
                "latest_raw_obs": label(raw[-1][0], s["frequency"]),
                "latest_raw_value": raw[-1][1],
                "latest_value": pts[-1][1],
                "points": [[label(d, s["frequency"]), v] for d, v in pts],
                "fred_url": f"https://fred.stlouisfed.org/series/{s['fred']}",
                "status": "ok",
            })
            out_series.append(rec)
            ver_rows.append([s["id"], s["title"], s["fred"], rec["latest_raw_obs"], raw[-1][1],
                             rec["latest_obs"], pts[-1][1], s["units"],
                             rec["fred_url"], s["original_url"]])
            print(f"OK   {s['id']:9s} {s['fred']:16s} {len(raw):5d} obs  latest {raw[-1][0]} = {raw[-1][1]}")
        except Exception as e:   # keep the last good copy if one series fails
            errors.append(f"{s['id']}: {e}")
            print(f"FAIL {s['id']}: {e}", file=sys.stderr)
            if s["id"] in old:
                old[s["id"]]["status"] = f"stale (refresh failed {now:%Y-%m-%d %H:%M} UTC)"
                out_series.append(old[s["id"]])

    status = "success" if not errors else ("failed" if len(errors) == len(SERIES) else "partial")
    payload = {
        "country": "United States",
        "last_attempt_utc": now.isoformat(timespec="seconds"),
        "last_success_utc": now.isoformat(timespec="seconds") if status == "success" else prev.get("last_success_utc"),
        "status": status, "errors": errors, "series": out_series,
    }
    if status != "failed":
        (OUT / "data.json").write_text(json.dumps(payload, indent=1))
        (OUT / "data.js").write_text("window.DASHBOARD_DATA = " + json.dumps(payload) + ";\n")
        with open(OUT / "verification.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "indicator", "fred_series_id", "latest_raw_period", "latest_raw_value",
                        "latest_dashboard_period", "value_shown_on_dashboard", "dashboard_units",
                        "fred_page", "original_source_page"])
            w.writerows(ver_rows)

    log = OUT / "refresh_log.csv"
    new = not log.exists()
    with open(log, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_utc", "run_local", "trigger", "status", "latest_observations", "errors"])
        w.writerow([now.isoformat(timespec="seconds"), now.astimezone().strftime("%Y-%m-%d %H:%M %Z"),
                    os.environ.get("TRIGGER", "manual"), status,
                    "; ".join(f"{x['id']}={x['latest_raw_obs'] if 'latest_raw_obs' in x else x['latest_obs']}" for x in out_series),
                    " | ".join(errors)])
    print(f"Refresh {status} at {now:%Y-%m-%d %H:%M:%S} UTC")
    sys.exit(0 if status != "failed" else 1)


if __name__ == "__main__":
    main()
