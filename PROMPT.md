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

(I first chose South Korea using Bank of Korea ECOS data. I switched to the U.S. because FRED needs no API key, which makes the automated refresh simpler to set up.)

## Design decisions made by the agent and accepted
- **Data:** 8 indicators covering growth, inflation (CPI and the Fed's target measure, core PCE), the labor market, policy and long rates, and the dollar.
- **Sources:** data produced by BEA, BLS and the Federal Reserve Board, retrieved from FRED (run by the St. Louis Fed). Each chart links to both the FRED series and the original release.
- **Sample:** Jan 2015 to latest, with buttons for the last 5 and 2 years.
- **Automation:** Python (standard library only) + GitHub Actions cron (daily 22:00 UTC) + GitHub Pages.
- **Refresh vs observation:** the header shows the last successful refresh time (ET and UTC); each chart shows its own latest observation date.
- **Robustness:** growth rates are computed by matching dates, so missing months leave gaps. A failed series keeps its last good copy and is marked "stale".
- **Evidence:** every run appends to `data/refresh_log.csv` and rewrites `data/verification.csv`.
