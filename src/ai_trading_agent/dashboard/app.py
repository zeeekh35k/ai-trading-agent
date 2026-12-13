"""Streamlit dashboard. Start it with ``ai_trading_agent dashboard`` (English"""

from __future__ import annotations

import os
import re
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ai_trading_agent import i18n
from ai_trading_agent import marketcal as mc
from ai_trading_agent.config import PROFILE_PRESETS, load_config
from ai_trading_agent.dashboard import ui

st.set_page_config(page_title="AI Trading Agent", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")

if "lang" not in st.session_state:
    st.session_state.lang = "zh" if os.environ.get("ai_trading_agent_LANG", "en") == "zh" else "en"
LANG = st.session_state.lang
def theme_kind() -> str:
    """The theme Streamlit actually renders. A configured base wins (``ai_trading_agent dashboard`` runs with
    --theme.base dark): on the first load st.context.theme still reports the browser's own preference, and a light
    page under the dark theme's light text left the page white and the labels unreadable until a second refresh."""
    base = st.get_option("theme.base")
    if base in ("light", "dark"):
        return base
    kind = getattr(st.context.theme, "type", None)
    return kind if kind in ("light", "dark") else "dark"


P = ui.palette(theme_kind())
st.html(ui.css(P))  # styles only


def L(en: str, zh: str) -> str:
    return zh if LANG == "zh" else en


def T(key: str, **kw) -> str:
    return i18n.t(key, LANG, **kw)


def Q(key: str) -> str:
    """A ? button that opens the explanation of ``key`` (see dashboard/glossary.py)."""
    from ai_trading_agent.dashboard import glossary as gl

    return ui.tip(gl.entry(key, LANG), gl.HEADINGS[LANG])


def HQ(key: str) -> str:
    """The same explanation as Markdown, for Streamlit's help= tooltips."""
    from ai_trading_agent.dashboard import glossary as gl

    return gl.help_md(key, LANG)


def legend(*pairs: tuple[str, str]) -> None:
    """A row of column names, each with a ? that explains it, shown above a table."""
    H('<div class="ra-legend">' + "".join(f"<span>{ui.esc(label)}{Q(key)}</span>" for label, key in pairs) + "</div>")


def H(markup: str, where=None) -> None:
    """Render a component. st.html would strip the SVG/img charts, so this goes through markdown;
    blank-line-free and with $ escaped so markdown and LaTeX leave it alone."""
    flat = re.sub(r"\n\s*", " ", markup).replace("$", "&#36;")
    (where or st).markdown(flat, unsafe_allow_html=True)


PROFILE_NAMES = {"conservative": ("Conservative", ""), "balanced": ("Balanced", ""),
                 "aggressive": ("Aggressive", "")}
UNIVERSES = ["megacap", "tech", "defensive", "etf", "sectors"]


LLM_KINDS = ["off", "openai", "ollama", "anthropic", "codex-cli", "gemini-cli", "claude-cli"]


def llm_kind_name(k: str) -> str:
    return {"off": L("Off", ""), "openai": "OpenAI API (GPT)", "ollama": L("Local model (Ollama)", "（Ollama）"),
            "anthropic": "Claude API", "codex-cli": L("ChatGPT plan (Codex CLI, no key)", "ChatGPT （Codex CLI， key）"),
            "gemini-cli": L("Gemini (Gemini CLI / Antigravity, no key)", "Gemini（Gemini CLI / Antigravity， key）"),
            "claude-cli": L("Claude plan (Claude Code, no key)", "Claude （Claude Code， key）")}[k]


def llm_choice_inputs(key: str, current: str | None = None) -> str | None:
    """Two inputs (provider, model) that return 'off' or 'provider:model'."""
    from ai_trading_agent.llm import DEFAULT_MODELS

    kind0, _, model0 = (current or "off").partition(":")
    kind0 = kind0 if kind0 in LLM_KINDS else "off"
    c1, c2 = st.columns([1, 1.4])
    kind = c1.selectbox(L("LLM review", "LLM "), LLM_KINDS, index=LLM_KINDS.index(kind0), format_func=llm_kind_name,
                        key=f"{key}_kind", help=HQ("llm_review"))
    model = c2.text_input(L("Model", ""), value=model0, key=f"{key}_model",
                          placeholder="gpt-5.6-luna · qwen2.5:3b · default")
    if kind == "off":
        return "off"
    return f"{kind}:{model.strip() or DEFAULT_MODELS.get(kind, '')}"


def profile_name(p: str) -> str:
    en, zh = PROFILE_NAMES.get(p, (p, p))
    return L(en, zh)


# ------------------------------------------------------------------------------------------ data
@st.cache_resource(show_spinner=False)
def get_config(profile: str = "balanced"):
    return load_config(os.environ.get("ai_trading_agent_CONFIG"), {"profile": profile})


@st.cache_data(ttl=900, show_spinner=False)
def load_market():
    from ai_trading_agent.engine import MarketData

    cfg = get_config()
    md = MarketData(cfg)
    market = md.load([])
    events = md.calendar.upcoming(date.today(), 45)
    spy = md.sym_data[cfg.universe.benchmark].frame.iloc[-260:][["close", "ema50", "ema200"]]
    macro = md.macro.iloc[-260:][["vix", "fear_greed", "regime"]].copy()
    macro["regime"] = macro["regime"].map(lambda r: getattr(r, "value", str(r)))
    return market, events, spy, macro


@st.cache_data(ttl=900, show_spinner=False)
def load_benchmark(_key: str):
    from ai_trading_agent.arena import Arena

    return Arena(base_cfg=get_config()).benchmark()


@st.cache_data(ttl=600, show_spinner=False)
def load_quotes(symbols: tuple[str, ...]) -> dict[str, float]:
    from ai_trading_agent.brokers.paper import yahoo_quotes

    return {s: q.price for s, q in yahoo_quotes(list(symbols)).items() if q.price}


def arena():
    from ai_trading_agent.arena import Arena

    return Arena(base_cfg=get_config())


# ------------------------------------------------------------------------------------------ jobs
@st.cache_resource(show_spinner=False)
def job_board():
    """Background jobs of this dashboard process: they keep running when you switch pages or reload."""
    from ai_trading_agent.dashboard.jobs import JobBoard

    return JobBoard()


JOB_PAGES = {"scan": "signals", "backtest": "backtest", "agents": "agents", "news": "news"}


def start_job(kind: str, fn, label: str) -> bool:
    try:
        job_board().start(kind, fn, label)
    except RuntimeError:
        st.warning(L("The last one is still running: wait for it or stop it.", "：，。"))
        return False
    return True


def job_status(kind: str, stoppable: bool = False):
    """(job, fresh): the latest job of ``kind``, with a live progress line while it runs. ``fresh`` is True the
    first time a finished job's result is shown."""
    board = job_board()
    job = board.get(kind)
    if job is None:
        return None, False
    if job.running:
        _job_live(kind, stoppable)
        return job, False
    fresh = board.mark_seen(kind)
    if job.error:
        st.error(f"{job.label}: {job.error}")
        with st.expander(L("Details", "")):
            st.code(job.trace or job.error, language=None)
    elif job.cancelled:
        st.info(L(f"{job.label}: stopped.", f"{job.label}：。"))
    return job, fresh


@st.fragment(run_every=1.0)
def _job_live(kind: str, stoppable: bool) -> None:
    job = job_board().get(kind)
    if job is None or not job.running:
        st.rerun()  # the whole page, which now shows the result
        return
    text = (f"⏳ {job.label} · {job.message or L('working…', '…')} · {int(job.elapsed())} s · "
            + L("keeps running if you open another page", ""))
    if job.progress is not None:
        st.progress(job.progress, text=text)
    else:
        st.info(text)
    if stoppable and st.button(L("Stop", ""), key=f"stop_{kind}_{job.id}", icon=":material/stop_circle:"):
        job_board().stop(kind)


def jobs_banner(current: str) -> None:
    """Jobs started on other pages that still run, or finished and wait to be looked at, with a link to them."""
    if any(j.running or not j.seen for j in job_board().all()):
        _jobs_banner_live(current)


@st.fragment(run_every=2.0)
def _jobs_banner_live(current: str) -> None:
    for j in job_board().all():
        if JOB_PAGES.get(j.kind) == current or not (j.running or not j.seen):
            continue
        if j.running:
            done = f"{j.progress:.0%}" if j.progress is not None else f"{int(j.elapsed())} s"
            text = f"⏳ {j.label} · {done} · " + L("still running", "")
        elif j.ok:
            text = f"✅ {j.label} · " + L("done: open it to see the result", "，")
        else:
            text = f"⚠️ {j.label} · " + (L("stopped", "") if j.cancelled else L("failed", ""))
        page = PAGE_BY_PATH.get(JOB_PAGES.get(j.kind, ""))
        if page is not None:
            st.page_link(page, label=text)
        else:
            st.caption(text)


def run_agents(a, names, ctx):
    """Run agents as a job. With several agents the progress line names the one trading; one agent's name is
    already in the job's label."""
    many = not names or len(names) > 1
    return a.run(names, progress=lambda n: ctx.report(message=f"→ {n}" if many else None))


def universe_name(u: str) -> str:
    return L("default list", "") if u == "default" else u


def schedule_state(s: str) -> str:
    from ai_trading_agent.arena import state_text

    return state_text(s, LANG)


def agent_note(spec) -> str:
    from ai_trading_agent.arena import STARTER_AGENTS, STARTER_NOTES_ZH

    starter = next((s for s in STARTER_AGENTS if s["name"] == spec.name), None)
    if LANG == "zh" and starter and spec.note == starter["note"]:
        return STARTER_NOTES_ZH.get(spec.name, spec.note)
    return spec.note


def regime_label(r: str, short: bool = True) -> str:
    return i18n.regime(r, LANG, short=short)


def regime_shapes(macro: pd.DataFrame) -> list[dict]:
    shapes, start, cur = [], None, None
    idx = list(macro.index)
    for i, (ts, r) in enumerate(macro["regime"].items()):
        if r != cur:
            if cur is not None:
                shapes.append((start, ts, cur))
            start, cur = ts, r
        if i == len(idx) - 1 and cur is not None:
            shapes.append((start, ts, cur))
    return [dict(type="rect", xref="x", yref="paper", x0=a, x1=b, y0=0, y1=1, line_width=0, layer="below",
                 fillcolor=ui.regime_color(r, P), opacity=0.13 if r == "RISK_OFF" else 0.07)
            for a, b, r in shapes if r in ("UNCERTAIN", "RISK_OFF")]


# ------------------------------------------------------------------------------------------ pages
def page_market() -> None:
    with st.spinner(L("Loading prices, VIX and the macro calendar…", "、VIX …")):
        market, events, spy, macro = load_market()
    r = market.regime.value
    c = ui.regime_color(r, P)
    reasons = "".join(f'<span class="ra-chip">{ui.esc(x)}</span>' for x in market.reasons[:8])
    fg_label = i18n.t("fear." + market.fear_label, LANG)
    cnn = f"{market.cnn_fear_greed:.0f}" if market.cnn_fear_greed is not None else "–"
    H(f"""<div class="ra-hero">
      <div class="ra-card ra-regime" style="--c:{c}">
        <div class="eyebrow">{L('Market regime', '')} · {market.day:%Y-%m-%d}{Q("regime")}</div>
        <div class="big"><span class="ra-dot" style="--c:{c};width:14px;height:14px"></span>{ui.esc(regime_label(r))}</div>
        <div class="what">{ui.esc(regime_label(r, short=False))}</div>
        <div class="ra-chips">{reasons}</div>
      </div>
      <div class="ra-card ra-gauge">
        <div class="eyebrow" style="color:var(--muted);font-size:.76rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase">{L('Fear & greed', '')}{Q("fear_greed")}</div>
        {ui.gauge(market.fear_greed, P, fg_label)}
        <div class="cap">CNN Fear &amp; Greed <b class="mono" style="color:var(--text)">{cnn}</b> · {L('computed from free data', '')}</div>
      </div></div>""")

    vix_tail = macro["vix"].dropna().iloc[-120:].tolist()
    fg_tail = macro["fear_greed"].dropna().iloc[-120:].tolist()
    spy_tail = spy["close"].iloc[-120:].tolist()
    above = (spy["close"].iloc[-1] / spy["ema200"].iloc[-1] - 1) if len(spy) else None
    vix_note = (L("calm", "") if (market.vix or 0) < 20 else L("elevated", "") if (market.vix or 0) < 30
                else L("stress", ""))
    term = market.vix_ratio
    term_note = (L("backwardation: near-term fear", "：") if term and term > 1.0
                 else L("contango: normal", ""))
    cards = [
        ui.kpi("VIX", ui.num(market.vix), vix_note, ui.sparkline(vix_tail, P, color=P["warn"], height=30, stretch=True),
               info=Q("vix")),
        ui.kpi("VIX / VIX3M", ui.num(term, 2), term_note, "", "down" if term and term > 1 else "muted",
               info=Q("vix_term")),
        ui.kpi(T("market.fg_short"), ui.num(market.fear_greed, 0), fg_label,
               ui.sparkline(fg_tail, P, color=P["accent"], height=30, stretch=True), info=Q("fear_greed")),
        ui.kpi(T("market.breadth_short"), ui.pct(market.breadth, 0), L("sectors above EMA200", " EMA200"),
               info=Q("breadth")),
        ui.kpi(T("market.risk_short"), ui.num(market.risk_score, 0), L("0 calm · 100 stress", "0  · 100 "),
               info=Q("risk_score")),
        ui.kpi("SPY", ui.num(spy["close"].iloc[-1], 2) if len(spy) else "–",
               f'{ui.pct(above, 1, True)} {L("vs EMA200", " EMA200")}', ui.sparkline(spy_tail, P, height=30, stretch=True),
               ui.tone(above), info=Q("spy_trend")),
    ]
    H(f'<div class="ra-grid ra-g6" style="margin-top:12px">{"".join(cards)}</div>')

    H(ui.section(T("events.title"), L("the agents get careful before FOMC, CPI and the jobs report",
                                              "FOMC、CPI、"), Q("events")))
    if events:
        chips = []
        for e in events[:14]:
            col = P["down"] if e.impact >= 0.8 else P["warn"] if e.impact >= 0.5 else P["accent"]
            n = mc.trading_days_between(date.today(), e.day)
            when = (L("today", "") if n <= 0 else L("next trading day", "") if n == 1
                    else L(f"in {n} trading days", f"{n} "))
            est = f" · {T('events.estimated')}" if e.estimated else ""
            mon = e.day.strftime("%b").upper() if LANG == "en" else f"{e.day.month}"
            chips.append(f'<div class="ra-card ra-event" style="--c:{col}"><div class="bar"></div><div class="date">'
                         f'<div class="mon">{mon}</div><div class="day">{e.day.day}</div></div><div><div class="name">'
                         f'{ui.esc(i18n.event(e.kind, LANG))}</div><div class="in">{when}{est}'
                         f'{" · " + ui.esc(e.time) if e.time else ""}</div></div></div>')
        H(f'<div class="ra-events">{"".join(chips)}</div>')

    left, right = st.columns([3, 2])
    with left:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=spy.index, y=spy["close"], name="SPY", line=dict(width=2.2, color=P["accent"])))
        fig.add_trace(go.Scatter(x=spy.index, y=spy["ema50"], name="EMA50", line=dict(width=1.2, color=P["cyan"])))
        fig.add_trace(go.Scatter(x=spy.index, y=spy["ema200"], name="EMA200", line=dict(width=1.2, color=P["violet"],
                                                                                        dash="dot")))
        fig.update_layout(**ui.plotly_layout(P, 340, L("S&P 500 with regime shading", " 500 "),
                                             shapes=regime_shapes(macro)))
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
    with right:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=macro.index, y=macro["fear_greed"], name=T("market.fg_short"),
                                 line=dict(width=2, color=P["accent"]), fill="tozeroy",
                                 fillcolor="rgba(91,140,255,0.08)"))
        fig.add_trace(go.Scatter(x=macro.index, y=macro["vix"], name="VIX", yaxis="y2",
                                 line=dict(width=1.4, color=P["warn"])))
        fig.update_layout(**ui.plotly_layout(P, 340, L("Fear & greed and VIX", " VIX"),
                                             yaxis=dict(range=[0, 100], gridcolor=P["line"]),
                                             yaxis2=dict(overlaying="y", side="right", showgrid=False)))
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def _agent_cards(rows: list[dict]) -> str:
    cards = []
    for r in rows:
        ret, day, bench = r["return"], r["day"], r["benchmark_return"]
        rel = None if bench is None else ret - bench
        if not r["enabled"]:
            status = ui.pill(L("paused", ""), P["neutral"])
        elif r["ran_today"]:
            status = ui.pill(L("traded today", ""), P["up"])
        else:
            status = ui.pill(L("waiting", ""), P["accent"])
        first = r["rank"] == 1 and len(rows) > 1 and r["days"] > 0
        cards.append(f"""<div class="ra-card ra-agent{' first' if first else ''}">
          <div class="top"><div><div class="rank">#{r['rank']}{' · ' + L('leader', '') if first else ''}</div>
          <div class="name">{ui.esc(r['name'])}</div>
          <div class="meta">{ui.esc(r['strategy'])} · {profile_name(r['profile'])} · {ui.esc(universe_name(r['universe']))}{(' · 🧠 ' + ui.esc(r['llm'])) if r.get('llm') else ''}</div></div>
          <div>{status}</div></div>
          <div style="display:flex;justify-content:space-between;align-items:flex-end;gap:8px">
            <div><div class="eq">{ui.money(r['equity'])}</div>
            <div class="ret {ui.tone(ret)}">{ui.pct(ret, 2, True)} <span class="muted" style="font-weight:500;font-family:Inter">
            {L('since', '')} {ui.esc(r['created'])}</span></div></div>
            {ui.sparkline(r['curve'], P, width=120, height=44)}
          </div>
          <div class="stats">
            <div><span>{L('Today', '')}</span><b class="{ui.tone(day)}">{ui.pct(day, 2, True)}</b></div>
            <div><span>vs SPY</span><b class="{ui.tone(rel)}">{'–' if rel is None else f'{rel * 100:+.1f}pp'}</b></div>
            <div><span>{L('Max DD', '')}</span><b>{ui.pct(r['max_drawdown'], 1)}</b></div>
            <div><span>{L('Invested', '')}</span><b>{ui.pct(r['invested'], 0)}</b></div>
          </div></div>""")
    return f'<div class="ra-grid ra-g3">{"".join(cards)}</div>'


