# Value Screener Daily

A mobile-first web app that lists the most undervalued, analyst-recommended, fundamentally strong
stocks in the S&P 500 and S&P MidCap 400. A GitHub Actions job refreshes it every weekday at
5:45 pm New York time and publishes it as a static site on GitHub Pages. You can install it on an
iPhone like an app.

It needs no paid services. Two optional secrets add features: `FMP_API_KEY` (Financial Modeling Prep
data) and `ANTHROPIC_API_KEY` (a short daily market note written by Claude).

> Not investment advice. The screen is built from free third-party data that can be late or wrong.

## How it fits together

```
stock-screener/
  pipeline/            Python 3.12 data pipeline (package "screener") and its tests
    screener/config.py   weights and thresholds: the file to edit when tuning
  data/                pipeline output, committed by CI
    latest.json          today's run (what the app loads)
    runs/YYYY-MM-DD.json one file per run (the last 10 are kept)
    history.json         rolling 90-day score / price / mean-target series per stock
    universe.csv         last good constituent list (used if Wikipedia is down)
  web/                 React + Vite + TypeScript + Tailwind app (PWA)
    sample/              sample data: fictional companies, used until real data exists
value-screener/        the built site, committed by CI and served by GitHub Pages
.github/workflows/value-screener.yml
```

Each run:

1. Downloads the S&P 500 and S&P 400 constituent lists from Wikipedia (ticker, name, GICS sector,
   sub-industry, index).
2. Fetches price, valuation, quality and analyst data for every ticker, four at a time, with
   throttling and three retries. It uses Yahoo Finance via `yfinance`, or Financial Modeling Prep when
   `FMP_API_KEY` is set (falling back to Yahoo for any ticker FMP can't serve).
3. **If more than 50% of tickers fail, it writes nothing and exits with an error.** Yesterday's data
   stays live, the workflow run turns red, and GitHub emails you. The app also shows a warning when
   its data is more than 4 days old.
4. Scores, flags and annotates every stock (see below), then writes the JSON files and builds the site.

## Set up on GitHub

1. **Merge this branch into your default branch.** Scheduled workflows only run from the default
   branch.
2. **Turn on Pages.** In the repository go to *Settings → Pages*. Under *Build and deployment*,
   choose *Deploy from a branch*, then your default branch and the `/ (root)` folder, and save. If
   this repository's existing site is already published this way, there is nothing to change. The
   screener appears at `https://<owner>.github.io/<repo>/value-screener/`.
3. **Allow the workflow to push.** In *Settings → Actions → General → Workflow permissions*, choose
   *Read and write permissions*. The workflow commits the new data and site each day.
4. **Add secrets (optional).** In *Settings → Secrets and variables → Actions → New repository
   secret*:
   - `ANTHROPIC_API_KEY`: adds the AI market note at the top of the page. Get a key at
     console.anthropic.com. Each run makes one short request.
   - `FMP_API_KEY`: switches the data source to Financial Modeling Prep. The free tier (250 calls a
     day) is far too small for ~900 tickers × 8 calls, so this only makes sense on a paid plan.
5. **Run it once.** Open *Actions → Value Screener Daily → Run workflow*. The first run takes about
   20–40 minutes, mostly fetching data from Yahoo. After that it runs by itself every weekday.

### Install on iPhone

Open the site in Safari, tap *Share → Add to Home Screen*. It opens full screen like an app, and the
last data it loaded stays available offline.

### Schedule

GitHub's cron runs in UTC, and New York switches between EST and EDT. The workflow is scheduled at
both 21:45 and 22:45 UTC on weekdays, and its first step keeps only the one that is 5:45 pm in New
York that day. GitHub often starts scheduled jobs a few minutes late. *Run workflow* always runs
straight away.

## Run locally

```bash
# pipeline
cd stock-screener/pipeline
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                         # scoring and end-to-end tests, no network needed
ruff check .
python -m screener.run            # real data into ../data (20–40 min)
python -m screener.run --limit 40 --no-ai   # quick partial run
python -m screener.run --provider fake --universe fake --sample --out /tmp/vsd   # offline sample

# app
cd ../web
npm ci
npm run dev        # http://localhost:5173, uses ../data if present, else the sample data
npm run lint && npm run typecheck
npm run build      # static site in web/dist
USE_SAMPLE=1 npm run dev   # force the sample data
```

Set `FMP_API_KEY` or `ANTHROPIC_API_KEY` in your shell to try those features locally.

## Scoring

All weights and thresholds live in `pipeline/screener/config.py`.

Each metric becomes a **percentile rank within the stock's GICS sector** (0 = worst, 1 = best). If a
sector has fewer than 8 stocks, its stocks are ranked against the whole universe instead. A missing
metric scores 0.35, a mild penalty. Each sub-score is the average of its metrics × 100.

| Sub-score | Weight | Metrics |
|---|---|---|
| Value | 35% | forward P/E, EV/EBITDA, FCF yield, PEG, P/S |
| Quality | 30% | ROE, operating margin, debt/equity (lower is better), revenue growth, EPS growth, next-FY EPS growth, current ratio |
| Analyst | 35% | mean rating (1 = Strong Buy), upside to mean target (capped at 60%), log(1 + number of analysts) |

Negative P/E, EV/EBITDA and PEG mean the company is losing money. These rank behind the most
expensive profitable stock and score 0, so a loss-maker is never rated cheap.

- **Eligible** (gets a rank): 5 or more analysts and a mean target.
- **Top pick**: eligible, at least 15% upside to the mean target, mean rating 2.5 or better.
- **Flags**: Deep value (value ≥ 80), High quality (quality ≥ 80), Strong Buy consensus (mean < 1.5),
  25%+ upside, Extreme upside: verify (≥ 100%), Analysts disagree ((high − low) / mean > 0.8), High
  leverage (D/E > 2, except Financials, Real Estate and Utilities), Value-trap risk (value ≥ 70 and
  EPS down more than 10% y/y).
- **Target trend**: from the analyst upgrade/downgrade history, the latest target from each firm
  published in the last 30, 90 and 365 days is averaged. A recent average more than 3% above or below
  the 1-year average counts as raised or cut.
- **Notes** are built by rules from the stock's own figures. Nothing is looked up or invented.

### Tuning the weights

Edit `WEIGHTS` in `pipeline/screener/config.py` (keep the three summing to 1), for example
`{"value": 0.5, "quality": 0.3, "analyst": 0.2}` for a stricter value tilt. Add or drop metrics in
`VALUE_METRICS`, `QUALITY_METRICS` and `ANALYST_METRICS` (`"low"` means lower is better). The
thresholds for eligibility, top picks and flags sit below the weights. Run `pytest` after a change:
the tests check the behaviours that matter, such as a cheap Strong Buy ranking first. The app reads
weights, eligibility and top-pick thresholds from the data. If you change a flag threshold, also
update the wording in `web/src/components/Methodology.tsx`.

## Data notes

- Yahoo reports debt/equity as a percentage; the pipeline converts it to a ratio (85 → 0.85×).
- Yahoo does not publish ROIC, so it shows "–" unless FMP is the source.
- "EPS growth y/y" from Yahoo is the most recent quarter against the same quarter a year earlier.
- The FMP integration follows FMP's "stable" API, but it could not be tested against the live API
  while this was built. Check the first FMP run's output before relying on it.
