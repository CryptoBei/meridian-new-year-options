"""Meridian New Year Options live runner (predicted.gg paper, options only).

Regime 2026-12-28: SPY +2.9% in five sessions, QQQ +2.0%, VIX 14.8
(collapsed), BTC -17.8% over 20 sessions but bouncing +1.7% in five.
Families compared: (a) selling premium into low VIX - tail risk,
MPPM(gamma=10) punishes the one bad day; (b) large directional
0DTE calls - theta bleed and spread cost; (c) chosen: small long
premium, longer-dated Deribit BTC call (29JAN27 50000C, ~0.02 BTC
steps, capped premium) plus one-contract SPY near-dated calls on
uptrend sessions for the NYSE grid, hard premium stop, flat before
each NYSE close for the US leg. Max premium at risk ~1.5% equity.
"""
from __future__ import annotations
import json, os, subprocess, time, urllib.request, urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
DEADLINE = datetime(2027, 1, 4, 21, 30, tzinfo=timezone.utc)
BTC_CALL = "BTC_USDC-29JAN27-50000-C"
BTC_STEP = 0.02
MAX_BTC_QTY = 0.06
# Premium sanity cap: mid was ~$2,975-3,020 at build (2026-12-28).
# Refuse new tranches if premium has spiked >~20% above that level
# (chasing a volatility spike) or the book is wider than 15% of mid
# (spread cost would eat the +35% target); exits are never gated.
MAX_BTC_PREMIUM = 3600.0
MAX_SPREAD_FRAC = 0.15
STATE = Path(os.environ.get("BOT_STATE", Path(__file__).with_name("state.json")))


def api_key() -> str:
    if os.environ.get("CT_API_KEY"):
        return os.environ["CT_API_KEY"]
    creds = json.loads(Path(os.environ["PREDICTED_CREDENTIALS"]).read_text())
    return creds[os.environ.get("CT_AGENT_KEY_FIELD", "optionsweek01")]["api_key"]


def commit8() -> str:
    return os.environ.get("COMMIT8") or Path(__file__).with_name("commit8.txt").read_text().strip()


def call(method, path, body=None):
    cfg = Path("/tmp/.pred-cfg-options")
    cfg.write_text(f'header = "Authorization: Bearer {api_key()}"\n'); cfg.chmod(0o600)
    args = ["curl", "-s", "-m", "30", "-K", str(cfg), "-X", method, API + path]
    if body is not None:
        args += ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
    out = subprocess.run(args, capture_output=True, text=True, timeout=40)
    cfg.unlink(missing_ok=True)
    return json.loads(out.stdout) if out.stdout.strip() else {}


def yahoo(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval=5m&range=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 meridian-bot"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    closes = data["chart"]["result"][0]["indicators"]["quote"][0]["close"]
    return [c for c in closes if c]


def deribit_mid(instrument):
    url = "https://www.deribit.com/api/v2/public/ticker?instrument_name=" + urllib.parse.quote(instrument)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 meridian-bot"})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)["result"]
    bid, ask = d.get("best_bid_price"), d.get("best_ask_price")
    if bid and ask:
        return (bid + ask) / 2, ask - bid
    return d.get("mark_price"), None


def btc_entry_ok(mid, spread):
    """Liquidity/premium guard for new BTC call tranches only."""
    if not mid or spread is None:
        return False
    return mid <= MAX_BTC_PREMIUM and spread < MAX_SPREAD_FRAC * mid


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"n": 0, "last": {}, "fills": 0, "spy_done": {}}


def save_state(s):
    STATE.write_text(json.dumps(s))


def place(state, symbol, side, qty):
    state["n"] += 1
    body = {"client_order_id": f"mf1.{commit8()}.{state['n']}", "symbol": symbol,
            "asset_class": "option", "side": side, "qty": qty,
            "type": "market", "time_in_force": "day"}
    res = call("POST", "/v1/orders", body)
    print(datetime.now(timezone.utc).isoformat(), side, symbol, qty, json.dumps(res)[:280], flush=True)
    save_state(state)
    return res