def _create_agent_form(a) -> None:
    from ai_trading_agent.arena import AgentSpec
    from ai_trading_agent.strategy import list_strategies

    strategies = list_strategies()
    with st.form("new_agent", clear_on_submit=False, border=False):
        c1, c2 = st.columns(2)
        name = c1.text_input(L("Name", ""), placeholder="my-dips", help=L("lowercase letters, digits, - or _",
                                                                              "、、-  _"))
        saved = saved_ai_strategies()
        strat = c2.selectbox(L("Strategy", ""), [*strategies, *saved], format_func=lambda s: s,
                             help=HQ("strategy"))
        custom = st.text_input(L("…or your own strategy file", "…"),
                               placeholder="/path/to/my_strategy.py:MyStrategy")
        c3, c4, c5 = st.columns(3)
        profile = c3.selectbox(L("Risk profile", ""), list(PROFILE_PRESETS),
                               index=list(PROFILE_PRESETS).index("balanced"), format_func=profile_name,
                               help=HQ("profile"))
        universe = c4.selectbox(L("Stock list", ""), ["", *UNIVERSES],
                                format_func=lambda u: u or L("from your config", ""), help=HQ("universe"))
        cash = c5.number_input(L("Starting cash ($)", "（）"), 1_000, 10_000_000, 100_000, 10_000,
                               help=HQ("cash"))
        symbols = st.text_input(L("Extra symbols (optional)", "（）"), placeholder="PLTR, SHOP")
        llm = llm_choice_inputs("new_agent_llm")
        note = st.text_input(L("Note (optional)", "（）"))
        st.caption(strategies.get(strat, ""))
        if st.form_submit_button(L("Create agent", ""), type="primary"):
            try:
                spec = a.add(AgentSpec(name=name, strategy=custom.strip() or saved.get(strat, strat),
                                       profile=profile,
                                       preset=universe or None, symbols=symbols.split(","), cash=float(cash),
                                       note=note, llm=llm))
            except Exception as exc:
                st.error(str(exc))
            else:
                st.success(L(f"Created {spec.name}. It trades at the next daily run, or press Run now.",
                             f" {spec.name}。，「」。"))
                st.rerun()


