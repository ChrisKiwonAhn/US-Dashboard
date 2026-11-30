# Prompt used to produce the dashboard

**Tool:** Claude (Anthropic) as an AI coding agent, 30 Nov 2026.

## Prompt 1
> Choose one country whose economy you would like to monitor. Use ChatGPT Codex, Claude Code, or another AI coding
> agent to build a dashboard that helps answer your question and updates automatically as new data become available.
>
> 1. Select and present your data. Choose 4–8 relevant indicators that will help you visualize the country's
>    performance. Use reliable primary sources, such as central banks, national statistical agencies, or international
>    organizations. Avoid secondary sources such as social media. For each chart, report the units, data frequency,
>    source, and latest observation date. Specify exchange rate quotation conventions and explain any transformations,
>    such as growth rates or rebasing an index. Choose a sample period that provides enough context to interpret
>    recent developments.
>
> 2. Automate and verify the refresh. Configure the dashboard to retrieve data and update its charts on a regular
>    schedule. Display the date and time of the last successful refresh separately from the latest observation date.
>    Check at least one observation from each series against its original source. Demonstrate a successful refresh
>    using a screenshot or log. A successful refresh need not produce different values if the source has released
>    no new data.

## Prompt 2
> 3. Submit your work: your dashboard, your prompt, and evidence of verification (document your data checks and
>    successful refresh).

## Prompt 3
> Ok maybe easier if we use the USA? Guide me step by step.

## Prompt 4
> Can't I just make one for me to download and run on my Mac? Why do I need to do this on GitHub?

(I first chose South Korea using Bank of Korea ECOS data. I switched to the U.S. because FRED's documentation and signup are in English. The first live run timed out because FRED's no-key CSV download blocks cloud servers, so the agent switched the script to the official FRED API, with a free key stored as a GitHub secret.)

## Prompt 5
> Oh I need to upload it on Streamlit.

## Design decisions made by the agent and accepted
- **Data:** 8 indicators covering growth, inflation (CPI and the Fed's target measure, core PCE), the labor market, policy and long rates, and the dollar.
- **Sources:** data produced by BEA, BLS and the Federal Reserve Board, retrieved from FRED (run by the St. Louis Fed). Each chart links to both the FRED series and the original release.
- **Sample:** Jan 2015 to latest, with buttons for the last 5 and 2 years.
- **Hosting and automation:** a Streamlit app on Streamlit Community Cloud, deployed from GitHub. It uses the official FRED API, with a free key stored in Streamlit's secrets. Data are cached for 6 hours, and any page view after that triggers a fresh download, so the charts update on a regular schedule. A 'Refresh now' button forces an immediate refresh. Earlier attempts (a GitHub Actions cron and a local Mac schedule) failed because FRED's no-key CSV download blocks scripts.
- **Refresh vs observation:** the header shows the last successful refresh time (ET and UTC); each chart shows its own latest observation date.
- **Robustness:** growth rates are computed by matching dates, so missing months leave gaps. A failed series keeps its last good copy and is marked "stale".
- **Evidence:** the app shows a verification table and a refresh log, and prints `[refresh]` lines to the Streamlit server logs.
