"""Build a static copy of the market dashboard for the public site.

The Streamlit dashboard needs a Python server, so it can only be hosted where a
process runs. This script renders the same panel from the same underlying data
into a single self-contained HTML file, which the GitHub Pages workflow can
publish. Charts stay interactive because plotly exports to JS.

Usage::

    python scripts/build_dashboard.py            # writes site/dashboard.html
    python scripts/build_dashboard.py --out x.html
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

TICKERS = {
    "spy": "SPY",
    "vix": "^VIX",
    "vix3m": "^VIX3M",
    "hyg": "HYG",
    "ief": "IEF",
}
SECTORS = ["XLK", "XLF", "XLV", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU", "XLRE", "XLC"]


def _download(symbols: list[str], days: int = 420) -> pd.DataFrame:
    import yfinance as yf

    end = dt.date.today() + dt.timedelta(days=1)
    start = end - dt.timedelta(days=days)
    df = yf.download(
        tickers=symbols,
        start=start.isoformat(),
        end=end.isoformat(),
        auto_adjust=True,
        progress=False,
        group_by="column",
        threads=True,
    )
    if df is None or df.empty:
        return pd.DataFrame()
    return df["Close"] if isinstance(df.columns, pd.MultiIndex) else df[["Close"]]


def _pct(a: float, b: float) -> float:
    return float(a) / float(b) - 1.0 if b else 0.0


def metrics() -> dict:
    close = _download(list(TICKERS.values()) + SECTORS)
    if close.empty:
        raise SystemExit("no price data returned")

    def col(name: str) -> pd.Series:
        t = TICKERS.get(name, name)
        return close[t].dropna() if t in close.columns else pd.Series(dtype=float)

    spy = col("spy")
    vix = col("vix")
    vix3m = col("vix3m")
    hyg = col("hyg")
    ief = col("ief")

    ema200 = spy.ewm(span=200, adjust=False).mean().iloc[-1] if len(spy) > 200 else float("nan")
    above = 0
    for s in SECTORS:
        if s not in close.columns:
            continue
        series = close[s].dropna()
        if len(series) < 200:
            continue
        if series.iloc[-1] > series.ewm(span=200, adjust=False).mean().iloc[-1]:
            above += 1
    breadth = above / max(1, len([s for s in SECTORS if s in close.columns]))

    credit_z = 0.0
    if len(hyg) > 60 and len(ief) > 60:
        ratio = (hyg / ief).dropna()
        z = (ratio - ratio.rolling(60).mean()) / ratio.rolling(60).std(ddof=0)
        credit_z = float(z.iloc[-1]) if not math.isnan(z.iloc[-1]) else 0.0

    v = float(vix.iloc[-1]) if len(vix) else float("nan")
    v3 = float(vix3m.iloc[-1]) if len(vix3m) else float("nan")
    term = v / v3 if v3 else float("nan")

    # A simple composite: volatility, term structure, breadth, credit.
    vol_score = float(np.clip((v - 12) / 20 * 100, 0, 100)) if not math.isnan(v) else 50.0
    breadth_score = (1 - breadth) * 100
    credit_score = float(np.clip(50 - credit_z * 15, 0, 100))
    risk = round(0.45 * vol_score + 0.35 * breadth_score + 0.20 * credit_score)

    if not math.isnan(term) and term > 1.0 and breadth < 0.4:
        regime, note = "RISK-OFF", "Risk-off: hold, buy only quality dips"
    elif breadth > 0.6 and (math.isnan(term) or term < 0.95):
        regime, note = "RISK-ON", "Risk-on: trend is intact, size up carefully"
    else:
        regime, note = "MIXED", "Mixed: no edge either way, keep position sizes small"

    fear = int(np.clip(round(100 - vol_score * 0.7 - breadth * 40), 1, 99))
    fear_label = (
        "extreme fear" if fear < 25 else "fear" if fear < 45 else "neutral" if fear < 60 else "greed" if fear < 80 else "extreme greed"
    )

    return {
        "as_of": str(spy.index[-1].date()) if len(spy) else str(dt.date.today()),
        "regime": regime,
        "note": note,
        "vix": round(v, 1),
        "vix_term": round(term, 2),
        "fear": fear,
        "fear_label": fear_label,
        "breadth": round(breadth * 100),
        "risk": risk,
        "spy": round(float(spy.iloc[-1]), 2) if len(spy) else 0,
        "spy_vs_ema": round(_pct(float(spy.iloc[-1]), ema200) * 100, 1) if len(spy) else 0,
        "credit_z": round(credit_z, 1),
        "spark": {
            "vix": [round(float(x), 2) for x in vix.tail(40)],
            "spy": [round(float(x), 2) for x in spy.tail(40)],
        },
    }


def charts() -> str:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    close = _download(["SPY", "^VIX", "^VIX3M"] + SECTORS, days=400)
    spy = close["SPY"].dropna()
    vix = close["^VIX"].dropna() if "^VIX" in close.columns else pd.Series(dtype=float)

    ema50 = spy.ewm(span=50, adjust=False).mean()
    ema200 = spy.ewm(span=200, adjust=False).mean()

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=("S&P 500 with trend", "VIX against its 3-month future"),
        horizontal_spacing=0.12,
    )
    fig.add_trace(go.Scatter(x=spy.index, y=spy, name="SPY", line=dict(color="#38bdf8", width=1.6)), row=1, col=1)
    fig.add_trace(go.Scatter(x=ema50.index, y=ema50, name="EMA50", line=dict(color="#22d3ee", width=1)), row=1, col=1)
    fig.add_trace(go.Scatter(x=ema200.index, y=ema200, name="EMA200", line=dict(color="#a78bfa", width=1, dash="dot")), row=1, col=1)

    if len(vix):
        fig.add_trace(go.Scatter(x=vix.index, y=vix, name="VIX", line=dict(color="#f59e0b", width=1.3)), row=1, col=2)
        if "^VIX3M" in close.columns:
            v3 = close["^VIX3M"].dropna()
            fig.add_trace(go.Scatter(x=v3.index, y=v3, name="VIX3M", line=dict(color="#64748b", width=1)), row=1, col=2)

    fig.update_annotations(font=dict(size=13, color="#8ba0bd"))
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#080c14",
        plot_bgcolor="#0b1220",
        font=dict(color="#c8d8ec", size=12),
        height=420,
        margin=dict(l=45, r=20, t=40, b=60),
        legend=dict(orientation="h", y=-0.12, x=0),
    )
    fig.update_xaxes(gridcolor="#16233a")
    fig.update_yaxes(gridcolor="#16233a")
    return fig.to_html(include_plotlyjs="cdn", full_html=False, config={"displayModeBar": False})


def screener_table(top: int = 12) -> list[dict]:
    from ai_trading_agent import screener as sc

    try:
        symbols = sc.universe_from_preset("core")
    except Exception:
        symbols = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "V", "UNH", "XOM", "COST", "PG"]
    rows = sc.screen(symbols, preset="momentum", top=top)
    return [r.as_dict() for r in rows]


def render(m: dict, chart_html: str, picks: list[dict]) -> str:
    tone = "#ff6b6b" if m["regime"] == "RISK-OFF" else "#4ade80" if m["regime"] == "RISK-ON" else "#fbbf24"

    def card(k: str, v: str, sub: str, spark: str = "") -> str:
        return (f'<div class="c"><div class="ck">{k}</div><div class="cv">{v}</div>'
                f'<div class="cs">{sub}</div>{spark}</div>')

    def spark(vals: list[float], color: str) -> str:
        if not vals:
            return ""
        lo, hi = min(vals), max(vals)
        rng = (hi - lo) or 1
        pts = " ".join(f"{i / (len(vals) - 1) * 100:.1f},{30 - (v - lo) / rng * 28:.1f}" for i, v in enumerate(vals))
        return f'<svg viewBox="0 0 100 30" preserveAspectRatio="none" class="sp"><polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.4"/></svg>'

    rows = "".join(
        f'<tr><td>{i+1}</td><td class="sym">{p["symbol"]}</td><td>{p["score"]:.2f}</td>'
        f'<td>{p["close"]:.2f}</td><td>{p["momentum_3m"]*100:+.1f}%</td>'
        f'<td>{p["momentum_6m"]*100:+.1f}%</td><td>{p["volatility"]*100:.1f}%</td></tr>'
        for i, p in enumerate(picks)
    )

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Market dashboard - AI Trading Agent</title>
<meta name="description" content="US market regime dashboard: VIX, term structure, fear and greed, breadth, credit stress and the daily factor shortlist, rebuilt every trading day.">
<link rel="canonical" href="https://zeeekh35k.github.io/ai-trading-agent/dashboard.html">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<style>
:root{{--bg:#080c14;--pnl:#0f1725;--ln:#1b2b42;--tx:#e6edf7;--mut:#8ba0bd;--ac:#38bdf8}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.6 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}}
.wrap{{max-width:1100px;margin:0 auto;padding:0 20px}}
header{{border-bottom:1px solid var(--ln);position:sticky;top:0;background:rgba(8,12,20,.94);backdrop-filter:blur(8px);z-index:5}}
.bar{{display:flex;align-items:center;justify-content:space-between;height:58px}}
nav a{{margin-left:18px;color:var(--mut);font-size:14px;text-decoration:none}}
nav a:hover{{color:var(--tx)}}
a{{color:var(--ac);text-decoration:none}}
h1{{font-size:30px;margin:34px 0 6px;letter-spacing:-.02em}}
.as{{color:var(--mut);font-size:14px;margin:0 0 22px}}
.regime{{display:flex;align-items:center;gap:16px;background:var(--pnl);border:1px solid var(--ln);border-radius:14px;padding:20px 24px;margin-bottom:18px}}
.dot{{width:14px;height:14px;border-radius:50%;background:{tone};box-shadow:0 0 14px {tone}}}
.rg{{font-size:26px;font-weight:800;letter-spacing:.02em;color:{tone}}}
.rn{{color:var(--mut);font-size:14px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:18px 0}}
.c{{background:var(--pnl);border:1px solid var(--ln);border-radius:12px;padding:14px 16px}}
.ck{{color:var(--mut);font-size:11px;letter-spacing:.13em;text-transform:uppercase}}
.cv{{font-size:25px;font-weight:700;margin:4px 0 2px;font-variant-numeric:tabular-nums}}
.cs{{color:var(--mut);font-size:12px}}
.sp{{width:100%;height:30px;margin-top:6px;display:block}}
table{{width:100%;border-collapse:collapse;margin:14px 0 30px;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid var(--ln)}}
th{{color:var(--mut);font-weight:600;font-size:12px;letter-spacing:.06em;text-transform:uppercase}}
.sym{{color:#7ee0ff;font-weight:600}}
footer{{border-top:1px solid var(--ln);margin-top:40px;padding:26px 0;color:var(--mut);font-size:13px}}
</style></head><body>
<header><div class="wrap bar"><strong>AI Trading Agent</strong>
<nav><a href="index.html">Home</a><a href="ai-trading-agent.html">Agent</a><a href="ai-stock-scanner.html">Scanner</a><a href="ai-stock-picker.html">Picker</a><a href="dashboard.html">Dashboard</a></div></nav>
<div class="wrap"><h1>US market dashboard</h1>
<p class="as">Snapshot for {m["as_of"]}. Rebuilt automatically on every trading day.</p>
<div class="regime"><span class="dot"></span><div><div class="rg">{m["regime"]}</div><div class="rn">{m["note"]}</div></div></div>
<div class="grid">
{card("VIX", f'{m["vix"]}', f'term structure {m["vix_term"]}', spark(m["spark"]["vix"], "#f59e0b"))}
{card("Fear &amp; greed", f'{m["fear"]}', m["fear_label"])}
{card("Breadth", f'{m["breadth"]}%', "sectors above EMA200")}
{card("Risk score", f'{m["risk"]}', "0 calm · 100 stress")}
{card("SPY", f'{m["spy"]}', f'{m["spy_vs_ema"]:+.1f}% vs EMA200', spark(m["spark"]["spy"], "#38bdf8"))}
{card("Credit stress", f'{m["credit_z"]}', "HYG/IEF momentum z")}
</div>
<h2 style="font-size:20px;margin:30px 0 6px">Today's factor shortlist</h2>
<table><thead><tr><th>#</th><th>Symbol</th><th>Score</th><th>Close</th><th>3m</th><th>6m</th><th>Vol</th></tr></thead>
<tbody>{rows}</tbody></table>
{chart_html}
<footer>Research tooling, not investment advice. Trading involves risk of loss. Data: yfinance. Built at {dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M")} UTC.</footer>
</body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "site" / "dashboard.html"))
    args = ap.parse_args()

    m = metrics()
    print("metrics:", json.dumps({k: v for k, v in m.items() if k != "spark"}, ensure_ascii=False))
    picks = screener_table()
    print(f"screener rows: {len(picks)}")
    html = render(m, charts(), picks)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