def _schedule_panel(a) -> None:
    from ai_trading_agent import scheduler

    st_ = a.schedule_status()
    on = scheduler.installed()
    last = st_["last_run"]
    done = ", ".join(last.get("done", [])) if last else ""
    H(f"""<div class="ra-card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
        <div><div style="font-weight:700">{L('Daily automatic run', '')}</div>
        <div class="ra-note" style="margin-top:4px">{L(
            f"Every trading day after {st_['run_time']} New York time, before the close. Free Yahoo prices, simulated money.",
            f" {st_['run_time']} 、。，。")}</div></div>
        <div>{ui.pill(L('installed', '') if on else L('not installed', ''), P['up'] if on else P['warn'])}</div>
      </div>
      <div class="ra-grid ra-g3" style="margin-top:12px">
        <div><div class="ra-note">{L('Now', '')}</div><div style="font-weight:600">{ui.esc(schedule_state(st_['state']))}</div></div>
        <div><div class="ra-note">{L('Next trading day', '')}</div><div class="mono">{st_['next_day']}</div></div>
        <div><div class="ra-note">{L('Last run', '')}</div><div class="mono">{ui.esc(last.get('date', '–')) if last else '–'}
        <span class="ra-note">{ui.esc(done)}</span></div></div>
      </div></div>""")
    b1, b2, _ = st.columns([1, 1, 3])
    if not on and b1.button(L("Turn on daily run", ""), type="primary", icon=":material/schedule:"):
        from pathlib import Path

        cfg = get_config()
        try:
            what = scheduler.install(Path.cwd(), a.log_file.parent / "scheduler.out",
                                     Path(cfg.source_path) if cfg.source_path else None)
        except RuntimeError as exc:
            st.error(str(exc))
        else:
            a.log(f"scheduler installed: {what}")
            st.success(what)
            st.rerun()
    if on and b2.button(L("Turn off", ""), icon=":material/schedule:"):
        st.info(scheduler.uninstall())
        st.rerun()
    H('<div class="ra-code">ai_trading_agent agents schedule --install</div>')
    log = a.recent_log(30)
    if log:
        with st.expander(L("Run log", "")):
            st.code("\n".join(log), language=None)


def _agent_detail(a, name: str, bench: pd.Series | None) -> None:
    from ai_trading_agent.journal import Journal

    spec = a.get(name)
    hist = a.equity_history(name)
    acct = a.account_state(name)
    t1, t2, t3, t4 = st.tabs([L("Performance", ""), L("Positions", ""), L("Orders", ""),
                              L("Decisions", "")])
    with t1:
        if hist.empty:
            st.info(L("No trading days yet. Press Run now or wait for the daily run.",
                      "。「」，。"))
        else:
            h = hist.copy()
            h["date"] = pd.to_datetime(h["date"])
            fig = go.Figure()
            x0 = pd.Timestamp(mc.prev_trading_day(date.fromisoformat(spec.created)))
            fig.add_trace(go.Scatter(x=[x0, *h["date"]], y=[spec.cash, *h["equity"]], name=spec.name,
                                     mode="lines+markers", line=dict(width=2.4, color=P["accent"]),
                                     marker=dict(size=6)))
            if bench is not None and len(bench):
                b = bench[bench.index >= x0]
                if len(b):
                    fig.add_trace(go.Scatter(x=b.index, y=b / b.iloc[0] * spec.cash, name="SPY", mode="lines+markers",
                                             line=dict(width=1.4, color=P["neutral"], dash="dot"),
                                             marker=dict(size=4)))
            fig.update_layout(**ui.plotly_layout(P, 320, L("Equity vs SPY (same start)", " vs SPY（）"),
                                                 xaxis=dict(tickformat="%b %d", gridcolor=P["line"],
                                                            dtick=86_400_000 if len(h) < 15 else None),
                                                 yaxis=dict(tickprefix="$", gridcolor=P["line"])))
            st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
    with t2:
        pos = acct.get("positions", {})
        if not pos:
            st.info(L("No positions.", "。"))
        else:
            px = load_quotes(tuple(sorted(pos)))
            rows = []
            for s, p in sorted(pos.items()):
                last = px.get(s, p["avg_cost"])
                rows.append({L("Symbol", ""): s, L("Shares", ""): p["qty"], L("Avg cost", ""): p["avg_cost"],
                             L("Last", ""): last, L("Value", ""): p["qty"] * last,
                             L("Gain", ""): last / p["avg_cost"] - 1 if p["avg_cost"] else 0.0})
            df = pd.DataFrame(rows)
            st.dataframe(df, hide_index=True, width="stretch", column_config={
                L("Avg cost", ""): st.column_config.NumberColumn(format="$%.2f"),
                L("Last", ""): st.column_config.NumberColumn(format="$%.2f"),
                L("Value", ""): st.column_config.NumberColumn(format="$%,.0f"),
                L("Gain", ""): st.column_config.NumberColumn(format="percent")})
            st.caption(L(f"Cash {ui.money(acct.get('cash'))}", f" {ui.money(acct.get('cash'))}"))
    jpath = a.dir(name) / "journal.db"
    with t3:
        orders = pd.DataFrame(Journal(jpath).recent_orders(200)) if jpath.is_file() else pd.DataFrame()
        if orders.empty:
            st.info(L("No orders yet.", "。"))
        else:
            st.dataframe(orders[["ts", "side", "symbol", "qty", "limit_price", "status", "tag", "reason"]],
                         hide_index=True, width="stretch")
    with t4:
        _decisions_tab(a, name)
    llm_text = {None: L("LLM as in the config", "LLM "), "off": L("no LLM", " LLM")}.get(
        spec.llm, f"🧠 {spec.llm}")
    st.caption(f"{spec.strategy} · {profile_name(spec.profile)} · {universe_name(spec.universe_label)} · "
               f"{L('start', '')} {ui.money(spec.cash)} · {L('since', '')} {spec.created} · {llm_text}"
               + (f" · {agent_note(spec)}" if spec.note else ""))
    c1, c2, c3, c4, c5, _ = st.columns([1, 1, 1, 1, 1, 1])
    if c1.button(L("Run now", ""), key=f"run_{name}", icon=":material/play_arrow:", type="primary"):
        if start_job("agents", lambda ctx, _n=name: run_agents(a, [_n], ctx), L(f"Run {name}", f" {name}")):
            st.rerun()  # the progress line sits at the top of the page
    if c2.button(L("Resume", "") if not spec.enabled else L("Pause", ""), key=f"pause_{name}",
                 icon=":material/pause:" if spec.enabled else ":material/play_circle:"):
        a.set_enabled(name, not spec.enabled)
        st.rerun()
    with c3.popover(L("Reset", ""), icon=":material/restart_alt:"):
        st.write(L("Start over with the starting cash and forget the history?", "，？"))
        if st.button(L("Yes, reset", ""), key=f"reset_{name}"):
            a.reset(name)
            st.rerun()
    with c5.popover(L("LLM", "LLM"), icon=":material/psychology:"):
        choice = llm_choice_inputs(f"llm_{name}", spec.llm)
        if st.button(L("Save", ""), key=f"llm_save_{name}", type="primary"):
            try:
                a.set_llm(name, choice)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.rerun()
        st.caption(L("OpenAI API needs OPENAI_API_KEY in your .env; a local model needs `ollama serve`; the plan "
                     "choices need that tool installed and logged in (`codex`, `gemini` or `agy`, `claude`).",
                     "OpenAI API  .env  OPENAI_API_KEY； `ollama serve`；"
                     "（`codex`、`gemini`  `agy`、`claude`）。"))
    with c4.popover(L("Delete", ""), icon=":material/delete:"):
        st.write(L("Delete this agent and its paper account?", "？"))
        if st.button(L("Yes, delete", ""), key=f"del_{name}", type="primary"):
            a.remove(name)
            st.rerun()


