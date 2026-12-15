# Web design handoff brief

Use this to hand the dashboard UI to an external model (Gemini / Antigravity /
Claude). Paste the whole file. The output is integrated and verified here, so the
model only has to write the page.

---

## What you are designing

A single static HTML page: a US equity market dashboard for an open-source
project called **AI Trading Agent**. It is generated once per trading day by a
Python script and published on GitHub Pages. No framework, no build step, no
external JS except one plotly CDN script that is already in the file.

**Audience:** US retail traders and developers who land here from a GitHub repo
or a search result. They judge the project by this page in about four seconds.

## Hard constraints

1. **One file.** Inline `<style>`. No React, no Tailwind CDN, no npm.
2. **No external requests** except the existing plotly CDN script tag.
3. **Python f-string template.** The generator uses `{{` and `}}` for literal
   braces, so any CSS brace you write must be doubled. Keep all `{d["..."]}`
   placeholders that already exist.
4. **Dark only.** No light theme.
5. **Mobile usable** at 390 px wide.
6. **Accessibility:** body text contrast at least 4.5:1, no text baked into
   images, `prefers-reduced-motion` respected for any animation.
7. **Performance:** total inline CSS under 30 KB, no layout shift on load.

## Design tokens (use these exact values)

```
--bg        #05080f
--panel     rgba(15,23,37,.72)
--line      rgba(38,60,92,.75)
--text      #e6edf7
--muted     #8ba0bd
--accent    #38bdf8   (cyan)
--accent-2  #a78bfa   (violet)
--up        #4ade80
--down      #ff8080
--warn      #fbbf24
```

Background treatment that already works: three fixed radial gradients over the
base colour (cyan top-left, violet top-right, cyan bottom) at 8 to 14 percent
alpha. Keep something equivalent.

## Data the page already has

```python
d = {
  "as_of": "2026-12-11",          # last trading day
  "built": "2026-12-13 14:03 UTC",
  "regime": "MIXED",              # RISK-ON | RISK-OFF | MIXED
  "note": "No edge in either direction...",
  "vix": 23.2, "term": 0.96, "fear": 41, "breadth": 36, "risk": 64,
  "credit_z": -1.8, "spy": 705.29, "spy_vs200": -3.9,
  "sectors": [{"sym":"XLK","name":"Technology","d1":1.21,"m1":-10.2,"vs200":-4.3}, ...11 items],
  "tape":    [{"sym":"SPY","name":"S&P 500","d1":0.25,"last":705.29}, ...9 items],
  "spark":   {"vix":[22.1, ...60 points], "spy":[701.2, ...60 points]},
}
rows = [{"symbol":"META","score":0.68,"close":687.34,"momentum_3m":0.034,
         "momentum_6m":0.214,"volatility":0.493}, ...12 items]
```

## What the page must show

1. **Regime** — the single most important element. A visitor must know
   risk-on / risk-off / mixed within one second. Colour-coded, with the note.
2. **Two gauges** — fear and greed (0-100), risk posture (0-100 stress).
3. **Five meters** — VIX, VIX/VIX3M, breadth above EMA200, credit stress z,
   SPY vs EMA200.
4. **Sector heat map** — 11 ETFs, green up, red down, intensity by magnitude,
   each cell showing today, one month and distance from EMA200.
5. **Ticker tape** — indices, VIX, credit, gold, dollar, marching horizontally.
6. **Factor shortlist table** — symbol, score with a bar, close, 3M, 6M, vol.
7. **Two plotly charts** — S&P 500 against EMA50/EMA200, and VIX against VIX3M.
8. **Footer** — "research tooling, not investment advice", data source, source link.

## What "premium" means here

Judged against crypto trading terminals and Bloomberg-adjacent dashboards. What
reads as premium:

- Dense but calm: many small panels, generous inner padding, one accent colour used sparingly.
- Depth without noise: soft inner glow, 1 px low-contrast borders, no drop shadows on text.
- Numbers are typographic: `font-variant-numeric: tabular-nums`, tight letter spacing on large figures.
- Motion is subtle and slow: 40 s marquees, 300 ms hovers, nothing bouncing.
- Every panel has a tiny uppercase label at 11 px with 0.16em letter spacing.

What reads as cheap and must be avoided:

- Emoji as icons, rainbow gradients, heavy glows on text, centre-aligned paragraphs,
  rounded corners above 18 px, more than two accent colours, skeleton shimmer,
  "AI generated" illustrations, stock photos.

## Ask

Rewrite the layout so it looks like a product a fund would pay for, using only
the data above. Return the complete HTML file. Keep the plotly chart HTML blocks
where they are (`{chart_html}`) and keep every `{d["..."]}` placeholder intact.
