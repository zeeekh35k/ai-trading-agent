"""Render the public market dashboard to a single HTML file.

The Streamlit app needs a running process; this script produces the same panel
as static HTML with plotly charts, so GitHub Pages can host it 24/7.

Layout is a command centre: regime strip, fear gauge, sector heat map, breadth
and credit meters, the daily factor shortlist, then two trend charts.

Usage::

    python scripts/build_dashboard.py [--out site/dashboard.html]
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

SECTORS = {
    "XLK": "Technology",
    "XLF": "Financials",
    "XLV": "Health Care",
    "XLY": "Cons. Disc.",
    "XLP": "Cons. Stap.",
    "XLE": "Energy",
    "XLI": "Industrials",
    "XLB": "Materials",
    "XLU": "Utilities",
    "XLRE": "Real Estate",
    "XLC": "Comm. Svcs",
}
EXTRA = {"SPY": "S&P 500", "QQQ": "Nasdaq 100", "IWM": "Russell 2000", "^VIX": "VIX", "^VIX3M": "VIX3M",
         "HYG": "High Yield", "IEF": "7-10Y UST", "TLT": "20Y+ UST", "GLD": "Gold", "UUP": "Dollar"}


def _download(symbols: list[str], days: int = 420) -> pd.DataFrame:
    import yfinance as yf

    end = dt.date.today() + dt.timedelta(days=1)
    start = end - dt.timedelta(days=days)
    df = yf.download(tickers=symbols, start=start.isoformat(), end=end.isoformat(),
                     auto_adjust=True, progress=False, group_by="column", threads=True)
    if df is None or df.empty:
        return pd.DataFrame()
    return df["Close"] if isinstance(df.columns, pd.MultiIndex) else df[["Close"]]


def _ema(s: pd.Series, span: int) -> pd.Series:
    return s.ewm(span=span, adjust=False).mean()


def collect() -> dict:
    close = _download(list(SECTORS) + list(EXTRA))
    if close.empty:
        raise SystemExit("no price data returned")

    def col(t: str) -> pd.Series:
        return close[t].dropna() if t in close.columns else pd.Series(dtype=float)

    spy, vix, vix3m = col("SPY"), col("^VIX"), col("^VIX3M")
    hyg, ief = col("HYG"), col("IEF")

    sectors = []
    above = 0
    for sym, name in SECTORS.items():
        s = col(sym)
        if len(s) < 60:
            continue
        d1 = float(s.iloc[-1] / s.iloc[-2] - 1) * 100
        m1 = float(s.iloc[-1] / s.iloc[-21] - 1) * 100 if len(s) > 21 else 0.0
        vs200 = float(s.iloc[-1] / _ema(s, 200).iloc[-1] - 1) * 100 if len(s) > 200 else 0.0
        if vs200 > 0:
            above += 1
        sectors.append({"sym": sym, "name": name, "d1": round(d1, 2), "m1": round(m1, 2), "vs200": round(vs200, 2)})

    tape = []
    for sym, name in EXTRA.items():
        s = col(sym)
        if len(s) < 3:
            continue
        tape.append({"sym": sym.replace("^", ""), "name": name,
                     "d1": round(float(s.iloc[-1] / s.iloc[-2] - 1) * 100, 2),
                     "last": round(float(s.iloc[-1]), 2)})

    n = max(1, len([x for x in SECTORS if x in close.columns]))
    breadth = above / n

    credit_z = 0.0
    if len(hyg) > 60 and len(ief) > 60:
        ratio = (hyg / ief).dropna()
        z = (ratio - ratio.rolling(60).mean()) / ratio.rolling(60).std(ddof=0)
        credit_z = float(z.iloc[-1]) if not math.isnan(float(z.iloc[-1])) else 0.0

    v = float(vix.iloc[-1]) if len(vix) else float("nan")
    v3 = float(vix3m.iloc[-1]) if len(vix3m) else float("nan")
    term = v / v3 if v3 else float("nan")
    spy_last = float(spy.iloc[-1]) if len(spy) else 0.0
    spy200 = _ema(spy, 200).iloc[-1] if len(spy) > 200 else spy_last

    vol_score = float(np.clip((v - 12) / 20 * 100, 0, 100)) if not math.isnan(v) else 50.0
    risk = round(0.40 * vol_score + 0.35 * (1 - breadth) * 100 + 0.25 * float(np.clip(50 - credit_z * 15, 0, 100)))
    fear = int(np.clip(round(100 - vol_score * 0.75 - breadth * 45), 1, 99))

    if not math.isnan(term) and term > 1.0 and breadth < 0.4:
        regime, note = "RISK-OFF", "Volatility is paid up and the trend is broken. Hold, buy only quality dips."
    elif breadth > 0.6 and (math.isnan(term) or term < 0.95):
        regime, note = "RISK-ON", "Trend intact, volatility calm. Size up, but keep the guard rails on."
    else:
        regime, note = "MIXED", "No edge in either direction. Keep position sizes small and wait for a signal."

    return {
        "as_of": str(spy.index[-1].date()) if len(spy) else str(dt.date.today()),
        "built": dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "regime": regime,
        "note": note,
        "vix": round(v, 1),
        "term": round(term, 2),
        "fear": fear,
        "breadth": round(breadth * 100),
        "risk": risk,
        "credit_z": round(credit_z, 1),
        "spy": round(spy_last, 2),
        "spy_vs200": round((spy_last / spy200 - 1) * 100, 1),
        "sectors": sectors,
        "tape": tape,
        "spark": {
            "vix": [round(float(x), 2) for x in vix.tail(60)],
            "spy": [round(float(x), 2) for x in spy.tail(60)],
        },
    }


def charts() -> str:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    close = _download(["SPY", "^VIX", "^VIX3M"], days=400)
    spy = close["SPY"].dropna()
    vix = close["^VIX"].dropna() if "^VIX" in close.columns else pd.Series(dtype=float)

    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.09,
                        subplot_titles=("S&P 500 against its trend", "VIX against the 3-month future"))
    fig.add_trace(go.Scatter(x=spy.index, y=_ema(spy, 200), name="EMA200",
                             line=dict(color="#a78bfa", width=1, dash="dot")), 1, 1)
    fig.add_trace(go.Scatter(x=spy.index, y=_ema(spy, 50), name="EMA50",
                             line=dict(color="#22d3ee", width=1)), 1, 1)
    fig.add_trace(go.Scatter(x=spy.index, y=spy, name="SPY", line=dict(color="#38bdf8", width=1.8),
                             ), 1, 1)
    if len(vix):
        if "^VIX3M" in close.columns:
            v3 = close["^VIX3M"].dropna()
            fig.add_trace(go.Scatter(x=v3.index, y=v3, name="VIX3M",
                                     line=dict(color="#64748b", width=1)), 1, 2)
        fig.add_trace(go.Scatter(x=vix.index, y=vix, name="VIX",
                                 line=dict(color="#f59e0b", width=1.6)), 1, 2)

    fig.update_layout(
        template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(11,18,32,0.55)",
        font=dict(color="#8ba0bd", size=12), height=380,
        margin=dict(l=44, r=18, t=44, b=46),
        legend=dict(orientation="h", y=-0.16, x=0, font=dict(size=11)),
        hovermode="x unified",
    )
    fig.update_annotations(font=dict(size=12, color="#8ba0bd"))
    fig.update_xaxes(gridcolor="rgba(27,43,66,.55)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(27,43,66,.55)", zeroline=False)
    fig.update_yaxes(range=[float(spy.min())*0.985, float(spy.max())*1.015], row=1, col=1)
    return fig.to_html(include_plotlyjs="cdn", full_html=False, config={"displayModeBar": False})


def picks(top: int = 12) -> list[dict]:
    from ai_trading_agent import screener as sc

    try:
        symbols = sc.universe_from_preset("core")
    except Exception:
        symbols = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "V", "UNH", "XOM", "COST", "PG"]
    return [r.as_dict() for r in sc.screen(symbols, preset="momentum", top=top)]


def _spark(vals: list[float], color: str, h: int = 34) -> str:
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = " ".join(f"{i/(len(vals)-1)*100:.1f},{h-2-(v-lo)/rng*(h-6):.1f}" for i, v in enumerate(vals))
    gid = f"g{abs(hash(color))%9999}"
    return (f'<svg class="spark" viewBox="0 0 100 {h}" preserveAspectRatio="none">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity=".45"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.5" stroke-linejoin="round"/>'
            f'<polygon points="0,{h} {pts} 100,{h}" fill="url(#{gid})"/></svg>')


def _gauge(value: int, label: str, color: str) -> str:
    """Half-donut gauge, 0 on the left, 100 on the right."""
    r, cx, cy = 74, 88, 88
    ang = math.pi * (1 - value / 100)
    x, y = cx + r * math.cos(ang), cy - r * math.sin(ang)
    arc = f"M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
    return f'''<svg viewBox="0 0 176 104" class="gauge">
  <path d="{arc}" fill="none" stroke="#16233a" stroke-width="14" stroke-linecap="round"/>
  <path d="{arc}" fill="none" stroke="url(#gg)" stroke-width="14" stroke-linecap="round"
        stroke-dasharray="{math.pi*r}" stroke-dashoffset="{math.pi*r*(1-value/100)}"/>
  <defs><linearGradient id="gg" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#4ade80"/><stop offset=".5" stop-color="#fbbf24"/><stop offset="1" stop-color="#ff6b6b"/>
  </linearGradient></defs>
  <circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" stroke="#080c14" stroke-width="2"/>
  <text x="88" y="76" text-anchor="middle" class="gv">{value}</text>
  <text x="88" y="96" text-anchor="middle" class="gl">{label}</text>
</svg>'''


def render(d: dict, chart_html: str, rows: list[dict]) -> str:
    tone = "#ff6b6b" if d["regime"] == "RISK-OFF" else "#4ade80" if d["regime"] == "RISK-ON" else "#fbbf24"

    heat = "".join(
        f'<div class="cell" style="--v:{min(1, abs(s["d1"])/2.2):.2f};'
        f'--c:{"74,222,128" if s["d1"]>=0 else "255,107,107"}">'
        f'<span class="cs">{s["sym"]}</span>'
        f'<span class="cd">{s["d1"]:+.2f}%</span>'
        f'<span class="cm">1M {s["m1"]:+.1f}%</span></div>'
        for s in sorted(d["sectors"], key=lambda x: -x["d1"])
    )

    tape = "".join(
        f'<span class="tp"><b>{t["sym"]}</b> {t["last"]} '
        f'<em class="{"up" if t["d1"]>=0 else "dn"}">{t["d1"]:+.2f}%</em></span>'
        for t in d["tape"]
    )

    table = "".join(
        f'<tr><td class="rk">{i+1}</td><td class="sym">{p["symbol"]}</td>'
        f'<td><span class="bar" style="--w:{min(100, max(0, (p["score"]+1.5)/3*100)):.0f}%"></span>{p["score"]:.2f}</td>'
        f'<td>{p["close"]:.2f}</td><td class="{"up" if p["momentum_3m"]>=0 else "dn"}">{p["momentum_3m"]*100:+.1f}%</td>'
        f'<td class="{"up" if p["momentum_6m"]>=0 else "dn"}">{p["momentum_6m"]*100:+.1f}%</td>'
        f'<td>{p["volatility"]*100:.0f}%</td></tr>'
        for i, p in enumerate(rows)
    )

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Market dashboard - AI Trading Agent</title>
<meta name="description" content="US market command centre: regime, fear and greed, sector heat map, breadth, credit stress and the daily factor shortlist. Rebuilt every trading day.">
<link rel="canonical" href="https://zeeekh35k.github.io/ai-trading-agent/dashboard.html">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<style>
:root{{--bg:#05080f;--pnl:rgba(15,23,37,.72);--ln:rgba(38,60,92,.75);--tx:#e6edf7;--mut:#8ba0bd;--ac:#38bdf8;--ac2:#a78bfa}}
*{{box-sizing:border-box}}
html,body{{margin:0;background:var(--bg);color:var(--tx);
font:15px/1.6 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif}}
body::before{{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
background:
 radial-gradient(1100px 520px at 18% -8%, rgba(56,189,248,.14), transparent 60%),
 radial-gradient(900px 460px at 92% 8%, rgba(167,139,250,.12), transparent 62%),
 radial-gradient(700px 400px at 50% 110%, rgba(34,211,238,.08), transparent 60%)}}
.wrap{{position:relative;z-index:1;max-width:1180px;margin:0 auto;padding:0 20px}}
header{{position:sticky;top:0;z-index:9;background:rgba(5,8,15,.82);backdrop-filter:blur(14px);border-bottom:1px solid var(--ln)}}
.bar{{display:flex;align-items:center;justify-content:space-between;height:58px}}
.brand{{font-weight:800;letter-spacing:-.02em;display:flex;align-items:center;gap:9px}}
.brand i{{width:9px;height:9px;border-radius:50%;background:var(--ac);box-shadow:0 0 12px var(--ac);display:inline-block}}
nav a{{margin-left:16px;color:var(--mut);font-size:14px;text-decoration:none}}
nav a:hover{{color:var(--tx)}}
nav a.on{{color:var(--ac)}}
a{{color:var(--ac);text-decoration:none}}
h1{{font-size:29px;margin:30px 0 4px;letter-spacing:-.025em}}
.sub{{color:var(--mut);font-size:13px;margin:0 0 20px;letter-spacing:.02em}}
.panel{{background:var(--pnl);border:1px solid var(--ln);border-radius:16px;
backdrop-filter:blur(10px);padding:18px 20px}}
.strip{{display:flex;align-items:center;gap:18px;margin-bottom:14px;overflow:hidden;position:relative}}
.strip::after{{content:"";position:absolute;inset:0;pointer-events:none;
background:linear-gradient(90deg,{tone}22,transparent 55%)}}
.rdot{{width:13px;height:13px;border-radius:50%;background:{tone};box-shadow:0 0 16px {tone};flex:0 0 auto}}
.rg{{font-size:25px;font-weight:800;letter-spacing:.03em;color:{tone}}}
.rn{{color:var(--mut);font-size:13.5px}}
.tapewrap{{margin:16px 0 18px;border:1px solid var(--ln);border-radius:12px;overflow:hidden;
background:rgba(10,17,28,.7)}}
.tape{{display:flex;gap:26px;white-space:nowrap;padding:11px 24px 11px 24px;animation:march 42s linear infinite}}
.tape:hover{{animation-play-state:paused}}
@keyframes march{{from{{transform:translateX(0)}}to{{transform:translateX(-50%)}}}}
.tp{{font-size:13.5px;color:#a9bdd8;font-variant-numeric:tabular-nums}}
.tp b{{color:#7ee0ff;margin-right:5px}}
.up{{color:#4ade80}} .dn{{color:#ff8080}}
.grid3{{display:grid;grid-template-columns:1.15fr .85fr .9fr;gap:14px}}
@media(max-width:900px){{.grid3{{grid-template-columns:1fr}}}}
.pt{{font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--mut);margin-bottom:10px}}
.gauge{{width:100%;height:auto;max-height:120px}}
.gv{{font-size:26px;font-weight:800;fill:#e6edf7}}
.gl{{font-size:9px;letter-spacing:.12em;fill:#8ba0bd;text-transform:uppercase}}
.heat{{display:grid;grid-template-columns:repeat(auto-fit,minmax(88px,1fr));gap:7px}}
.cell{{border-radius:9px;padding:9px 8px;display:flex;flex-direction:column;gap:1px;
background:rgba(var(--c),calc(.06 + .34*var(--v)));border:1px solid rgba(var(--c),.22)}}
.cs{{font-size:11px;color:#c7d6ea;font-weight:600}}
.cd{{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}}
.cm{{font-size:10px;color:#8ba0bd}}
.meters{{display:flex;flex-direction:column;gap:12px}}
.m{{display:flex;flex-direction:column;gap:5px}}
.mh{{display:flex;justify-content:space-between;font-size:12.5px;color:#a9bdd8}}
.mh b{{font-variant-numeric:tabular-nums;color:#e6edf7}}
.track{{height:7px;border-radius:6px;background:#142034;overflow:hidden}}
.fill{{height:100%;border-radius:6px;background:linear-gradient(90deg,#38bdf8,#a78bfa)}}
.spark{{width:100%;height:34px;display:block;margin-top:8px}}
h2{{font-size:19px;margin:30px 0 12px;letter-spacing:-.01em}}
table{{width:100%;border-collapse:collapse;font-size:13.5px;font-variant-numeric:tabular-nums}}
th{{text-align:left;padding:8px 10px;font-size:10.5px;letter-spacing:.13em;text-transform:uppercase;color:var(--mut);border-bottom:1px solid var(--ln)}}
td{{padding:9px 10px;border-bottom:1px solid rgba(27,43,66,.6)}}
tr:hover td{{background:rgba(56,189,248,.04)}}
.rk{{color:#5f7899;width:28px}}
.sym{{color:#7ee0ff;font-weight:650}}
.bar{{display:inline-block;height:5px;border-radius:4px;margin-right:7px;vertical-align:middle;
width:var(--w);background:linear-gradient(90deg,#38bdf8,#a78bfa)}}
footer{{border-top:1px solid var(--ln);margin-top:36px;padding:24px 0 40px;color:#5f7899;font-size:12.5px}}
</style></head><body>
<header><div class="wrap bar">
  <span class="brand"><i></i>AI Trading Agent</span>
  <nav><a href="index.html">Home</a><a href="ai-trading-agent.html">Agent</a>
  <a href="ai-stock-scanner.html">Scanner</a><a href="ai-stock-picker.html">Picker</a>
  <a href="dashboard.html" class="on">Dashboard</a></nav>
</div></header>
<div class="wrap">
<h1>US market command centre</h1>
<p class="sub">Snapshot {d["as_of"]} · rebuilt {d["built"]} · every trading day after the close</p>

<div class="panel strip">
  <span class="rdot"></span>
  <div><div class="rg">{d["regime"]}</div><div class="rn">{d["note"]}</div></div>
</div>

<div class="tapewrap"><div class="tape">{tape}{tape}</div></div>

<div class="grid3">
  <div class="panel">
    <div class="pt">Fear &amp; greed</div>
    {_gauge(d["fear"], "index", "#fbbf24" if d["fear"] > 45 else "#4ade80")}
    {_spark(d["spark"]["vix"], "#f59e0b")}
  </div>
  <div class="panel">
    <div class="pt">Risk posture</div>
    {_gauge(d["risk"], "stress", "#ff6b6b" if d["risk"] > 60 else "#4ade80")}
    {_spark(d["spark"]["spy"], "#38bdf8")}
  </div>
  <div class="panel">
    <div class="pt">Meters</div>
    <div class="meters">
      <div class="m"><div class="mh"><span>VIX</span><b>{d["vix"]}</b></div>
        <div class="track"><div class="fill" style="width:{min(100, d["vix"]/40*100):.0f}%"></div></div></div>
      <div class="m"><div class="mh"><span>VIX / VIX3M</span><b>{d["term"]}</b></div>
        <div class="track"><div class="fill" style="width:{min(100, d["term"]*100):.0f}%"></div></div></div>
      <div class="m"><div class="mh"><span>Breadth above EMA200</span><b>{d["breadth"]}%</b></div>
        <div class="track"><div class="fill" style="width:{d["breadth"]}%"></div></div></div>
      <div class="m"><div class="mh"><span>Credit stress (HYG/IEF z)</span><b>{d["credit_z"]}</b></div>
        <div class="track"><div class="fill" style="width:{min(100, max(0, (d["credit_z"]+3)/6*100)):.0f}%"></div></div></div>
      <div class="m"><div class="mh"><span>SPY vs EMA200</span><b class="{"up" if d["spy_vs200"]>=0 else "dn"}">{d["spy_vs200"]:+.1f}%</b></div>
        <div class="track"><div class="fill" style="width:{min(100, abs(d["spy_vs200"])*8):.0f}%"></div></div></div>
    </div>
  </div>
</div>

<h2>Sector heat map</h2>
<div class="panel"><div class="heat">{heat}</div></div>

<h2>Today's factor shortlist</h2>
<div class="panel">
<table><thead><tr><th>#</th><th>Symbol</th><th>Score</th><th>Close</th><th>3M</th><th>6M</th><th>Vol</th></tr></thead>
<tbody>{table}</tbody></table>
</div>

<h2>Trend</h2>
<div class="panel">{chart_html}</div>

<footer>Research tooling, not investment advice. Trading involves risk of loss.
Data: yfinance, computed server-side and published as static HTML.
<a href="https://github.com/zeeekh35k/ai-trading-agent">Source</a></footer>
</div></body></html>"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "site" / "dashboard.html"))
    a = ap.parse_args()
    d = collect()
    print("metrics:", json.dumps({k: v for k, v in d.items() if k not in ("sectors", "tape", "spark")}))
    html = render(d, charts(), picks())
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