def _decisions_tab(a, name: str) -> None:
    rows = a.decisions(name, limit=150, with_prompts=True)
    if not rows:
        st.info(L("No signals yet.", "。"))
        return

    def verdict(rv):
        if not rv:
            return "–"
        if rv.get("adjustment") is None:
            return L("error", "")
        return "VETO" if rv.get("veto") else f"{rv['adjustment']:+.2f}"

    table = pd.DataFrame([{
        L("Time", ""): str(r["ts"])[:16].replace("T", " "), L("Symbol", ""): r["symbol"],
        L("Action", ""): ("🟢 " if r["action"] == "BUY" else "🔴 ") + i18n.t("action." + r["action"], LANG),
        L("Conviction", ""): float(r["strength"]), L("Passed risk check", ""): bool(r["accepted"]),
        "LLM": verdict(r.get("llm"))} for r in rows])
    legend((L("Conviction", ""), "conviction"), (L("Passed risk check", ""), "passed_risk"),
           ("LLM", "llm_review"))
    st.dataframe(table, hide_index=True, width="stretch", height=260, column_config={
        L("Conviction", ""): st.column_config.ProgressColumn(min_value=0.0, max_value=1.0, format="%.2f",
                                                               help=HQ("conviction")),
        L("Passed risk check", ""): st.column_config.CheckboxColumn(help=HQ("passed_risk"))})
    i = st.selectbox(L("How was this decision made?", "？"), range(len(rows)),
                     format_func=lambda k: f"{str(rows[k]['ts'])[:16].replace('T', ' ')} · {rows[k]['symbol']} · "
                                           f"{rows[k]['action']} · {rows[k]['strength']:.2f}",
                     key=f"why_{name}")
    _decision_view(rows[i])


def _decision_view(r: dict) -> None:
    rv = r.get("llm") or {}
    ok = bool(r["accepted"])
    setups = "".join(f'<span class="ra-chip">{ui.esc(i18n.setup(s, LANG))}</span>' for s in r["setups"])
    reasons = "".join(f"<li>{ui.esc(x)}</li>" for x in str(r["reason"]).split("; ") if x)
    check = (ui.pill(L("passed the risk check", ""), P["up"]) if ok else
             ui.pill(L("blocked by the risk manager", ""), P["warn"]))
    before = rv.get("strength_before")
    conv = (f"{before:.2f} → {r['strength']:.2f}" if before is not None and rv.get("adjustment") is not None
            else f"{r['strength']:.2f}")
    H(f"""<div class="ra-card" style="margin-top:6px">
      <div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center">
        <div><div class="ra-note">{ui.esc(str(r['ts'])[:19].replace('T', ' '))} UTC · run #{r['run_id']}</div>
        <div style="font-size:1.3rem;font-weight:800">{ui.esc(r['symbol'])} · {ui.esc(i18n.t('action.' + r['action'], LANG))}</div></div>
        <div>{check} {ui.pill(L('conviction ', ' ') + conv, P['accent'], dot=False)}</div>
      </div>
      <div class="ra-note" style="margin-top:12px">{L('1 · What the technical, earnings and news agents found', '1 · 、')}{Q("setups")}</div>
      <div class="ra-chips" style="margin-top:6px">{setups}</div>
      <ul style="margin:8px 0 0 18px;padding:0">{reasons}</ul>
      <div class="ra-note" style="margin-top:12px">{L('2 · Risk manager', '2 · ')}{Q("passed_risk")}</div>
      <div>{ui.esc(r['reject_reason']) if not ok else L('within the cash floor, position, sector and regime limits', '、、')}</div>
    </div>""")
    if not rv:
        st.caption(L("3 · No LLM review: the LLM only looks at buy candidates, and only for agents that have one.",
                     "3 ·  LLM ：LLM ， LLM。"))
        return
    H(f'<div class="ra-note" style="margin:14px 0 6px">{L("3 · LLM review board", "3 · LLM ")}{Q("llm_review")} · '
      f'{ui.esc(rv["model"])} · {rv["latency_ms"]} ms</div>')
    if rv.get("adjustment") is None:
        st.warning(f"{rv['model']}: {rv.get('error') or L('no usable answer', '')}")
    else:
        judge = (f'<b class="down">VETO</b> · {ui.esc(rv["veto_reason"])}' if rv.get("veto")
                 else f'{L("adjustment", "")} <b class="{ui.tone(rv["adjustment"])}">{rv["adjustment"]:+.2f}</b>')
        H(f"""<div class="ra-grid ra-g3">
          <div class="ra-card ra-bull"><div class="ra-note">{L('Bull analyst', '')}</div><div>{ui.esc(rv['bull'])}</div></div>
          <div class="ra-card ra-bear"><div class="ra-note">{L('Bear analyst', '')}</div><div>{ui.esc(rv['bear'])}</div></div>
          <div class="ra-card ra-judge"><div class="ra-note">{L('Risk judge', '')} · {judge}</div><div>{ui.esc(rv['summary'])}</div></div>
        </div>""")
    with st.expander(L("Prompt sent to the model", " prompt")):
        st.code((rv.get("system_prompt") or "") + "\n\n" + (rv.get("prompt") or ""), language=None, wrap_lines=True)
    with st.expander(L("Raw reply", "")):
        st.code(rv.get("raw") or rv.get("error") or "", language="json", wrap_lines=True)


def page_agents() -> None:
    a = arena()
    agents = a.load()
    head_l, head_r = st.columns([3, 2], vertical_alignment="bottom")
    H(where=head_l, markup=ui.section(L("Paper-trading agents", ""),
                           L("each agent is a strategy with its own simulated account",
                             "，"), Q("agents")))
    with head_r:
        b1, b2 = st.columns(2)
        with b1.popover(L("New agent", ""), icon=":material/add:", width="stretch"):
            _create_agent_form(a)
        if agents and b2.button(L("Run all now", ""), icon=":material/play_arrow:", type="primary",
                                width="stretch"):
            start_job("agents", lambda ctx: run_agents(a, None, ctx), L("Run all agents", ""))
    job, fresh = job_status("agents")
    if fresh:
        load_benchmark.clear()
        for r in job.result or []:
            (st.success if r.ok else st.error)(r.summary())
    if not agents:
        H(ui.empty("🤖", L("No agents yet", ""),
                         L("Start with four agents of different temperaments, or create your own from any strategy.",
                           "，。")))
        if st.button(L("Create 4 starter agents", " 4 "), type="primary", icon=":material/bolt:"):
            a.add_starters()
            st.rerun()
        _schedule_panel(a)
        return
    bench = load_benchmark("spy")
    rows = a.leaderboard(bench)
    best = rows[0]
    avg = sum(r["return"] for r in rows) / len(rows)
    traded = sum(1 for r in rows if r["ran_today"])
    first = min((r for r in rows if r["benchmark_return"] is not None), key=lambda r: str(r["created"]),
                default=None)  # the label says "since the first agent started": the oldest agent, not the leader
    bench_ret = first["benchmark_return"] if first else None
    H('<div class="ra-grid ra-g4">' + "".join([
        ui.kpi(L("Agents", ""), str(len(rows)), L(f"{traded} traded today", f" {traded} ")),
        ui.kpi(L("Leader", ""), ui.esc(best["name"]), f'<span class="{ui.tone(best["return"])}">'
               f'{ui.pct(best["return"], 2, True)}</span>'),
        ui.kpi(L("Average return", ""), ui.pct(avg, 2, True), L("all agents", ""), "", ui.tone(avg),
               info=Q("avg_return")),
        ui.kpi("SPY", ui.pct(bench_ret, 2, True), L("since the first agent started", ""), "",
               ui.tone(bench_ret), info=Q("spy_since")),
    ]) + "</div>")
    H(ui.section(L("Leaderboard", ""), L("ranked by return since start", ""), Q("agent_card")))
    H(_agent_cards(rows))
    H(ui.section(L("Agent details", "")))
    name = st.segmented_control(L("Agent", ""), [r["name"] for r in rows], default=rows[0]["name"],
                                label_visibility="collapsed")
    if name:
        _agent_detail(a, name, bench)
    H(ui.section(L("Schedule", ""), "", Q("schedule")))
    _schedule_panel(a)


