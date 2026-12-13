"""What each number, column and control on the dashboard means: shown in the ? popups.

Every entry says what it is, how it is calculated (from the code, with the default settings of the balanced
profile) and how to use it, in English and Chinese. Lines starting with "- " become a list; `text` in
backticks is shown as code.
"""

from __future__ import annotations

HEADINGS = {"en": ("What it is", "How it is calculated", "How to use it"), "zh": ("", "", "")}


def _e(en: tuple[str, str, str, str], zh: tuple[str, str, str, str]) -> dict[str, dict[str, str]]:
    keys = ("title", "what", "how", "use")
    return {"en": dict(zip(keys, en, strict=True)), "zh": dict(zip(keys, zh, strict=True))}


GLOSSARY: dict[str, dict[str, dict[str, str]]] = {
    # ------------------------------------------------------------------------------------------- market
    "regime": _e((
        "Market regime",
        "The market's state in one word. It decides what the agents may do today (sizes for the balanced "
        "profile):\n"
        "- RISK_ON: buy pullbacks, oversold dips, quality dips and trend entries (breakouts only on the aggressive "
        "profile); full size.\n"
        "- NEUTRAL: buy pullbacks to EMA50/100/200, oversold dips and quality dips; 75% size.\n"
        "- UNCERTAIN: hold; buy only at EMA100 or EMA200, when deeply oversold, or quality dips; half size.\n"
        "- RISK_OFF: hold; buy only at EMA200 or quality dips; 35% size.\n"
        "In UNCERTAIN and RISK_OFF nothing is sold except emergency exits (the hard stop, or a disaster the "
        "company itself confirms).",
        "Checked every day; the first rule that matches wins:\n"
        "- RISK_OFF: VIX at 30 or more; or SPY below its EMA200 together with VIX above VIX3M, credit stress "
        "(high-yield bonds lagging Treasuries, z-score -2 or lower) or fear & greed at 15 or less.\n"
        "- UNCERTAIN: an FOMC, CPI or jobs-report window is open, VIX at 20 or more, VIX/VIX3M at 0.97 or more, "
        "fear & greed at 35 or less, or SPY in a downtrend (below EMA200, with EMA50 under EMA200).\n"
        "- RISK_ON: SPY above a rising EMA50 that is above EMA200, VIX under 20, and at least 55% of the 11 sector "
        "ETFs above their EMA200.\n"
        "- Otherwise NEUTRAL.\n"
        "It turns riskier at once, but safer only after two days in a row (or as soon as an event window ends).",
        "The chips under it list the readings behind today's call. A worse regime is not a signal to sell: the "
        "agents stop selling and buy only at strong support, so expect fewer and smaller buys.",
    ), (
        "",
        "，（）：\n"
        "- RISK_ON（）：、、（）；。\n"
        "- NEUTRAL（）： EMA50/100/200、； 75%。\n"
        "- UNCERTAIN（）：， EMA100、EMA200、；。\n"
        "- RISK_OFF（）：， EMA200 ； 35%。\n"
        "，（，），。",
        "，：\n"
        "- ：VIX ≥ 30； SPY  EMA200，：VIX  VIX3M、（，"
        "z  ≤ -2）、 ≤ 15。\n"
        "- ： FOMC、CPI ，VIX ≥ 20，VIX/VIX3M ≥ 0.97， ≤ 35， SPY "
        "（ EMA200 ， EMA50  EMA200）。\n"
        "- ：SPY  EMA50 、EMA50  EMA200 ，VIX < 20， 11  ETF  55%  "
        "EMA200。\n"
        "- 。\n"
        "；（）。",
        "。：，，、"
        "。",
    )),
    "fear_greed": _e((
        "Fear & greed (computed)",
        "A 0 to 100 gauge of the market's mood: 0 is extreme fear, 100 extreme greed. This app computes it from "
        "free market data. The CNN number under the gauge is CNN's own index, shown for comparison only.",
        "The average of six parts (at least three needed). Each part is scored 0 to 100 by where today's value "
        "sits within the past year:\n"
        "- momentum: SPY against its 125-day average\n"
        "- breadth: the share of the 11 sector ETFs above their EMA200\n"
        "- volatility: VIX against its 50-day average (high VIX counts as fear)\n"
        "- VIX term structure: VIX ÷ VIX3M (high counts as fear)\n"
        "- safe havens: SPY's 20-day return minus long Treasuries' (TLT)\n"
        "- junk bonds: high-yield bonds (HYG) minus Treasuries (IEF) over 20 days\n"
        "Labels: under 25 extreme fear, 25 to 45 fear, 45 to 55 neutral, 55 to 75 greed, over 75 extreme greed.",
        "Fear makes dip buys more attractive: for dip setups the macro part of conviction uses "
        "(100 - fear & greed) ÷ 100 when that is higher. At 35 or below the regime is at least UNCERTAIN; at 15 or "
        "below with SPY under its EMA200 it is RISK_OFF.",
    ), (
        "（）",
        "0  100 ：0 ，100 。。 CNN  "
        "CNN ，。",
        "（）。， 0  100 ：\n"
        "- ：SPY  125 \n"
        "- ：11  ETF  EMA200 \n"
        "- ：VIX  50 （VIX ）\n"
        "- VIX ：VIX ÷ VIX3M（）\n"
        "- ：SPY 20 （TLT）\n"
        "- ：（HYG）（IEF） 20 \n"
        "：25 ，25  45 ，45  55 ，55  75 ，75 。",
        "：， (100 - ) ÷ 100（）。≤ 35 "
        "；≤ 15  SPY  EMA200 。",
    )),
    "vix": _e((
        "VIX",
        "The CBOE Volatility Index: how much the S&P 500 is expected to move over the next 30 days, read from "
        "option prices. It rises when investors pay up for protection, which is why it is called the fear index.",
        "The latest close of ^VIX from Yahoo Finance. The word on the card: calm under 20, elevated from 20 to 30, "
        "stress at 30 or more. The small line shows the last 120 days.",
        "VIX at 20 or more makes the regime at least UNCERTAIN, and 30 or more makes it RISK_OFF. It is also the "
        "largest part of the risk score (up to 35 of 100 points).",
    ), (
        "VIX ",
        "：、 500  30 。"
        "，。",
        "Yahoo Finance  ^VIX 。：20 ，20  30 ，30 。 120 。",
        "VIX ≥ 20 ，≥ 30 。（100  35 ）。",
    )),
    "vix_term": _e((
        "VIX / VIX3M",
        "Short-term fear divided by three-month fear, the VIX term structure. Normally it is below 1 (contango): "
        "protection further out costs more. Above 1 (backwardation) means fear is acute right now.",
        "The latest close of ^VIX divided by the latest close of ^VIX3M.",
        "At 0.97 or more the regime is UNCERTAIN; at 1.0 or more with SPY below its EMA200 it is RISK_OFF. It adds "
        "up to 15 points to the risk score as it rises from 0.85 to 1.10.",
    ), (
        "VIX ",
        "。 1（）：。 1（）。",
        "^VIX  ^VIX3M 。",
        "≥ 0.97 ；≥ 1.0  SPY  EMA200 。 0.85  1.10 ， 15 。",
    )),
    "breadth": _e((
        "Sector breadth",
        "How broad the market's strength is: the share of the 11 S&P sector ETFs (XLK, XLF, XLE, XLV and the rest) "
        "that close above their 200-day EMA.",
        "Sectors above their EMA200 ÷ sectors with enough history (at least three needed).",
        "RISK_ON needs at least 55%. A rally carried by a few sectors is fragile. Low breadth adds up to 10 points "
        "to the risk score and pulls fear & greed down.",
    ), (
        "",
        "：11  ETF（XLK、XLF、XLE、XLV ）， 200  EMA 。",
        " EMA200  ÷ （）。",
        " 55%。。 10 ，。",
    )),
    "risk_score": _e((
        "Risk score",
        "One stress number for the whole market, from 0 (calm) to 100 (stress). It sums up the same readings the "
        "regime uses.",
        "- VIX: up to 35 points, rising from VIX 12 to 40\n"
        "- VIX/VIX3M: up to 15, from 0.85 to 1.10\n"
        "- trend: 20 if SPY is below its EMA200, 10 if it is only below its EMA50\n"
        "- breadth: up to 10, the share of sectors below their EMA200\n"
        "- credit: up to 10 as high-yield bonds lag Treasuries (z-score from 0 to -3)\n"
        "- events: up to 10, the weight of an open event window (FOMC 1.0, CPI 0.8, jobs report 0.7)",
        "It is for you to read: the trading rules use the regime, not this score. A score that keeps rising often "
        "comes before the regime turns.",
    ), (
        "",
        "，0（） 100（）。。",
        "- VIX： 35 ，VIX  12  40 \n"
        "- VIX/VIX3M： 15 ， 0.85  1.10\n"
        "- ：SPY  EMA200  20 ， EMA50  10 \n"
        "- ： 10 ， EMA200 \n"
        "- ： 10 ，（z  0  -3）\n"
        "- ： 10 ，（FOMC 1.0、CPI 0.8、 0.7）",
        "：，。，。",
    )),
    "spy_trend": _e((
        "SPY and its EMA200",
        "The S&P 500 ETF's last close, and how far it is above or below its 200-day exponential moving average, the "
        "line many traders use to tell a bull market from a bear market.",
        "close ÷ EMA200 - 1. An EMA weights recent days more than a plain moving average.",
        "Several RISK_OFF rules only apply below EMA200, and RISK_ON needs SPY above a rising EMA50 that is above "
        "EMA200.",
    ), (
        "SPY  EMA200",
        " 500 ETF ， 200 。。",
        " ÷ EMA200 - 1。。",
        " EMA200 ； SPY  EMA50 、EMA50  EMA200 。",
    )),
    "events": _e((
        "Macro calendar",
        "Scheduled US releases that move the whole market: the Fed's rate decision (FOMC), inflation (CPI, PCE, "
        "PPI), the jobs report, GDP and the monthly options expiry. 'estimated' means the official date is not "
        "published yet.",
        "Each kind has a weight and a window of trading days:\n"
        "- FOMC 1.0: from two trading days before through the decision day\n"
        "- CPI 0.8 and jobs report 0.7: the trading day before (both come out before the open, so they are known by "
        "the close of their own day)\n"
        "- PCE 0.5, PPI 0.4, GDP 0.4: the trading day before\n"
        "- options expiry 0.2: its own day\n"
        "Colors: red for 0.8 and up, orange for 0.5 and up, blue below.",
        "Inside a window weighing 0.7 or more (FOMC, CPI, jobs report) the regime is UNCERTAIN: the agents hold "
        "and buy only at strong support. The open window's weight also adds to the risk score.",
    ), (
        "",
        "：（FOMC）、（CPI、PCE、PPI）、、GDP 。"
        "「」。",
        "：\n"
        "- FOMC 1.0：\n"
        "- CPI 0.8、 0.7：（，）\n"
        "- PCE 0.5、PPI 0.4、GDP 0.4：\n"
        "-  0.2：\n"
        "： 0.8 ，0.5 ，。",
        " ≥ 0.7 （FOMC、CPI、），：，。"
        "。",
    )),
    # ------------------------------------------------------------------------------------------- agents
    "agents": _e((
        "Paper-trading agents",
        "Each agent is one strategy with its own simulated account. It decides once every trading day on free "
        "prices, under the same risk manager as live trading, so you can compare strategies before risking money.",
        "The daily job wakes every 15 minutes on weekdays and runs each active agent once per trading day, after "
        "15:40 New York time and before the close (20 minutes before an early close). Orders fill on the paper "
        "account at the current price.",
        "Make one agent per idea, leave them running for weeks, and compare them on the leaderboard against SPY. "
        "A few days of returns is mostly noise.",
    ), (
        "",
        "。，，"
        "。",
        " 15 ，： 15:40 、（"
        " 20 ）。。",
        "，， SPY 。。",
    )),
    "agent_card": _e((
        "Agent card",
        "One agent at a glance.",
        "- Equity: cash plus the value of everything held.\n"
        "- Return: equity ÷ starting cash - 1, since the date shown.\n"
        "- Today: change since the previous recorded day.\n"
        "- vs SPY: the agent's return minus SPY's over the same days, in percentage points.\n"
        "- Max DD: the deepest fall of equity from its own previous high.\n"
        "- Invested: the share of equity in stocks (cash, T-bill and Treasury funds left out).\n"
        "- 🧠: the LLM that reviews its buys.",
        "Read return and max drawdown together: a strategy that earns a little less with half the drawdown is "
        "often the better one.",
    ), (
        "",
        "。",
        "- ：。\n"
        "- ： ÷  - 1，。\n"
        "- ：。\n"
        "- vs SPY： SPY ，。\n"
        "- ：。\n"
        "- ：（、）。\n"
        "- 🧠：。",
        "：，。",
    )),
    "avg_return": _e((
        "Average return",
        "The plain average of every agent's return since each one started.",
        "Sum of the agents' returns ÷ number of agents. Agents that started on different days are averaged as they "
        "are.",
        "A quick read of how the whole group is doing; compare it with the SPY card next to it.",
    ), (
        "",
        "。",
        " ÷ 。。",
        "， SPY 。",
    )),
    "spy_since": _e((
        "SPY since the start",
        "SPY's return from the day the first agent was created to today: the yardstick for the agents.",
        "SPY's latest close ÷ its close the day before the first agent was created - 1 (price only). Each agent's "
        "card compares it with SPY over that agent's own days.",
        "An agent that beats this with a smaller drawdown is doing its job.",
    ), (
        "SPY ",
        "，SPY ：。",
        "SPY  ÷  - 1（）。 SPY 。",
        "、，。",
    )),
    "schedule": _e((
        "Daily run",
        "Trades every active agent once per trading day without you opening anything.",
        "A LaunchAgent on macOS, a crontab line on Linux or a scheduled task on Windows wakes every 15 minutes on "
        "weekdays. It trades after 15:40 New York time and before the close (20 minutes before an early close), "
        "skips holidays, catches up after the computer sleeps, and keeps going when one agent fails.",
        "Install it once with `ai_trading_agent agents schedule --install`. Run now trades at once instead.",
    ), (
        "",
        "，。",
        "macOS  LaunchAgent，Linux  crontab，Windows ， 15 。 15:40 、"
        "（ 20 ），，，。",
        " `ai_trading_agent agents schedule --install` 。「」。",
    )),
    "llm_review": _e((
        "LLM review",
        "An optional second opinion on each buy. A bull analyst argues for it, a bear analyst against, and a risk "
        "judge weighs both.",
        "The judge returns an adjustment of at most ±0.15 to the conviction, or a veto with a reason. It never "
        "creates a trade or changes a limit, and the risk manager still decides the size. News reaches it only as "
        "quoted text. Every prompt and raw reply is kept in the agent's journal.",
        "Pick it per agent. It only looks at buy candidates, so its cost grows with how often the agent buys. Free "
        "local models (Ollama) work; `claude-cli`, `codex-cli` and `gemini-cli` use your subscription instead of "
        "an API key.",
    ), (
        "LLM ",
        "。，，。",
        " ±0.15 ，。，，。"
        "。 prompt 。",
        "。，。（Ollama）；`claude-cli`、"
        "`codex-cli`、`gemini-cli` ， API key。",
    )),
    # ------------------------------------------------------------------------------------------- signals
    "conviction": _e((
        "Conviction",
        "How sure the strategy is about a signal, from 0 to 1. The risk manager buys only at or above the profile's "
        "minimum (balanced 0.58, conservative 0.65, aggressive 0.52), and buys more the higher it is.",
        "For the built-in risk_aware strategy, a weighted average of the parts it has:\n"
        "- technical (TA) score: weight 0.55\n"
        "- earnings quality ÷ 100: weight 0.20 (live only; backtests have no fundamentals)\n"
        "- news: (news score + 1) ÷ 2, weight 0.15\n"
        "- macro: from the regime, weight 0.10\n"
        "The weights are rescaled over the parts available, a single-source red flag subtracts 0.10, and the "
        "result is kept between 0 and 1. Other strategies set conviction their own way.",
        "Above the minimum, a position grows from 60% to 100% of the position cap as conviction rises to 1. It is a "
        "ranking of setups, not a probability of profit.",
    ), (
        "",
        "，0  1。（ 0.58、 0.65、 0.52），"
        "。",
        " risk_aware ：\n"
        "- （TA）： 0.55\n"
        "-  ÷ 100： 0.20（；）\n"
        "- ：( + 1) ÷ 2， 0.15\n"
        "- ：， 0.10\n"
        "； 0.10； 0  1。。",
        "， 1， 60%  100%。，。",
    )),
    "technical": _e((
        "Technical (TA) score",
        "How good the chart setup is today, from 0 to 1, given by the technical agent. It is the largest part of "
        "conviction (55%).",
        "Each matching setup has a score (bonuses inside each range for RSI, a bullish close, quiet volume or "
        "relative strength):\n"
        "- pullback to a rising EMA50: 0.55 to 0.75\n"
        "- EMA100 support: 0.60 to 0.75\n"
        "- EMA200 support after an 8%+ pullback: 0.58 to 0.83\n"
        "- oversold above EMA200: 0.50 to 0.75\n"
        "- quality dip: 0.62 to 0.75 (0.52 when fundamentals are unknown)\n"
        "- 55-day breakout: 0.55 to 0.70; trend continuation: 0.50 to 0.60\n"
        "Start from the best setup allowed in today's regime, add 0.05 for each other setup scoring 0.5 or more (up "
        "to three), 0.05 if the EMAs are stacked (price > EMA50 > EMA100 > EMA200) and 0.05 if the stock beat SPY "
        "over 126 days; subtract 0.15 in a long-term downtrend (unless it is a quality dip) and 0.25 if the price is "
        "more than 3 ATR above EMA50 (unless it is a breakout). Keep between 0 and 1.",
        "Around 0.7 or more is a clean setup; under 0.5 the chart case is weak. Breakouts need RISK_ON and the "
        "aggressive profile; trend continuation needs RISK_ON.",
    ), (
        "（TA）",
        "，0  1，。（55%）。",
        "（ RSI、、、）：\n"
        "-  EMA50：0.55  0.75\n"
        "- EMA100 ：0.60  0.75\n"
        "-  8%  EMA200 ：0.58  0.83\n"
        "- EMA200 ：0.50  0.75\n"
        "- ：0.62  0.75（ 0.52）\n"
        "- 55 ：0.55  0.70；：0.50  0.60\n"
        "， ≥ 0.5  0.05（），（ > EMA50 > "
        "EMA100 > EMA200） 0.05，126  SPY  0.05； 0.15（）， EMA50 "
        " 3  ATR  0.25（）。 0  1。",
        " 0.7 ；0.5 。；。",
    )),
    "earnings": _e((
        "Earnings quality",
        "A 0 to 100 check of the company's fundamentals by the earnings agent. A stock that fell needs healthy "
        "numbers before the agent buys the dip.",
        "Points from Yahoo Finance data:\n"
        "- revenue growth year over year: up to 30\n"
        "- net margin: up to 20\n"
        "- positive free cash flow: 15\n"
        "- debt to equity: up to 10\n"
        "- EPS beats in the last four quarters: up to 15\n"
        "- gross-margin trend: up to 10\n"
        "Verdict: QUALITY at the profile's minimum or more (balanced 60), BROKEN under 35, NEUTRAL between, and "
        "UNKNOWN when four or more items are missing. ETFs pass.",
        "BROKEN blocks dip buys (a falling knife). The score ÷ 100 is 20% of conviction. Backtests run without it, "
        "so dip buys there use a technical stand-in.",
    ), (
        "",
        "，0  100。，，。",
        " Yahoo Finance ：\n"
        "- ： 30\n"
        "- ： 20\n"
        "- ：15\n"
        "- ： 10\n"
        "- ： 15\n"
        "- ： 10\n"
        "：（ 60）， 35 ，；。ETF 。",
        "（）。 ÷ 100  20%。，。",
    )),
    "news_part": _e((
        "News part of conviction",
        "The verified news for the stock, turned into a 0 to 1 part of conviction.",
        "(news score + 1) ÷ 2, so 0.5 means neutral news. Without news this part is left out. Weight 0.15.",
        "A confirmed red flag blocks the buy before this part is even used.",
    ), (
        "",
        "， 0  1 。",
        "( + 1) ÷ 2， 0.5 。。 0.15。",
        "。",
    )),
    "macro_part": _e((
        "Macro part of conviction",
        "The market's backdrop as a 0 to 1 part of conviction.",
        "From the regime: RISK_ON 0.80, NEUTRAL 0.55, UNCERTAIN 0.40, RISK_OFF 0.30. For dip setups it is "
        "(100 - fear & greed) ÷ 100 when that is higher, so fear helps dip buys. Weight 0.10.",
        "It nudges conviction; the regime itself already limits which setups may buy and how big.",
    ), (
        "",
        " 0  1 。",
        "： 0.80、 0.55、 0.40、 0.30。 (100 - ) ÷ 100 ，"
        "。 0.10。",
        "；、。",
    )),
    "setups": _e((
        "Setups",
        "The chart patterns the technical agent found. Each regime allows a different set.",
        "- EMA50 support: a pullback to a rising EMA50 in an uptrend\n"
        "- EMA100 / EMA200 support: the low reached the line and the close held near it; EMA200 needs an 8%+ "
        "pullback from the 52-week high\n"
        "- mean reversion: short-term oversold (RSI2 under 10, z-score under -2 or below the lower Bollinger band) "
        "while above EMA200; deep mean reversion: RSI2 under 5\n"
        "- quality dip: 15%+ below the 52-week high, RSI14 under 40, stabilizing, and the earnings check passes\n"
        "- trend breakout: a new 55-day high on 1.5x volume with ADX over 20, in an aligned uptrend\n"
        "- trend continuation: stacked EMAs, a pullback to EMA20, RSI14 40 to 60, ADX over 20",
        "More than one setup on the same day adds to the technical score. Setups listed as blocked matched but are "
        "not allowed in today's regime.",
    ), (
        "",
        "。。",
        "- EMA50 ： EMA50\n"
        "- EMA100 / EMA200 ：、；EMA200  52  8% \n"
        "- ： EMA200 （RSI2 < 10、z  < -2 ）；：RSI2 < 5\n"
        "- ： 52  15% ，RSI14 < 40，，\n"
        "- ：， 1.5  55 ，ADX > 20\n"
        "- ：， EMA20，RSI14  40  60，ADX > 20",
        "。「」，。",
    )),
    "passed_risk": _e((
        "Risk check",
        "Whether the risk manager let the signal through. A strategy only says what it wants; the risk manager "
        "decides whether and how much.",
        "It says no when: conviction is below the profile's minimum; buying would break the cash floor (30%), the "
        "position cap (7%), the sector cap (25%) or the stock budget; the profile holds its maximum number of "
        "positions; three new positions or six buys were already made today; earnings are 3 trading days away or "
        "less; the account is 20% or more below its high (buys pause); the stock was sold today; or an add-on came "
        "too soon (the next tranche needs 5 days since the last buy and either a price 1 ATR lower or a winning "
        "position in RISK_ON or NEUTRAL). In UNCERTAIN and RISK_OFF "
        "it refuses every sell except emergency exits. Numbers are for the balanced profile.",
        "A blocked signal shows the reason. Many blocks for the same reason mean the profile is full, not that the "
        "strategy is wrong.",
    ), (
        "",
        "。；、。",
        "：；（30%）、（7%）、（25%）；"
        "；； 3 ； 20% （）；"
        "；（ 5 ， 1  ATR，、）。"
        "，。。",
        "。，，。",
    )),
    "signals": _e((
        "Today's signals",
        "What the chosen strategy would like to buy or sell at today's prices, before any order is placed.",
        "The strategy runs on the latest daily data for the stock list, then each signal goes through the risk "
        "check. Run scan computes it now (prices, the macro calendar and news are fetched first).",
        "Read the conviction, the setups and the reason together. A signal that fails the risk check would not be "
        "traded.",
    ), (
        "",
        "，。",
        "，。「」（、"
        "）。",
        "、。。",
    )),
    # ------------------------------------------------------------------------------------------- controls
    "strategy": _e((
        "Strategy",
        "Which strategy decides. risk_aware is the built-in multi-agent strategy; the others are classic single "
        "rules to compare against; entries starting with AI were saved from the strategy lab, where an AI wrote "
        "them through MCP.",
        "Every strategy runs through the same risk manager, so differences come from the rules, not from sizing.",
        "Start with risk_aware, then compare it with one or two others on the same stock list.",
    ), (
        "",
        "。risk_aware ；，； AI "
        " AI  MCP 。",
        "，，。",
        " risk_aware，。",
    )),
    "compare": _e((
        "Compare with",
        "Strategies to run on the same data and the same risk engine, for comparison.",
        "Each one is backtested separately over the same window and stock list; SPY buy and hold is always shown "
        "too.",
        "buy_and_hold buys the list once and holds, which shows what the selection alone did.",
    ), (
        "",
        "，。",
        "、；SPY 。",
        "buy_and_hold ，。",
    )),
    "universe": _e((
        "Stock list",
        "Which stocks the strategy may trade.",
        "- megacap: 56 of the largest US companies across all sectors\n"
        "- tech: 18 technology and growth names\n"
        "- defensive: 20 dividend payers and defensive names\n"
        "- etf: 6 broad-market ETFs and the 11 sector ETFs\n"
        "- sectors: the 11 sector ETFs",
        "These are today's large caps, so long backtests on them carry survivorship bias: they are in the list "
        "because they did well. The 2026 research headline file (not distributed) covers the stocks of megacap, "
        "tech, defensive and core.",
    ), (
        "",
        "。",
        "- megacap： 56 \n"
        "- tech：18 \n"
        "- defensive：20 \n"
        "- etf：6  ETF  11  ETF\n"
        "- sectors：11  ETF",
        "，：，。2026 "
        "（） megacap、tech、defensive  core 。",
    )),
    "dates": _e((
        "Backtest window",
        "The first and last day of the backtest.",
        "Signals use each day's close and orders fill the next day. About 480 calendar days of prices before the "
        "start are loaded too, so indicators like the EMA200 are ready on the first day.",
        "Use several years that include a sell-off (2020, 2022) to see how the strategy behaves in bad markets, not "
        "only in good ones.",
    ), (
        "",
        "。",
        "，。 480 ， EMA200 。",
        "、（2020、2022），，。",
    )),
    "cash": _e((
        "Initial cash",
        "The starting money of the simulated account.",
        "Position sizes are fractions of equity, so results scale with it; orders below $100 are skipped.",
        "Use roughly the amount you would really trade: options strategies such as the wheel need about $1M on the "
        "megacap list.",
    ), (
        "",
        "。",
        "，； 100 。",
        "：wheel  megacap  100 。",
    )),
    "profile": _e((
        "Risk profile",
        "The set of limits the risk manager enforces. The strategy is the same; the profile decides how much risk "
        "it may take.",
        "- Conservative: cash floor 30% plus 15% Treasuries, 5% per stock, 20% per sector, up to 20 positions, "
        "minimum conviction 0.65, hard stop -25%, at most 2 new positions a day, buys pause at -15%.\n"
        "- Balanced: cash floor 30% plus 5% Treasuries, 7% per stock, 25% per sector, up to 15 positions, minimum "
        "conviction 0.58, hard stop -30%, 3 new positions a day, buys pause at -20%.\n"
        "- Aggressive: cash floor 30%, no Treasuries, 10% per stock, 35% per sector, up to 12 positions, minimum "
        "conviction 0.52, hard stop -35%, breakouts on, 4 new positions a day, buys pause at -30%, up to 7% in "
        "speculative names.",
        "Pick the one whose worst case you could sit through. Every profile keeps at least 30% in cash or T-bills.",
    ), (
        "",
        "。，。",
        "- ： 30%  15% ， 5%， 20%， 20 ， 0.65， -25%， 2 ，"
        " 15% 。\n"
        "- ： 30%  5% ， 7%， 25%， 15 ， 0.58， -30%， 3 ， "
        "20% 。\n"
        "- ： 30%，， 10%， 35%， 12 ， 0.52， -35%，， "
        "4 ， 30% ， 7%。",
        "。 30% 。",
    )),
    "own_file": _e((
        "Your own strategy file",
        "Backtest a strategy you wrote yourself instead of the one picked above.",
        "Give a path like `path/to/my_strategy.py` or `my_strategy.py:ClassName`. The file needs one Strategy "
        "subclass with an `on_bar(ctx)` method; `ai_trading_agent new-strategy NAME` writes a template.",
        "For code an AI wrote for you, `ai_trading_agent lab FILE` first checks it for look-ahead.",
    ), (
        "",
        "，。",
        "， `path/to/my_strategy.py`  `my_strategy.py:ClassName`。 Strategy ， "
        "`on_bar(ctx)` ；`ai_trading_agent new-strategy ` 。",
        "AI ， `ai_trading_agent lab ` 。",
    )),
    "replay_news": _e((
        "Replay news",
        "Lets the strategy read the news in the backtest, as it would have seen it on each day.",
        "Each day the strategy sees only items published before that day's close (16:00 New York, 13:00 on "
        "early-close days), from the last 72 hours; orders fill the next day. The news comes from your archive "
        "(`ai_trading_agent news-history`: SEC 8-K filings, a news API key of your own or a CSV); the research headline files "
        "are licensed and not distributed with the package.",
        "Turn it on for news strategies and to see the built-in strategy with its news rules. After the run, News "
        "the backtest saw shows the news behind each trade.",
    ), (
        "",
        "，。",
        "（ 16:00， 13:00）、 72 ；。"
        "（`ai_trading_agent news-history`：SEC 8-K 、 API key  CSV）；"
        "，。",
        "，。，「」。",
    )),
    # ------------------------------------------------------------------------------------------- backtest
    "cagr": _e((
        "CAGR (a year)",
        "Compound annual growth rate: the steady yearly return that turns the starting equity into the final one.",
        "(final ÷ start)^(1 ÷ years) - 1, with years = calendar days ÷ 365.25.",
        "Compare it with SPY's on the same days. For windows shorter than a year it extrapolates, so read the total "
        "return in All metrics instead.",
    ), (
        "（CAGR）",
        "：，。",
        "( ÷ )^(1 ÷ ) - 1， =  ÷ 365.25。",
        " SPY 。，「」。",
    )),
    "sharpe": _e((
        "Sharpe ratio",
        "Return per unit of risk: how much the strategy earned above cash for each unit of day-to-day swings.",
        "Average daily return above the T-bill return (BIL) ÷ the standard deviation of daily returns × √252.",
        "Above 1 is good for a stock strategy, above 2 rare. Compare it with SPY's on the same window.",
    ), (
        "",
        "：，。",
        "（BIL） ÷  × √252。",
        " 1 ，2 。 SPY 。",
    )),
    "max_dd": _e((
        "Max drawdown",
        "The deepest fall from a previous high to a later low.",
        "The lowest value over all days of equity ÷ its running maximum - 1.",
        "This is the pain you would have sat through. If you could not stand that drop, the strategy is too risky "
        "for you whatever its return.",
    ), (
        "",
        "。",
        "， ÷  - 1 。",
        "。，，。",
    )),
    "worst_year": _e((
        "Worst year",
        "The worst calendar-year return in the window.",
        "Equity at each year end ÷ equity at the previous year end - 1; a partial first or last year counts from "
        "the start or to the end.",
        "Most people judge a strategy by its worst year. Compare it with SPY's worst year.",
    ), (
        "",
        "。",
        " ÷  - 1；，。",
        "。 SPY 。",
    )),
    "news_seen": _e((
        "News the backtest saw",
        "What the backtest knew about one stock at one close: the news, its verdict, and what the strategy did the "
        "next day.",
        "For the day you pick, only items published before that close (16:00 New York, 13:00 on early-close days) "
        "and within the last 72 hours are shown, exactly what the strategy could read. Each trade in the picker "
        "maps to the close it was decided at: the trading day before it filled.",
        "Pick a trade to check why it happened, or any stock and day to see what the news looked like then.",
    ), (
        "",
        "：、，。",
        "，（ 16:00， 13:00）、 72 ，。"
        "：。",
        "，；，。",
    )),
    # ------------------------------------------------------------------------------------------- news
    "news_score": _e((
        "News score",
        "The verified news for one stock over the last 72 hours in one number, from -1 (bad) to +1 (good).",
        "Headlines are grouped into stories and each story gets a sentiment from its headline. The score is a "
        "weighted average: confirmed stories weigh 1, single-source stories 0.2, and every weight halves each 48 "
        "hours. Opinion pieces and debunked stories are left out. The divisor is at least 1, so one weak story "
        "moves the score only a little.",
        "In the built-in strategy, (score + 1) ÷ 2 is 15% of conviction, and a score of -0.5 or lower with "
        "confirmed stories blocks buys.",
    ), (
        "",
        " 72 ，，-1（） +1（）。",
        "「」，。： 1， 0.2，"
        " 48 。。 1 ，。",
        "，( + 1) ÷ 2  15%；、 ≤ -0.5 ，。",
    )),
    "confirmed": _e((
        "Confirmed stories",
        "Stories the verifier counts as established.",
        "- PRIMARY: the company's own SEC 8-K filing\n"
        "- ISSUER: the company's own press release on a wire (Business Wire, PR Newswire, GlobeNewswire and others)\n"
        "- CONFIRMED: at least two independent outlets\n"
        "Outlets that only repeat a release, and several wires carrying it, do not count as independent.",
        "Only confirmed stories move the score fully, and only red flags on them block buys.",
    ), (
        "",
        "。",
        "- ： SEC 8-K \n"
        "- ：（Business Wire、PR Newswire、GlobeNewswire ）\n"
        "- ：\n"
        "、，。",
        "，。",
    )),
    "single_source": _e((
        "Single-source stories",
        "Stories carried by one outlet only, not yet confirmed by a second one or by the company.",
        "They weigh 0.2 in the news score instead of 1.",
        "A red flag on one lowers the built-in strategy's conviction by 0.10 but never forces a sale: one headline "
        "can be wrong or planted.",
    ), (
        "",
        "、。",
        " 0.2， 1。",
        "， 0.10，：，。",
    )),
    "red_flags": _e((
        "Red flags",
        "Phrases in confirmed stories that signal trouble.",
        "- Severe: fraud, accounting problems or restatements, going concern, bankruptcy, delisting, SEC or "
        "criminal charges, an auditor leaving or a material weakness, a short-seller report.\n"
        "- Moderate: an investigation, a guidance cut, the CEO or CFO leaving, an FDA rejection, a dividend cut, a "
        "data breach, a recall.\n"
        "Found by phrase rules in the headline. Negated or denied phrases (\"denies bankruptcy report\") do not "
        "count, and a denial at least as well sourced clears them.",
        "A confirmed red flag blocks new buys. A severe one makes the built-in strategy sell only when the company "
        "itself backs it: its own 8-K, or its release confirming what outlets reported at least an hour earlier.",
    ), (
        "",
        "。",
        "- ：、、、、、SEC 、、。\n"
        "- ：、、CEO  CFO 、FDA 、、、。\n"
        "。（「」），。",
        "。： 8-K，"
        "。",
    )),
    "news_status": _e((
        "Status",
        "How well sourced a story is.",
        "- ✅ primary source: the company's SEC filing\n"
        "- ✅ company release: its own press release on a wire\n"
        "- ✅ confirmed: two or more independent outlets\n"
        "- single source: one outlet\n"
        "- opinion: listicles and 'should you buy' pieces, left out of the score\n"
        "- denial: a story that denies or retracts a report; it never confirms what it denies",
        "Trust the ✅ rows; treat single-source rows as rumors until someone else reports them.",
    ), (
        "",
        "。",
        "- ✅ ： SEC \n"
        "- ✅ ：\n"
        "- ✅ ：\n"
        "- ：\n"
        "- ：、「」，\n"
        "- ：；",
        "✅ ；，。",
    )),
    "sentiment": _e((
        "Sentiment",
        "How good or bad a headline reads, from -1 to +1.",
        "Weighted good and bad phrases in the headline: (good - bad) ÷ (good + bad + 1). Words after 'despite' count "
        "a quarter, negated or denied phrases count 0, a hoax story scores 0, and a story with a severe red flag is "
        "capped at -0.5. A sentiment supplied by the data source replaces this.",
        "A rough reading of the words, not of the facts; the news score weighs it by how well the story is "
        "sourced.",
    ), (
        "",
        "，-1  +1。",
        "：( - ) ÷ ( +  + 1)。「despite」， 0，"
        " 0， -0.5。。",
        "，；。",
    )),
    # ------------------------------------------------------------------------------------------- account
    "equity": _e((
        "Account equity",
        "The broker account's total value: cash plus every position at market price.",
        "As reported by the broker in the config (the built-in paper account by default).",
        "All the profile's limits are fractions of this number.",
    ), (
        "",
        "：。",
        "（）。",
        "。",
    )),
    "cash_floor": _e((
        "Cash and T-bills",
        "The share of equity in cash or the T-bill fund, against the profile's floor.",
        "(cash + the T-bill ETF, SGOV by default) ÷ equity. The floor is 30% for every profile.",
        "The risk manager never buys below the floor. Idle cash above it is parked in the T-bill fund, so it still "
        "earns interest.",
    ), (
        "",
        "，。",
        "( +  ETF， SGOV) ÷ 。 30%。",
        "。，。",
    )),
    "stocks": _e((
        "Stocks",
        "The share of equity in stocks.",
        "Value of all positions except the cash fund and the Treasury fund ÷ equity.",
        "Under the balanced profile it can reach about 65% (100% minus the 30% floor and the 5% Treasury sleeve).",
    ), (
        "",
        "。",
        " ÷ 。",
        " 65%（100%  30%  5% ）。",
    )),
    "treasury": _e((
        "Treasuries",
        "The share of equity in the intermediate Treasury fund (IEF by default), the profile's bond sleeve.",
        "Value of the Treasury fund ÷ equity. Target 5% for balanced, 15% for conservative, none for aggressive; "
        "rebalanced when it drifts more than 2 points.",
        "It cushions stock sell-offs, when Treasuries often rise.",
    ), (
        "",
        "（ IEF），。",
        " ÷ 。： 5%、 15%、； 2 。",
        "，。",
    )),
}

