"""
Replay part of today's trading after a run was cut off.

Runs the normal agent pass (agent.run_once) for every 5-minute check from START
(IST, e.g. 11:30) to 15:35 on today's candles, exactly as if the agent had been
running. Trades closed or opened by the replay are marked "backfilled".

Usage: python replay_day.py 11:30
"""
import json
import sys
from datetime import datetime, timedelta

import agent
import data

start = sys.argv[1] if len(sys.argv) > 1 else "11:30"
now = data.now_ist()
today = now.date()
h, m = map(int, start.split(":"))
t = datetime(today.year, today.month, today.day, h, m, 20, tzinfo=data.IST)
end = datetime(today.year, today.month, today.day, 15, 35, 20, tzinfo=data.IST)
if now < end:
    sys.exit("Run this only after 3:35 PM IST, when the day's candles are complete.")

# fetch each stock's day once, then let every pass see only the candles finished by then
_cache = {}
_orig = data.fetch_intraday
def cached_fetch(symbols, period="1d"):
    need = [s for s in symbols if s not in _cache]
    if need:
        _cache.update(_orig(need, period=period))
    return {s: _cache[s] for s in symbols if s in _cache}
data.fetch_intraday = cached_fetch

before = json.load(open("trade_log.json"))
known = {(c["symbol"], c["entry_time"], c.get("exit_time")) for c in before["closed"]}
while t <= end:
    agent.run_once(t)
    t += timedelta(minutes=5)

d = json.load(open("trade_log.json"))
for c in d["closed"]:
    if (c["symbol"], c["entry_time"], c.get("exit_time")) not in known:
        c["backfilled"] = True
        c["note"] = f"Replayed after the live run was cut off (from {start} IST)"
json.dump(d, open("trade_log.json", "w"), indent=2, default=str)
agent.print_report(agent.PaperTrader())