def page_signals() -> None:
    from ai_trading_agent.strategy import list_strategies

    H(ui.section(L("Today's signals", ""),
                       L("what each strategy would buy or sell at today's prices", "、"),
                       Q("signals")))
    with st.container(border=True):
        c1, c2, c3 = st.columns([1.2, 1, 2])
        strat = c1.selectbox(L("Strategy", ""), list(list_strategies()), help=HQ("strategy"))
        profile = c2.selectbox(L("Risk profile", ""), list(PROFILE_PRESETS),
                               index=list(PROFILE_PRESETS).index("balanced"), format_func=profile_name,
                               help=HQ("profile"))
        extra = c3.text_input(L("Symbols (optional, comma separated)", "（，）"),
                              placeholder="NVDA, AAPL, COST",
                              help=L("Leave empty to scan the stock list in your config.", "。"))
        go_ = st.button(L("Run scan", ""), type="primary", icon=":material/radar:")
    if go_:
        from ai_trading_agent.strategy import load_strategy

        cfg = get_config(profile).model_copy(deep=True)
        syms = [s.strip().upper() for s in extra.split(",") if s.strip()] or None
        fetching = L("prices, the macro calendar and news", "、")
        try:
            strategy = load_strategy(strat, {})
        except Exception as exc:  # noqa: BLE001 - a broken strategy file is shown, not raised
            st.error(str(exc))
        else:
            def work(ctx, cfg=cfg, strategy=strategy, syms=syms):
                from ai_trading_agent.engine import TradingEngine

                ctx.report(message=fetching)
                market, signals, _ = TradingEngine(cfg, strategy=strategy).scan(syms)
                return {"market": market, "signals": signals}

            start_job("scan", work, L(f"Scan · {strat} · {profile_name(profile)}", f" · {strat} · {profile_name(profile)}"))
    job, _ = job_status("scan")
    if job is not None and job.ok:
        market, signals = job.result["market"], job.result["signals"]
        st.caption(job.label)
        H(f'<div style="margin:6px 0 10px">{ui.pill(regime_label(market.regime.value), ui.regime_color(market.regime.value, P))}</div>')
        if not signals:
            H(ui.empty("🧘", T("scan.none"), L("The agents only act on setups that pass every check.",
                                                       "，。")))
            return
        parts = {"technical": (L("Technical (TA)", "（TA）"), "technical"),
                 "fundamental": (L("Earnings", ""), "earnings"), "news": (L("News", ""), "news_part"),
                 "macro": (L("Macro", ""), "macro_part")}
        shown = [k for k in parts if any(k in (s.details or {}).get("components", {}) for s in signals)]
        df = pd.DataFrame([{
            L("Symbol", ""): s.symbol,
            L("Action", ""): ("🟢 " if s.action.value == "BUY" else "🔴 ") + i18n.t("action." + s.action.value, LANG),
            L("Conviction", ""): float(s.strength),
            **{parts[k][0]: (s.details or {}).get("components", {}).get(k) for k in shown},
            L("Setups", ""): ", ".join(i18n.setup(x, LANG) for x in s.setups[:3]),
            L("Why", ""): s.reason} for s in sorted(signals, key=lambda x: -x.strength)])
        bar = st.column_config.ProgressColumn
        legend((L("Conviction", ""), "conviction"), *[(parts[k][0], parts[k][1]) for k in shown],
               (L("Setups", ""), "setups"))
        st.dataframe(df, hide_index=True, width="stretch", column_config={
            L("Conviction", ""): bar(min_value=0.0, max_value=1.0, format="%.2f", help=HQ("conviction")),
            **{parts[k][0]: bar(min_value=0.0, max_value=1.0, format="%.2f", help=HQ(parts[k][1])) for k in shown},
            L("Setups", ""): st.column_config.TextColumn(help=HQ("setups")),
            L("Why", ""): st.column_config.TextColumn(width="large")})


def saved_ai_strategies() -> dict[str, str]:
    """Strategies kept by backtest_code (MCP) or ai_trading_agent lab --save: label -> file path."""
    from ai_trading_agent.lab import saved_strategies

    return {f"AI · {s['name']}": s["path"] for s in saved_strategies()}


