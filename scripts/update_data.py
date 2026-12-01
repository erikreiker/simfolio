#!/usr/bin/env python3
"""Download source prices and rebuild data/monthly.json.

Sources
  - Robert Shiller's monthly S&P composite, CPI and long rate (datasets/s-and-p-500 on GitHub)
  - Yahoo Finance daily history: ^GSPC, SPY, VTI, VTSMX, ^NDX, QQQ

Series construction (all values are total-return index levels, net of fund fees)
  SPYSIM  1885-1927 Shiller monthly TR; 1927-1993 daily ^GSPC + Shiller dividend yield;
          both minus SPY's 0.0945% fee. From 1993-01-29: SPY adjusted close.
  VTSIM   S&P 500 construction above with a 0.03% fee until 1992-04-27, then VTSMX
          adjusted close, then VTI adjusted close from 2001-06-15.
  QQQSIM  ^NDX price + assumed 0.5% dividend yield - 0.20% fee from 1985-10-01,
          QQQ adjusted close from 1999-03-10.
  CPI     Shiller monthly CPI.

Output is one value per calendar month (last trading day of the month); the
current, incomplete month is dropped.

Usage: python3 scripts/update_data.py
Standard library only.
"""
import csv, datetime as dt, io, json, os, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data", "monthly.json")
SHILLER_URL = "https://raw.githubusercontent.com/datasets/s-and-p-500/main/data/data.csv"
YAHOO_URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
             "?period1=-1500000000&period2=4000000000&interval=1d&events=div%2Csplit&includeAdjustedClose=true")
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url, name):
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, name)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    with open(path, "wb") as f:
        f.write(data)
    return data


def yahoo(sym, adjusted=True):
    j = json.loads(fetch(YAHOO_URL.format(sym=urllib.parse.quote(sym)), sym.replace("^", "_") + ".json"))
    r = j["chart"]["result"][0]
    ind = r["indicators"]
    vals = ind["adjclose"][0]["adjclose"] if adjusted and "adjclose" in ind else ind["quote"][0]["close"]
    out = {}
    for t, v in zip(r["timestamp"], vals):
        if v is None or v <= 0:
            continue
        out[(dt.datetime(1970, 1, 1) + dt.timedelta(seconds=t)).date()] = v
    return out


def main():
    # Shiller monthly
    shm, last_div = {}, None
    text = fetch(SHILLER_URL, "shiller.csv").decode()
    for row in csv.DictReader(io.StringIO(text)):
        d = dt.date.fromisoformat(row["Date"])
        div = float(row["Dividend"]) if row["Dividend"] else last_div
        last_div = div
        shm[(d.year, d.month)] = dict(
            P=float(row["SP500"]), D=div,
            cpi=float(row["Consumer Price Index"]) if row["Consumer Price Index"] else None)

    gspc = yahoo("^GSPC", adjusted=False)
    spy, qqq, vti, vtsmx = yahoo("SPY"), yahoo("QQQ"), yahoo("VTI"), yahoo("VTSMX")
    ndx = yahoo("^NDX", adjusted=False)

    def eom(y, m):
        return dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)

    gdays = sorted(gspc)
    d0 = gdays[0]
    dates, y, m = [], 1884, 12
    while (y, m) < (d0.year, d0.month):
        dates.append(eom(y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    dates += gdays

    def build(fee, splices):
        vals, v = [1.0], 1.0
        for i in range(1, len(dates)):
            d, pd = dates[i], dates[i - 1]
            days = (d - pd).days
            if d <= d0:
                a, b = shm[(pd.year, pd.month)], shm[(d.year, d.month)]
                r = b["P"] / a["P"] - 1 + (a["D"] / a["P"]) / 12 - fee * days / 365.25
            else:
                src = None
                for sd, ser in splices:
                    if d > sd and pd >= sd and d in ser and pd in ser:
                        src = ser
                if src is not None:
                    r = src[d] / src[pd] - 1
                else:
                    s = shm.get((pd.year, pd.month))
                    dy = s["D"] / s["P"] if s and s["D"] else 0.0
                    r = gspc[d] / gspc[pd] - 1 + dy * days / 365.25 - fee * days / 365.25
            v *= 1 + r
            vals.append(v)
        return vals

    spysim = build(0.000945, [(dt.date(1993, 1, 29), spy)])
    vtsim = build(0.0003, [(dt.date(1992, 4, 27), vtsmx), (dt.date(2001, 6, 15), vti)])

    qqqsim, v, start = [], None, dt.date(1985, 10, 1)
    for i, d in enumerate(dates):
        if d < start:
            qqqsim.append(None)
            continue
        if v is None:
            v = 1.0
            qqqsim.append(v)
            continue
        pd = dates[i - 1]
        days = (d - pd).days
        if d > dt.date(1999, 3, 10) and pd >= dt.date(1999, 3, 10) and d in qqq and pd in qqq:
            r = qqq[d] / qqq[pd] - 1
        elif d in ndx and pd in ndx:
            r = ndx[d] / ndx[pd] - 1 + (0.005 - 0.002) * days / 365.25
        else:
            r = 0
        v *= 1 + r
        qqqsim.append(v)

    # sample month-ends, drop the incomplete current month
    last = {}
    for i, d in enumerate(dates):
        last[(d.year, d.month)] = i
    keys = sorted(last)
    today = dt.date.today()
    if keys[-1] == (today.year, today.month):
        keys = keys[:-1]
    lastcpi = None
    out = {"start": f"{keys[0][0]}-{keys[0][1]:02d}", "SPYSIM": [], "VTSIM": [], "QQQSIM": [], "CPI": []}
    for k in keys:
        i = last[k]
        for name, arr in (("SPYSIM", spysim), ("VTSIM", vtsim), ("QQQSIM", qqqsim)):
            x = arr[i]
            out[name].append(None if x is None else float(f"{x:.7g}"))
        c = shm.get(k, {}).get("cpi") or lastcpi
        lastcpi = c
        out["CPI"].append(round(c, 3))
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"Wrote {OUT}: {len(keys)} months, {out['start']} to {keys[-1][0]}-{keys[-1][1]:02d}")


if __name__ == "__main__":
    main()
