# AI Trading Agent

**美股 AI 交易智能体。** 一个 CLI 完成筛选、扫描、选股、回测；自带 MCP 服务器，可以被 Claude Code、Cursor、Codex 直接调用。

[**English**](README.md) | [**中文说明**](README_zh.md) | [**官网**](https://zeeekh35k.github.io/ai-trading-agent/)

```bash
pip install ai-trading-agent
ait screen --universe megacap --preset momentum -n 10
```

## 它能做什么

| 命令 | 作用 |
|---|---|
| `ait screen` | 股票筛选器：按动量、趋势、稳定性、流动性、反转打分排序 |
| `ait scan` | 股票扫描器：同一引擎，独立动词 |
| `ait pick` | 股票选择器：只输出前 N 个代码，一行一个 |
| `ait regime` | 市场状态：VIX、期限结构、恐惧贪婪指数、广度、FOMC/CPI 窗口 |
| `ait agents` | 每个交易日自动运行的模拟盘智能体 |
| `ait research` | 时点数据集、未来函数检查、策略实验 |
| `ait mcp` | MCP 服务器（stdio），接入 Claude Code / Cursor / Codex |

## 五个筛选预设

| 预设 | 权重 |
|---|---|
| `momentum` | 动量 45 · 趋势 25 · 流动性 15 · 稳定性 10 · 反转 5 |
| `quality` | 稳定性 40 · 流动性 25 · 趋势 20 · 动量 15 |
| `reversal` | 反转 45 · 流动性 25 · 稳定性 20 · 趋势 10 |
| `liquidity` | 流动性 55 · 稳定性 20 · 趋势 15 · 动量 10 |
| `balanced` | 动量 25 · 趋势 20 · 稳定性 20 · 流动性 20 · 反转 15 |

过滤器全部显式，不藏默认值：30 日平均成交额下限（默认 500 万美元）、最低股价（3 美元）、年化波动率上限（120%）。

## AI 选股预测，不做未来函数

大部分「AI 选股预测」项目会拿收盘后才发布的新闻去对齐当天收盘价，回测好看、实盘崩。

这个项目附带冻结的时点数据集，并有一个未来函数检查：**只要某个特征读到未来行，整个运行直接失败**，而不是报一个漂亮的数字。

```bash
ait research bench --strategy risk_aware
ait research lookahead-check
```

## 风控优先

每笔订单在下到券商之前，必须通过仓位管理器和守卫层：现金下限、行业上限、财报窗口、FOMC/CPI 静默期、单仓波动率预算。管不了的仓位，引擎拒绝下单。

## 券商

默认模拟盘。实盘适配器支持 Alpaca、Interactive Brokers、Schwab、Tradier、tastytrade、Public、Futu/moomoo、Tiger、Longbridge，全部做成可选依赖，基础包保持轻量。

```bash
pip install "ai-trading-agent[alpaca]"
pip install "ai-trading-agent[all]"
```

## 数据源

默认用 `yfinance`，不需要任何数据商账号或密钥。新闻来自 Finviz、RSS、SEC EDGAR，交叉验证通过后才会影响仓位。

## 安装

```bash
pip install ai-trading-agent
ait --help
```

需要 Python 3.10+。核心依赖只有 pandas、numpy、yfinance、requests、typer、rich、pydantic、mcp。

## 许可

MIT。本项目是改编作品，原始项目与改动清单见 [NOTICE](NOTICE)。