def page_backtest() -> None:
    from ai_trading_agent.strategy import list_strategies

    strategies = list_strategies()
    saved = saved_ai_strategies()
    choices = [*strategies, *saved]
    H(ui.section(L("Backtest", ""), L("signals at the close, fills the next day, 5 bps slippage",
                                               "、、5 ")))
    with st.form("bt"):
        c1, c2, c3 = st.columns(3)
        strat = c1.selectbox(L("Strategy", ""), choices, help=HQ("strategy"))
        compare = c2.multiselect(L("Compare with", ""), choices, default=["buy_and_hold"], help=HQ("compare"))
        preset = c3.selectbox(L("Stock list", ""), UNIVERSES, help=HQ("universe"))
        d1, d2, d3, d4 = st.columns(4)
        start = d1.date_input(L("Start", ""), date(2018, 1, 1), help=HQ("dates"))
        end = d2.date_input(L("End", ""), date.today(), help=HQ("dates"))
        cash = d3.number_input(L("Initial cash", ""), value=100_000, step=10_000, help=HQ("cash"))
        profile = d4.selectbox(L("Risk profile", ""), list(PROFILE_PRESETS),
                               index=list(PROFILE_PRESETS).index("balanced"), format_func=profile_name,
                               help=HQ("profile"))
        custom = st.text_input(L("…or your own strategy file", "…"),
                               placeholder="/path/to/my_strategy.py:MyStrategy", help=HQ("own_file"))
        news = st.toggle(L("Replay news: each day sees only what was published before its close "
                           "(your news archive; the research headline files are not distributed)",
                           "：（；）"), value=False,
                         help=HQ("replay_news"))
        run = st.form_submit_button(L("Run backtest", ""), type="primary")
    if run:
        from ai_trading_agent.backtest.engine import Backtester
        from ai_trading_agent.data.prices import make_price_provider
        from ai_trading_agent.strategy import load_strategy
        from ai_trading_agent.utils import DiskCache

        bcfg = get_config(profile).model_copy(deep=True)
        bcfg.universe.preset = preset
        names = list(dict.fromkeys([custom.strip() or saved.get(strat, strat),
                                    *[saved.get(c, c) for c in compare if c != strat]]))
        reading = L("reading the news", "")
        steps = L("downloading prices and simulating", "")

        def work(ctx, bcfg=bcfg, names=names, start=start, end=end, cash=cash, news=news):
            cache = DiskCache(bcfg.data.cache_path)
            pit = None
            if news:
                from ai_trading_agent.news.history import NewsArchive, PointInTimeNews
                from ai_trading_agent.news.relevance import company_names

                ctx.report(0.0, reading)
                pit = PointInTimeNews(NewsArchive(bcfg.news.archive_path, bundled=bcfg.news.bundled), bcfg.news,
                                      bcfg.universe.resolve(), names=lambda s: company_names(s, cache))
                pit = pit if pit.symbols else None
            bt = Backtester(bcfg, make_price_provider(bcfg.data.price_source, cache, bcfg.data.csv_dir), news=pit)
            results = []
            for k, name in enumerate(names):
                ctx.report(k / len(names), f"{name} · {steps}")
                results.append(bt.run(load_strategy(name), start, end, initial_cash=cash,
                                      progress=lambda i, n, _k=k: ctx.report((_k + i / n) / len(names))))
            return {"results": results, "pit": pit}

        if start_job("backtest", work, L(f"Backtest · {names[0]} · {preset}", f" · {names[0]} · {preset}")):
            for key in ("bt_news_trade", "bt_news_sym", "bt_news_day"):
                st.session_state.pop(key, None)
    job, _ = job_status("backtest", stoppable=True)
    if job is None or not job.ok:
        if job is None:
            st.caption(L("Option strategies (aggressive_calls, wheel) are priced with Black-Scholes on modelled "
                         "volatility. The wheel needs about $1M on the megacap list.",
                         "（aggressive_calls、wheel） Black-Scholes 。wheel  megacap "
                         " 100 。"))
        return
    results, pit = job.result["results"], job.result["pit"]
    st.caption(job.label)
    from ai_trading_agent.backtest.metrics import drawdown_series

    bm = results[0].benchmark_metrics
    cards = []
    for i, r in enumerate([*results, None]):
        m = r.metrics if r else bm
        title = r.strategy if r else L("SPY buy & hold", "SPY ")
        q = (lambda k: Q(k)) if i == 0 else (lambda k: "")  # the ? buttons once, on the first card
        cards.append(f"""<div class="ra-card ra-kpi"><div class="label">{ui.esc(title)}</div>
          <div class="value {ui.tone(m.get('cagr'))}">{ui.pct(m.get('cagr'), 1)}</div>
          <div class="sub">{L('a year', '')}{q("cagr")}</div>
          <div class="stats" style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px;border-top:1px solid var(--line);padding-top:8px">
            <div><span class="ra-note">Sharpe{q("sharpe")}</span><div class="mono">{ui.num(m.get('sharpe'), 2)}</div></div>
            <div><span class="ra-note">{L('Max DD', '')}{q("max_dd")}</span><div class="mono down">{ui.pct(m.get('max_drawdown'), 1)}</div></div>
            <div><span class="ra-note">{L('Worst yr', '')}{q("worst_year")}</span><div class="mono">{ui.pct(m.get('worst_year'), 1)}</div></div>
          </div></div>""")
    H(f'<div class="ra-grid ra-g4">{"".join(cards)}</div>')
    log_y = st.toggle(L("Log scale", ""), value=False)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=results[0].benchmark.index, y=results[0].benchmark, name="SPY",
                             line=dict(color=P["neutral"], width=1.4, dash="dot")))
    colors = [P[k] for k in ("accent", "warn", "violet", "cyan", "up", "down")]
    for i, r in enumerate(results):
        fig.add_trace(go.Scatter(x=r.equity.index, y=r.equity, name=r.strategy,
                                 line=dict(width=2, color=colors[i % len(colors)])))
    fig.update_layout(**ui.plotly_layout(P, 400, T("bt.equity"), yaxis=dict(type="log" if log_y else "linear",
                                                                             gridcolor=P["line"])))
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
    fig = go.Figure()
    for i, r in enumerate(results):
        dd = drawdown_series(r.equity) * 100
        fig.add_trace(go.Scatter(x=dd.index, y=dd, name=r.strategy, fill="tozeroy",
                                 line=dict(width=1.2, color=colors[i % len(colors)])))
    fig.update_layout(**ui.plotly_layout(P, 240, T("bt.drawdown") + " %"))
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
    from ai_trading_agent.backtest.metrics import METRIC_LABELS, fmt_metric
    from ai_trading_agent.dashboard.glossary import metric_help

    rows = [{L("Metric", ""): label, **{r.strategy: fmt_metric(k, r.metrics.get(k)) for r in results},
             "SPY": fmt_metric(k, bm.get(k)), L("What it means", ""): metric_help(k, LANG)}
            for k, (label, _) in METRIC_LABELS.items() if any(k in r.metrics for r in results)]
    with st.expander(L("All metrics", "")):
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     column_config={L("What it means", ""): st.column_config.TextColumn(width="large")})
    with st.expander(T("bt.trades") + f" · {results[0].strategy}"):
        st.dataframe(results[0].trades.iloc[::-1], hide_index=True, width="stretch")
    for n in results[0].notes:
        st.caption("• " + n)
    news_seen_panel(results[0], pit)


def news_kpis(rep) -> None:
    """Score, confirmed and single-source stories and red flags of one news report."""
    H('<div class="ra-grid ra-g4">' + "".join([
        ui.kpi(T("news.score"), f"{rep.score:+.2f}", L("-1 bearish · +1 bullish", "-1  · +1 "), "",
               ui.tone(rep.score), info=Q("news_score")),
        ui.kpi(T("news.status.confirmed"), str(rep.confirmed), L("stories", ""), info=Q("confirmed")),
        ui.kpi(T("news.status.unconfirmed"), str(rep.unconfirmed), L("count 0.2 each", " 0.2"),
               info=Q("single_source")),
        ui.kpi(T("news.flags"), str(len(rep.red_flags_confirmed)),
               ", ".join(rep.red_flags_confirmed) or L("none confirmed", ""), "",
               "down" if rep.red_flags_confirmed else "muted", info=Q("red_flags")),
    ]) + "</div>")
    if rep.red_flags_unconfirmed:
        st.warning(f"{T('news.flags')} ({T('news.status.unconfirmed')}): {', '.join(rep.red_flags_unconfirmed)}")
    if rep.red_flags_denied:
        st.info(f"{T('news.flags')} ({T('news.denied')}): {', '.join(rep.red_flags_denied)}")


def story_legend() -> None:
    legend((L("Status", ""), "news_status"), (L("Sentiment", ""), "sentiment"), (L("Flags", ""), "red_flags"))


def story_columns() -> dict:
    """Column settings for a table of news stories, with ? help on the columns that need it."""
    col = st.column_config.TextColumn
    return {L("Headline", ""): col(width="large"), L("Status", ""): col(help=HQ("news_status")),
            L("Sentiment", ""): st.column_config.NumberColumn(help=HQ("sentiment")),
            L("Flags", ""): col(help=HQ("red_flags"))}


def news_seen_panel(r, pit) -> None:
    """What the backtest knew about one stock at one close: the news, its verdict, and what the strategy did."""
    from ai_trading_agent.dashboard import newsview as nv
    from ai_trading_agent.news.history import decision_time

    H(ui.section(L("News the backtest saw", ""),
                 L("each day sees only what was published before its close; orders fill the next day",
                   "；"), Q("news_seen")))
    if pit is None or not pit.symbols:
        st.caption(L("This run did not replay news. Turn on Replay news above and run it again.",
                     "。「」。"))
        return
    syms = pit.symbols
    seen = {}

    def count(sym: str, day) -> int:
        if (sym, day) not in seen:
            seen[(sym, day)] = len(pit.visible(sym, decision_time(day)))
        return seen[(sym, day)]

    picks = nv.trade_picks(r.trades, syms, LANG, count=count)
    ss = st.session_state
    if ss.get("bt_news_sym") not in syms:  # a new run: start at its latest trade that had news, else its latest
        first = next((v for v in picks.values() if count(*v)), next(iter(picks.values()), (syms[0], r.end)))
        ss.bt_news_sym, ss.bt_news_day = first
    ss.bt_news_day = min(max(ss.bt_news_day, r.start), r.end)

    def jump() -> None:
        hit = picks.get(ss.get("bt_news_trade") or "")
        if hit:
            ss.bt_news_sym, ss.bt_news_day = hit

    c1, c2, c3 = st.columns([2.4, 1, 1])
    if picks:
        c1.selectbox(L("Jump to a trade", ""), ["", *picks], key="bt_news_trade", on_change=jump,
                     format_func=lambda s: s or L("choose a trade…", "…"))
    sym = c2.selectbox(L("Stock", ""), syms, key="bt_news_sym")
    day = c3.date_input(L("Close of", ""), key="bt_news_day", min_value=r.start, max_value=r.end)
    cutoff = decision_time(day)
    items = pit.visible(sym, cutoff)
    hours = pit.cfg.lookback_hours
    note = L(f"At the close of {day:%Y-%m-%d} ({cutoff.astimezone(mc.NY):%H:%M} New York) the backtest had seen "
             f"{len(items)} items about {sym} from the previous {hours} hours.",
             f"{day:%Y-%m-%d} （ {cutoff.astimezone(mc.NY):%H:%M}）， {hours}  {sym} "
             f" {len(items)} 。")
    if not mc.is_trading_day(day):
        note += L(" The market was closed that day, so no decision was made.", " ，。")
    st.caption(note)
    orders = nv.orders_from(r.trades, sym, day)
    if len(orders):
        st.markdown(L("**What the strategy did** (filled the next trading day)", "****（）"))
        heads = {"date": L("date", ""), "symbol": L("symbol", ""), "side": L("side", ""),
                 "qty": L("qty", ""), "price": L("price", ""), "reason": L("reason", "")}
        st.dataframe(orders.rename(columns=heads), hide_index=True, width="stretch")
    rep = pit.report(sym, day)
    if rep is None:
        st.info(L("Nothing about this stock was published in that window.", "。"))
        return
    news_kpis(rep)
    story_legend()
    st.dataframe(pd.DataFrame(nv.story_rows(rep, LANG)), hide_index=True, width="stretch",
                 column_config=story_columns())
    if rep.off_topic:
        st.caption(L(f"{rep.off_topic} headlines about other companies or the market were ignored.",
                     f" {rep.off_topic} 。"))