METRICS: dict[str, tuple[str, str]] = {
    "total_return": ("Final equity ÷ starting equity - 1.", " ÷  - 1。"),
    "cagr": ("The steady yearly return that gives the same result: (final ÷ start)^(1 ÷ years) - 1.",
             "：( ÷ )^(1 ÷ ) - 1。"),
    "volatility": ("Standard deviation of daily returns × √252: how much it swings in a year.",
                   " × √252：。"),
    "sharpe": ("Average daily return above T-bills ÷ daily standard deviation × √252. Above 1 is good.",
               " ÷  × √252。1 。"),
    "sortino": ("Like Sharpe, but divides by the swings of down days only.", "，。"),
    "max_drawdown": ("Deepest fall from a previous high to a later low.", "。"),
    "calmar": ("CAGR ÷ |max drawdown|: return per unit of the worst fall.", " ÷ ||：。"),
    "best_year": ("Best calendar-year return.", "。"),
    "worst_year": ("Worst calendar-year return.", "。"),
    "avg_exposure": ("Average share of equity in stocks.", "。"),
    "avg_cash_ratio": ("Average share of equity in cash and the T-bill fund.", "。"),
    "min_cash_ratio": ("Lowest share of equity in cash and the T-bill fund.", "。"),
    "win_rate": ("Share of closed trades (sells) that made money.", "（）。"),
    "profit_factor": ("Money made on winning sells ÷ money lost on losing ones. Above 1 means net profit.",
                      " ÷ 。 1 。"),
    "avg_holding_days": ("Average days a position was held, weighted by its size.", "，。"),
    "round_trips": ("Number of sells that closed or trimmed a position.", "。"),
    "trades": ("Number of orders filled, buys and sells.", "，。"),
    "turnover": ("Value traded per year ÷ average equity ÷ 2: how much of the portfolio is replaced each year.",
                 " ÷  ÷ 2：。"),
}


