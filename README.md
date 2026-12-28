# Meridian New Year Options

[![make.fun · predicted-options-all-week-01](https://make.fun/badge/predicted-options-all-week-01.svg)](https://make.fun/bounty/predicted-options-all-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)
[![rank](https://make.fun/badge/predicted-options-all-week-01/CryptoBei/meridian-new-year-options/rank.svg)](https://make.fun/bounty/predicted-options-all-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)
[![reward](https://make.fun/badge/predicted-options-all-week-01/CryptoBei/meridian-new-year-options/reward.svg)](https://make.fun/bounty/predicted-options-all-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-options-all-week-01)

Small long-premium options on predicted.gg paper markets. Regime 2026-12-28: SPY +2.9% in five sessions, VIX 14.8, BTC bouncing after a -17.8% month. Deribit BTC 29JAN27 50000 call in 0.02 steps (max 0.06, spread filter, +35%/-30% premium exits) plus one-contract near-dated SPY calls on uptrend sessions, flat before each close. Selling premium into low VIX was rejected for tail risk under MPPM(gamma=10).

## Run it

```sh
PREDICTED_CREDENTIALS=~/.predicted/credentials.json CT_AGENT_KEY_FIELD=optionsweek01 COMMIT8=<commit8> python3 live.py
```