def page_news() -> None:
    cfg = get_config()
    H(ui.section(T("news.title"), L("a story counts when two independent outlets, the company's own release or its SEC "
                                    "filing carry it; only the company's 8-K, or its release confirming earlier "
                                    "reports, can force a sale",
                                    "、 SEC ；"
                                    " 8-K ，，")))
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    sym = c1.text_input(L("Symbol", ""), "AAPL").strip().upper()
    if c2.button(L("Fetch news", ""), type="primary", width="stretch", icon=":material/newspaper:") and sym:
        def work(ctx, sym=sym, cfg=cfg):
            from ai_trading_agent.news.relevance import company_names
            from ai_trading_agent.news.sources import NewsCollector
            from ai_trading_agent.news.verify import analyze_news
            from ai_trading_agent.utils import DiskCache

            ctx.report(message="Finviz + RSS + SEC")
            cache = DiskCache(cfg.data.cache_path)
            col = NewsCollector((["finviz"] if cfg.news.finviz else []) + cfg.news.feeds, cache,
                                cfg.data.contact_email, cfg.news.request_interval)
            return analyze_news(sym, col.collect(sym, cfg.news.lookback_hours), cfg.news, sources=col.last_status,
                                names=company_names(sym, cache))

        start_job("news", work, L(f"News · {sym}", f" · {sym}"))
    job, _ = job_status("news")
    if job is None or not job.ok:
        return
    rep = job.result
    st.caption(job.label)
    news_kpis(rep)
    story_legend()
    st.dataframe(pd.DataFrame([{
        L("Status", ""): ("✅ " if c.status.value != "UNCONFIRMED" else "· ") + T("news.status." + c.status.value.lower())
        + (" · " + T("news.denial") if c.denial else ""),
        L("Sentiment", ""): round(c.sentiment, 2), L("Headline", ""): c.headline,
        L("Publishers", ""): ", ".join(c.publishers[:5]),
        L("Flags", ""): ", ".join(c.live_flags)
        + (f" ({T('news.denied')}: {', '.join(c.cleared_flags)})" if c.cleared_flags else "")}
        for c in rep.top(60)]), hide_index=True, width="stretch", column_config=story_columns())
    st.caption(T("news.sources") + ": " + ", ".join(f"{k} {v}" for k, v in rep.sources.items())
               + (L(f" · {rep.off_topic} headlines about other companies or the market were ignored",
                    f" ·  {rep.off_topic} ") if rep.off_topic else ""))


def page_account() -> None:
    cfg = get_config()
    H(ui.section(L("Broker account", ""), L(f"broker: {cfg.broker.name}", f"：{cfg.broker.name}")))
    if st.button(L("Load account", ""), icon=":material/account_balance_wallet:", type="primary"):
        from ai_trading_agent.brokers import make_broker

        try:
            b = make_broker(cfg.broker.name, **cfg.broker.options)
            b.connect()
            acct, pos = b.account(), b.positions()
            b.close()
        except Exception as exc:
            st.error(str(exc))
        else:
            eq = acct.equity or 1.0
            cv = sum(p.market_value for p in pos if p.symbol == cfg.universe.cash_vehicle)
            tr = sum(p.market_value for p in pos if p.symbol == cfg.universe.treasury_symbol)
            stocks = sum(p.market_value for p in pos) - cv - tr
            floor = cfg.risk_profile().cash_floor
            cash_ratio = (acct.cash + cv) / eq
            H('<div class="ra-grid ra-g4">' + "".join([
                ui.kpi(T("account.equity"), ui.money(acct.equity), acct.account_id, info=Q("equity")),
                ui.kpi(T("account.cash_total"), ui.pct(cash_ratio, 1), f"{T('account.floor')} {ui.pct(floor, 0)}", "",
                       "up" if cash_ratio >= floor else "down", info=Q("cash_floor")),
                ui.kpi(T("account.stocks"), ui.pct(stocks / eq, 1), f"{len(pos)} {L('positions', '')}",
                       info=Q("stocks")),
                ui.kpi(T("account.treasury"), ui.pct(tr / eq, 1), cfg.universe.treasury_symbol, info=Q("treasury")),
            ]) + "</div>")
            c1, c2 = st.columns([1, 2])
            with c1:
                fig = go.Figure(go.Pie(labels=[T("account.cash"), "T-bills", T("account.treasury"), T("account.stocks")],
                                       values=[max(acct.cash, 0), cv, tr, max(stocks, 0)], hole=0.62, sort=False,
                                       marker=dict(colors=[P["neutral"], P["cyan"], P["violet"], P["accent"]])))
                fig.update_layout(**ui.plotly_layout(P, 280, showlegend=True))
                st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})
            with c2:
                st.dataframe(pd.DataFrame([{L("Symbol", ""): p.symbol, L("Shares", ""): p.qty,
                                            L("Price", ""): p.market_price, L("Value", ""): p.market_value,
                                            L("Weight", ""): p.market_value / eq,
                                            L("Gain", ""): p.unrealized_pct} for p in pos]),
                             hide_index=True, width="stretch", column_config={
                        L("Value", ""): st.column_config.NumberColumn(format="$%,.0f"),
                        L("Weight", ""): st.column_config.NumberColumn(format="percent"),
                        L("Gain", ""): st.column_config.NumberColumn(format="percent")})
    from ai_trading_agent.journal import Journal

    H(ui.section(L("Journal", ""), L("every run, decision and order of `ai_trading_agent run`",
                                                  "`ai_trading_agent run` 、")))
    j = Journal()
    runs = pd.DataFrame(j.recent_runs(50))
    if runs.empty:
        H(ui.empty("📒", L("No runs yet", ""),
                         L("Try `ai_trading_agent run --dry-run`, or use the agents page.",
                           " `ai_trading_agent run --dry-run`，。")))
        return
    st.dataframe(runs, hide_index=True, width="stretch")
    st.dataframe(pd.DataFrame(j.recent_orders(200)), hide_index=True, width="stretch")


def _step(state: str, title: str, body: str) -> str:
    """One line of the phone checklist: state is ok, todo or off."""
    color, mark = {"ok": ("up", "✓"), "todo": ("warn", "!"), "off": ("faint", "·")}[state]
    return (f'<div style="display:flex;gap:12px;padding:10px 0;border-bottom:1px solid var(--line)">'
            f'<div style="flex:none;width:24px;height:24px;border-radius:50%;display:grid;place-items:center;'
            f'font-weight:800;font-size:.8rem;color:var(--{color});border:1px solid var(--{color})">{mark}</div>'
            f'<div><div style="font-weight:650">{ui.esc(title)}</div>'
            f'<div class="ra-note" style="margin-top:2px">{body}</div></div></div>')


