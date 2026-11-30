"""
U.S. Economic Monitor - Streamlit app.

Data: BEA, BLS and Federal Reserve Board series, retrieved from the official FRED API
(Federal Reserve Bank of St. Louis). Set the secret FRED_API_KEY in Streamlit Cloud
(App settings -> Secrets):   FRED_API_KEY = "your32characterkey"

Refresh schedule: data are cached for REFRESH_HOURS. Whenever the cache is older than
that, the next page view re-downloads every series, so the charts update on a
regular schedule without any manual work. "Refresh now" forces an immediate refresh.
"""
import csv
import datetime as dt
import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import fetch_data as fd

REFRESH_HOURS = 6
LOG = Path(__file__).parent / "refresh_log.csv"
try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = dt.timezone(dt.timedelta(hours=-5))

st.set_page_config(page_title="U.S. Economic Monitor", layout="wide")

# --- API key from Streamlit secrets (or environment) -------------------------
try:
    fd.API_KEY = st.secrets.get("FRED_API_KEY", "") or fd.API_KEY
except Exception:
    pass
fd.API_KEY = (fd.API_KEY or os.environ.get("FRED_API_KEY", "")).strip()


def log_run(status, latest, errors):
    new = not LOG.exists()
    now = dt.datetime.now(dt.timezone.utc)
    with open(LOG, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_utc", "status", "latest_observations", "errors"])
        w.writerow([now.isoformat(timespec="seconds"), status, latest, errors])
    print(f"[refresh] {now:%Y-%m-%d %H:%M:%S} UTC status={status} {latest} {errors}", flush=True)


@st.cache_data(ttl=REFRESH_HOURS * 3600, show_spinner="Downloading the latest data from FRED...")
def load_all():
    """Download and transform every series. Cached for REFRESH_HOURS."""
    out, errors = [], []
    for s in fd.SERIES:
        try:
            raw = fd.fetch(s)
            pts = fd.transform(s, raw)
            out.append({**s,
                        "raw_last_date": raw[-1][0], "raw_last_value": raw[-1][1],
                        "last_date": pts[-1][0], "last_value": pts[-1][1],
                        "latest_obs": fd.label(pts[-1][0], s["frequency"]),
                        "latest_raw_obs": fd.label(raw[-1][0], s["frequency"]),
                        "df": pd.DataFrame(pts, columns=["date", "value"]).assign(
                            date=lambda d: pd.to_datetime(d["date"]))})
            print(f"[refresh] OK {s['fred']} latest {raw[-1][0]} = {raw[-1][1]}", flush=True)
        except Exception as e:
            errors.append(f"{s['id']}: {e}")
            print(f"[refresh] FAIL {s['fred']}: {e}", flush=True)
    status = "success" if not errors else ("failed" if not out else "partial")
    if status == "failed":
        raise RuntimeError("; ".join(errors))      # not cached -> retried on next view
    now = dt.datetime.now(dt.timezone.utc)
    try:
        log_run(status, "; ".join(f"{x['id']}={x['latest_raw_obs']}" for x in out), " | ".join(errors))
    except OSError:
        print("[refresh] could not write refresh_log.csv", flush=True)
    return {"series": out, "errors": errors, "status": status, "refreshed_utc": now}


def fmt_time(t):
    return f"{t.astimezone(ET):%d %b %Y, %H:%M} ET ({t:%d %b %Y, %H:%M} UTC)"


def fmt_val(s, v):
    txt = f"{v:,.{s['decimals']}f}"
    return ("+" + txt if s["signed"] and v > 0 else txt) + s["suffix"]


def chart(s, df):
    base = alt.Chart(df).encode(
        x=alt.X("date:T", title=None),
        tooltip=[alt.Tooltip("date:T", title="Date"),
                 alt.Tooltip("value:Q", title=s["units"], format=f",.{s['decimals']}f")])
    if s["chart"] == "bar":
        mark = base.mark_bar().encode(
            y=alt.Y("value:Q", title=None),
            color=alt.condition(alt.datum.value >= 0, alt.value("#0f4c81"), alt.value("#c8102e")))
    else:
        interp = "step-after" if s["chart"] == "step" else "linear"
        mark = base.mark_line(interpolate=interp, color="#0f4c81", strokeWidth=1.8).encode(
            y=alt.Y("value:Q", title=None, scale=alt.Scale(zero=False)))
    layers = [mark]
    if s["ref_line"] is not None:
        layers.append(alt.Chart(pd.DataFrame({"y": [s["ref_line"]]})).mark_rule(
            color="#98a2b3", strokeDash=[5, 4] if s["ref_line"] else [1, 0]).encode(y="y:Q"))
    return alt.layer(*layers).properties(height=230)


# --- Page -----------------------------------------------------------------------
st.title("U.S. Economic Monitor")
st.markdown("**Question:** Is the U.S. economy achieving a soft landing, with inflation returning to the "
            "Fed's 2% target without a sharp rise in unemployment, and how are interest rates and the "
            "dollar responding?")

if not fd.API_KEY:
    st.error("No FRED API key found. In Streamlit Cloud open **App settings → Secrets** and add:  "
             "`FRED_API_KEY = \"your key\"`. Get a free key at https://fredaccount.stlouisfed.org/apikeys")
    st.stop()

c1, c2 = st.columns([4, 1])
with c2:
    if st.button("🔄 Refresh now"):
        load_all.clear()
try:
    data = load_all()
except Exception as e:
    st.error(f"Data refresh failed: {e}")
    st.stop()

with c1:
    badge = {"success": "🟢 success", "partial": "🟠 partial"}[data["status"]]
    st.markdown(f"**Last successful data refresh:** {fmt_time(data['refreshed_utc'])} · {badge}  \n"
                f"**Refresh schedule:** automatic. Data are re-downloaded from FRED whenever they are more "
                f"than {REFRESH_HOURS} hours old (next refresh due after "
                f"{fmt_time(data['refreshed_utc'] + dt.timedelta(hours=REFRESH_HOURS))}).  \n"
                "*Latest observation dates differ by indicator and are shown on each chart. A refresh can "
                "succeed without changing any value if no new data have been released.*")
if data["errors"]:
    st.warning("Some series failed to refresh: " + "; ".join(data["errors"]))

span = st.radio("Sample", ["2015–now", "Last 5 years", "Last 2 years"], horizontal=True)
years = {"2015–now": None, "Last 5 years": 5, "Last 2 years": 2}[span]

cols = st.columns(2)
for i, s in enumerate(data["series"]):
    df = s["df"]
    if years:
        df = df[df["date"] >= df["date"].max() - pd.DateOffset(years=years)]
    with cols[i % 2]:
        with st.container(border=True):
            st.metric(s["title"], fmt_val(s, s["last_value"]), help=s["units"])
            st.caption(f"Latest observation: **{s['latest_obs']}** · {s['units']}")
            st.altair_chart(chart(s, df), use_container_width=True)
            st.caption(
                f"**Units:** {s['units']}  \n"
                f"**Frequency:** {s['frequency']}  \n"
                f"**Latest obs.:** {s['latest_obs']}  \n"
                f"**Source:** {s['source']}. FRED series [{s['fred']}](https://fred.stlouisfed.org/series/{s['fred']}); "
                f"[original release]({s['original_url']})  \n"
                f"**Transformation:** {s['transform_note']}  \n"
                f"**Sample:** {fd.label(s['df']['date'].min().strftime('%Y-%m-%d'), s['frequency'])} to {s['latest_obs']}")

st.divider()
st.subheader("Verification: latest raw observation of each series")
st.dataframe(pd.DataFrame([{
    "Indicator": s["title"], "FRED ID": s["fred"], "Latest raw period": s["latest_raw_obs"],
    "Raw value (FRED)": s["raw_last_value"], "Dashboard period": s["latest_obs"],
    "Dashboard value": s["last_value"], "Original source": s["original_url"]} for s in data["series"]]),
    hide_index=True, use_container_width=True)

st.subheader("Refresh log")
if LOG.exists():
    st.dataframe(pd.read_csv(LOG).iloc[::-1], hide_index=True, use_container_width=True)
    st.caption("Each row is one successful download from FRED. The same lines appear in the app's "
               "server logs (Manage app → logs) as `[refresh] ...`.")

st.caption("Data produced by the U.S. Bureau of Economic Analysis, the Bureau of Labor Statistics and the Federal "
           "Reserve Board, retrieved from the FRED API (Federal Reserve Bank of St. Louis). Growth rates are "
           "computed by matching dates, so missing source months (e.g. Oct 2025 CPI, not published during the "
           "government shutdown) show as gaps.")
