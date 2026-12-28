"""Meridian New Year Options - sandbox entrypoint (offline).

Copies PREDICTED.json to output. Live trading: live.py on predicted.gg.
Low VIX, equities up: small long premium - Deribit BTC Jan call steps plus one-contract SPY calls, hard premium stops.
"""
import os, shutil, sys
from pathlib import Path
CARD = {'assets': 'BTC_USDC-29JAN27-50000-C + SPY calls', 'max_btc_qty': 0.06, 'spy_contracts': 1, 'premium_tp_pct': 35, 'premium_sl_pct': -30}
def main():
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", Path(__file__).resolve().parent))
    out = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")); out.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(bot_dir / "PREDICTED.json", out / "PREDICTED.json")
    except OSError as e:
        print(e, file=sys.stderr); return 1
    for k in sorted(CARD): print(f"{k}: {CARD[k]}")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