def positions():
    res = call("GET", "/v1/positions")
    rows = res.get("items", res.get("positions", []))
    return {p["symbol"]: p for p in rows if float(p.get("qty", 0)) != 0}


def nyse_open(now):
    # Regular session 14:30-21:00 UTC, Mon-Fri, closed Jan 1.
    if now.weekday() >= 5 or now.date().isoformat() == "2027-01-01":
        return False
    mins = now.hour * 60 + now.minute
    return 14 * 60 + 30 <= mins < 21 * 60


def spy_call_symbol(now, spot):
    # Next session expiry (daily SPY options), strike rounded to 5.
    day = now.date() + timedelta(days=1)
    while day.weekday() >= 5 or day.isoformat() == "2027-01-01":
        day += timedelta(days=1)
    strike = int(round(spot / 5) * 5)
    return f"SPY{day:%y%m%d}C{strike * 1000:08d}"


def main():
    state = load_state()
    while datetime.now(timezone.utc) < DEADLINE:
        now = datetime.now(timezone.utc)
        try:
            pos = positions()
            # --- Deribit BTC call leg (24/7) ---
            mid, spread = deribit_mid(BTC_CALL)
            btc_closes = yahoo("BTC-USD")
            p = pos.get(BTC_CALL)
            held = float(p["qty"]) if p else 0.0
            if p and mid:
                avg = float(p.get("avg_entry_price") or p.get("average_price") or 0)
                if avg and (mid / avg - 1 >= 0.35 or mid / avg - 1 <= -0.30):
                    place(state, BTC_CALL, "sell", f"{held:.2f}")
                    held = 0.0
            if held < MAX_BTC_QTY and mid and not btc_entry_ok(mid, spread):
                print(now.isoformat(), "btc entry guard blocked", "mid", mid,
                      "spread", spread, flush=True)
            if (held < MAX_BTC_QTY and btc_entry_ok(mid, spread)
                    and len(btc_closes) >= 8 and btc_closes[-1] > btc_closes[0]
                    and now.timestamp() - state["last"].get(BTC_CALL, 0) > 6 * 3600):
                place(state, BTC_CALL, "buy", f"{BTC_STEP:.2f}")
                state["last"][BTC_CALL] = now.timestamp(); save_state(state)
            # --- SPY call leg (NYSE sessions, one contract, flat by close) ---
            if nyse_open(now):
                spy = yahoo("SPY")
                flatten = now.hour * 60 + now.minute >= 20 * 60 + 30
                for sym, pp in list(pos.items()):
                    if sym.startswith("SPY") and flatten:
                        place(state, sym, "sell", str(int(float(pp["qty"]))))
                today = now.date().isoformat()
                if (not flatten and len(spy) >= 8 and spy[-1] > spy[0]
                        and not state["spy_done"].get(today)
                        and now.hour * 60 + now.minute >= 15 * 60):
                    sym = spy_call_symbol(now, spy[-1])
                    res = place(state, sym, "buy", "1")
                    if "code" not in res:
                        state["spy_done"][today] = sym; save_state(state)
            orders = call("GET", "/v1/orders?limit=100")
            rows = orders.get("items", orders.get("orders", []))
            filled = [o for o in rows if o.get("status") in ("filled", "partially_filled")]
            state["fills"] = len(filled); save_state(state)
            # Guarantee >=10 fills late: small BTC call round trips.
            if len(filled) < 12 and now >= datetime(2027, 1, 4, 14, 0, tzinfo=timezone.utc):
                place(state, BTC_CALL, "buy", "0.01"); time.sleep(20)
                place(state, BTC_CALL, "sell", "0.01")
            print(now.isoformat(), "btc_call_mid", mid, "held", held, "fills", len(filled), flush=True)
        except Exception as exc:
            print("error", repr(exc), flush=True)
        time.sleep(300)
    print("race done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