def entry(key: str, lang: str = "en") -> dict[str, str] | None:
    """The popup text for ``key`` in ``lang`` ("en" or "zh"), or None for an unknown key."""
    item = GLOSSARY.get(key)
    return None if item is None else item["zh" if lang == "zh" else "en"]


def _md(text: str) -> str:
    """Markdown for a help tooltip: paragraphs and lists separated by blank lines, list items kept together."""
    out: list[str] = []
    prev_bullet = None
    for line in (text or "").strip().splitlines():
        line = line.strip()
        if not line:
            continue
        bullet = line.startswith("- ")
        if out and (not bullet or not prev_bullet):
            out.append("")
        out.append(line)
        prev_bullet = bullet
    return "\n".join(out)


def help_md(key: str, lang: str = "en") -> str:
    """The same text as Markdown, for Streamlit's ``help=`` tooltips on inputs and table columns."""
    e = entry(key, lang)
    if e is None:
        return ""
    zh = lang == "zh"
    sep = "：" if zh else ": "
    parts = [f"**{e['title']}**"]
    for k, h in zip(("what", "how", "use"), HEADINGS["zh" if zh else "en"], strict=True):
        if e.get(k):
            body = _md(e[k])
            parts.append(f"**{h}**{sep}" + ("\n\n" + body if body.startswith("- ") else body))
    return "\n\n".join(parts)


def metric_help(key: str, lang: str = "en") -> str:
    pair = METRICS.get(key)
    return "" if pair is None else pair[1 if lang == "zh" else 0]