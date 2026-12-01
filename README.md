# SimFolio Savings Planner

Shows how often a saving plan would have reached a target value if it had been invested in one of three simulated funds:

| Fund | Tracks | History |
|---|---|---|
| SPYSIM | S&P 500 (SPY) | 1885 onward |
| VTSIM | US total stock market (VTI) | 1885 onward (S&P 500 before 1992) |
| QQQSIM | Nasdaq-100 (QQQ) | Oct 1985 onward |

You enter:

- a starting amount
- a saving schedule made of phases (for example, $500 a month for 2 years, then $1,000 a month for 13 years)
- a target value

The page runs the plan from every month in history where it fits. For each fund it reports the percent of start dates that ended above and below the target. It also charts ending values, their distribution, and the balance over the life of the plan. Results can be shown in real (inflation-adjusted) or nominal dollars.

## Use it

Open `index.html` in any browser. It's a single self-contained file, with the data and the chart library built in, so it works offline.

To host it, turn on GitHub Pages for this repository (Settings → Pages → Deploy from branch → `main`, folder `/`).

## Refresh the data

```sh
python3 scripts/update_data.py   # downloads Shiller + Yahoo Finance history, writes data/monthly.json
python3 scripts/build_page.py    # rebuilds index.html from src/planner.html
```

Both scripts use only the Python standard library. Raw downloads go to `data/raw/`, which is not committed.

## Data notes

- All three funds are net of fund fees and assume dividends are reinvested. Taxes are ignored.
- **SPYSIM:** Shiller monthly data before 1928, then daily S&P 500 closes plus dividends, then SPY from 1993. SPY's 0.0945% fee is taken out before SPY existed.
- **VTSIM:** the S&P 500 series above, with a 0.03% fee, until April 1992. Then VTSMX, then VTI from 2001.
- **QQQSIM:** the Nasdaq-100 index plus an assumed 0.5% dividend yield, minus a 0.20% fee, until QQQ launched in March 1999. After that, QQQ.
- Inflation uses Shiller's monthly CPI.
- Values are month-end. Deposits go in at the start of each month or year of a phase.

This is a research tool, not investment advice.

## Layout

```
index.html            built page (open this)
src/planner.html      page source; __DATA__ is replaced at build time
data/monthly.json     month-end fund values and CPI
scripts/              data download and page build
vendor/chart.umd.js   Chart.js 4.4.1 (MIT)
```