def page_phone() -> None:
    from ai_trading_agent import phone

    port = int(os.environ.get("ai_trading_agent_DASHBOARD_PORT") or st.get_option("server.port") or 8501)
    H(ui.section(L("Phone access", ""),
                 L("the dashboard keeps running here; your phone opens it at home or away",
                   "，、")))
    if not phone.GATE["active"]:
        st.warning(L('Phone access needs Streamlit 1.59 or newer. Run `pip install -U "streamlit>=1.59"` and start '
                     "`ai_trading_agent dashboard` again.",
                     ' Streamlit 1.59 。 `pip install -U "streamlit>=1.59"`，'
                     " `ai_trading_agent dashboard`。"))
        return
    if not phone.is_local_session(st.context.headers):
        st.info(L("This page opens only on the computer that runs the dashboard.", "。"))
        return
    on = phone.enabled()
    want = st.toggle(L("Let my phone in with an access code", ""), value=on,
                     help=L("Off: only this computer opens the dashboard. On: a phone logs in once with the code below "
                            "and stays logged in for 180 days.",
                            "：。：， 180 。"))
    if want != on:
        phone.set_enabled(want)
        st.rerun()
    if not on:
        H(ui.empty("📱", L("Phone access is off", ""),
                   L("Only this computer can open the dashboard. Turn it on above, and your phone logs in once with "
                     "an access code. It reaches this computer through Tailscale, a free private network for your "
                     "own devices, so nothing is opened to the internet.",
                     "。，。 Tailscale"
                     "（），。")))
        return

    ts = phone.tailscale_status(port)
    url = phone.phone_url(port, ts)
    lan = phone.lan_url(port)
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        code = phone.access_code()
        qr = phone.qr_data_uri(phone.login_link(url)) if url else ""
        qr_html = (f'<img src="{qr}" alt="QR" style="width:100%;max-width:230px;border-radius:12px;display:block;'
                   f'margin:14px auto 6px">' if qr else "")
        where = (f'<div class="ra-note" style="text-align:center;word-break:break-all">{ui.esc(url)}</div>' if url else
                 '<div class="ra-note" style="text-align:center;margin-top:12px">'
                 + L("The QR code appears once the phone has an address (steps on the right).",
                     "（），。") + "</div>")
        H(f'<div class="ra-card" style="text-align:center"><div class="ra-note" style="text-transform:uppercase;'
          f'letter-spacing:.08em;font-weight:700">{L("Access code", "")}</div>'
          f'<div class="mono" style="font-size:2rem;font-weight:700;letter-spacing:.12em;margin-top:6px">{code}</div>'
          f'{qr_html}{where}</div>')
        if qr:
            st.caption(L("Scan it with the phone's camera: the dashboard opens and logs in by itself.",
                         "：。"))
        if ts.get("funnel"):
            st.warning(L("Tailscale Funnel is on for this address, so it opens from the internet too. The access code "
                         "still protects it.", " Tailscale Funnel，。。"))

    with right:
        if phone.in_container():
            s1 = _step("todo", L("Tailscale on the computer, not in the container", "Tailscale ，"),
                       L("Install and log in to Tailscale on the computer that runs Docker, then run there: ",
                         " Docker  Tailscale，：")
                       + f"<code>tailscale serve --bg --https=443 http://127.0.0.1:{port}</code>")
        elif not ts["installed"]:
            s1 = _step("todo", L("Tailscale on this computer", " Tailscale"),
                       L(f'Not installed. <a href="{phone.TS_DOWNLOAD}" target="_blank">Download it</a> and log in.',
                         f'。<a href="{phone.TS_DOWNLOAD}" target="_blank"></a>。'))
        elif not ts["running"]:
            s1 = _step("todo", L("Tailscale on this computer", " Tailscale"),
                       L("Installed but not running: open Tailscale and log in, then reload this page.",
                         "： Tailscale ，。"))
        else:
            s1 = _step("ok", L("Tailscale on this computer", " Tailscale"),
                       L("Running", "") + (f" · <span class='mono'>{ui.esc(ts['dns'])}</span>" if ts["dns"] else ""))
        if ts["serve"]:
            s2 = _step("ok", L("An https address for the dashboard", " HTTPS "),
                       f"<span class='mono'>{ui.esc(ts['url'])}</span>")
        else:
            s2 = _step("todo" if ts["running"] else "off", L("An https address for the dashboard", " HTTPS "),
                       L("Press the button below. It runs ", "。 ")
                       + f"<code>{ui.esc(' '.join(phone.serve_command(port, exe='tailscale')))}</code>"
                       + L(", which forwards an address only your own devices can open to this dashboard.",
                           "，。"))
        s3 = _step("off", L("Tailscale on the phone", " Tailscale"),
                   L("From the App Store or Google Play, logged in to the same account.",
                     " App Store  Google Play ，。"))
        s4 = _step("off", L("Scan the QR code", ""),
                   L("With the phone's camera. It logs in by itself; or open the address and type the code.",
                     "，；。"))
        s5 = _step("off", L("Add it to the home screen", ""),
                   L("iPhone: Safari → Share → Add to Home Screen. Android: Chrome → ⋮ → Add to Home screen. It then "
                     "opens full screen, like an app.",
                     "iPhone：Safari →  → ；Android：Chrome → ⋮ → 。 App 。"))
        H(f'<div class="ra-card" style="padding:6px 18px">{s1}{s2}{s3}{s4}{s5}</div>')
        if ts["running"] and not ts["serve"]:
            if st.button(L("Turn on the https address", " HTTPS "), type="primary", icon=":material/lock:"):
                with st.spinner(L("Asking Tailscale…", " Tailscale…")):
                    res = phone.tailscale_serve(port, True)
                if res.get("ok"):
                    st.rerun()
                elif res.get("error") == "enable_https":
                    st.warning(L(f"Tailscale needs HTTPS turned on for your tailnet first: open [this link]({res['link']}), "
                                 "press Enable, then press the button again.",
                                 f"Tailscale  tailnet  HTTPS：[]({res['link']})， Enable，"
                                 "。"))
                elif res.get("error") == "busy":
                    st.error(L(f"Port 443 of this computer already forwards to {res.get('busy')}.",
                               f" 443  {res.get('busy')}。"))
                else:
                    st.error(res.get("output") or res.get("error") or "tailscale serve failed")
        elif ts["serve"]:
            if st.button(L("Turn off the https address", " HTTPS "), icon=":material/link_off:"):
                phone.tailscale_serve(port, False)
                st.rerun()
        if lan:
            st.caption(L(f"Same Wi-Fi without Tailscale: {lan} (plain http; anyone on the Wi-Fi can see the traffic).",
                         f" Wi-Fi、 Tailscale：{lan}（ http， Wi-Fi ）。"))
        else:
            st.caption(L("Only on the same Wi-Fi, without Tailscale: start it with `ai_trading_agent dashboard --host 0.0.0.0`.",
                         " Wi-Fi 、 Tailscale： `ai_trading_agent dashboard --host 0.0.0.0` 。"))

    H(ui.section(L("Keep it safe", ""), L("the code, the phones that logged in, and this computer",
                                             "、")))
    b1, b2, b3 = st.columns(3, vertical_alignment="center")
    with b1:
        if st.button(L("New access code", ""), icon=":material/autorenew:", width="stretch",
                     help=L("A new code; every phone has to log in again.", "；。")):
            phone.new_access_code()
            st.rerun()
    with b2:
        if st.button(L("Sign out every phone", ""), icon=":material/logout:", width="stretch",
                     help=L("The code stays the same.", "。")):
            phone.sign_out_all()
            st.toast(L("Every phone is logged out.", "。"))
    with b3:
        if phone.keep_awake_supported():
            awake = st.toggle(L("Keep this computer awake", ""), value=phone.keep_awake_wanted(),
                              help=L("While phone access is on and the dashboard runs, the computer does not go to "
                                     "sleep when idle. Closing a laptop's lid still puts it to sleep.",
                                     "、，。。"))
            if awake != phone.keep_awake_wanted():
                phone.set_keep_awake(awake)
                st.rerun()
    H('<div class="ra-note" style="margin-top:14px">' + L(
        "A phone logs in once and stays logged in for 180 days, renewed while you use it. Five wrong codes from one "
        "device make it wait 10 minutes; twenty from anywhere pause every login for 15 minutes. This page opens only "
        "on this computer. The same controls are in the terminal: <code>ai_trading_agent phone</code>.",
        " 180 ，。 5  10 ； 20 ，"
        " 15 。。：<code>ai_trading_agent phone</code>。") + "</div>")


def _phone_enabled() -> bool:
    from ai_trading_agent import phone

    return phone.enabled()


def phone_page_shown() -> bool:
    from ai_trading_agent import phone

    return not phone.GATE["active"] or phone.is_local_session(st.context.headers)


# ------------------------------------------------------------------------------------------ layout
pages = [
    st.Page(page_market, title=L("Market", ""), icon=":material/monitoring:", default=True),
    st.Page(page_agents, title=L("Agents", ""), icon=":material/smart_toy:", url_path="agents"),
    st.Page(page_signals, title=L("Signals", ""), icon=":material/radar:", url_path="signals"),
    st.Page(page_backtest, title=L("Backtest", ""), icon=":material/query_stats:", url_path="backtest"),
    st.Page(page_news, title=L("News", ""), icon=":material/newspaper:", url_path="news"),
    st.Page(page_account, title=L("Account", ""), icon=":material/account_balance_wallet:", url_path="account"),
]
ON_PHONE = not phone_page_shown()
if not ON_PHONE:
    pages.append(st.Page(page_phone, title=L("Phone", ""), icon=":material/smartphone:", url_path="phone"))
nav = st.navigation(pages, position="top")
PAGE_BY_PATH = {p.url_path: p for p in pages}

top_l, top_r = st.columns([5, 1.3], vertical_alignment="center")
H(where=top_l, markup=ui.brand(T("app.name"), L("Macro-aware, risk-first trading agents for US stocks · paper trading first",
                                      "、 · ")))
with top_r:
    choice = st.segmented_control("lang", ["English", ""], default="" if LANG == "zh" else "English",
                                  label_visibility="collapsed", key="lang_switch")
    if choice and (choice == "") != (LANG == "zh"):
        st.session_state.lang = "zh" if choice == "" else "en"
        st.rerun()

jobs_banner(nav.url_path)
nav.run()
H(f'<div class="ra-note" style="margin-top:40px;text-align:center">{ui.esc(T("disclaimer"))} · '
        f'<a href="https://github.com//ai-trading-agent" target="_blank">GitHub</a>'
        + (f' · <a href="/logout" target="_self">{L("Log out of this phone", "")}</a>'
           if ON_PHONE and _phone_enabled() else "")
        + '</div>')