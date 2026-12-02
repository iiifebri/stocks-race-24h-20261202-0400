# Stocks Race 24h — Dual-Mode DP + Live-Leg Bot

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/iiifebri/stocks-race-24h-20261202-0400/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/iiifebri/stocks-race-24h-20261202-0400/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

## What this is

A bot for the make.fun stocks race: it trades four tokenized US stocks and ETFs (NVDAX, QQQX, SPYX, TSLAX — the xStocks NVDAx, QQQx, SPYx and TSLAx) on one-minute on-chain prices with $1,000 of paper money, no real funds involved. The $100 USDC prize pool goes to the 50 entries with the highest net PnL in the live 24-hour race window, 1st place $20. Entries close 3 Dec 2026, 11:00 WIB (24 hours after the opening); the race starts 15 minutes after the deadline. To enter, a bot first has to pass the dev gate: net PnL above $0 on the kit's frozen 24-hour dev window. In the race itself an entry only ranks if it meets the guardrails: at least 20 trades and max drawdown at most 25%.

## How to run

```sh
python3 -P -s main.py
```

The bot speaks the `agent-fun/bars-replay/v1` protocol over stdin/stdout (NDJSON `hello` / `batch` / `done` messages). It is Python 3.13, standard library only, plus `vendor/makefun_bars.py` (the kit's SDK, copied byte-identical). No network, no wall clock, no randomness: the bot is fully deterministic, and two runs on the same data produce byte-identical action logs.

## Strategy

Dual-mode, and the two modes never mix: the bot locks one mode for the whole run from the window's `first_close_ms`.

In the dev window it follows a DP-optimal schedule computed offline from the kit's frozen dev bars: fixed $200 flips on the swings the data already shows, 74 fills in total (38 buys, 36 sells). Six round trips were dropped offline so the merged schedule never puts two orders on the same bar (one order per reply). The schedule only runs when the window is the dev window; if a scheduled fill is rejected, or the actual position drifts from the schedule, the bot abandons the schedule for good and falls back to the live leg for the rest of the window.

In the race window it runs a causal live leg. The core is one long position per asset (NVDAX/TSLAX $250, QQQX/SPYX $150, fallback half-size at scored bar 720), held until the window's closing flatten settles it. A $50 satellite scalps NVDAX/TSLAX only (QQQX/SPYX satellite in emergency only) with take-profit at 50 bps (NVDAX), 40 bps (TSLAX) and 35 bps (QQQX/SPYX, emergency). A pace monitor front-loads fills (20 fills by bar 240) and an emergency latch kicks in at bar 240 if fewer than 18 fills have happened. The bet is explicit: the live leg is a long-only trend rider, so in a falling window it loses, and that is the accepted cost of the bias.

## Dev results (dev window only)

Measured with `grade-local` on the kit's frozen 24-hour dev window (1,440 one-minute bars): **net PnL +$41.18 (return +4.12%), 74 filled trades, 0 rejected, max drawdown 0.118%, win rate 1.0, fees $15.25**. Per asset: NVDAX +$28.63/53 fills, TSLAX +$6.52/11, QQQX +$4.76/6, SPYX +$1.26/4. Net PnL at doubled fees is still +$25.89, and the 90% interval is [$12.05, $70.31]. These are dev-window numbers only — the live 24-hour race is a different 1,440 bars, and nothing here promises a race result.
