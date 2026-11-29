#!/usr/bin/env python3
"""Collect one SWING QC backtest: runtime statistics + all log lines (aggregates only) with a verdict.
Usage: collect.py LABEL PROJECT_ID BACKTEST_ID  -> prints a block to stdout"""
import json, re, sys, time
sys.path.insert(0, "strategy/quantconnect")
from deploy_long import call
label, pid, bid = sys.argv[1], int(sys.argv[2]), sys.argv[3]
for _ in range(400):
    bt = call("backtests/read", {"projectId": pid, "backtestId": bid}).get("backtest", {})
    # QC can flag 'completed' before the status and runtime statistics are final: wait for the status as well
    if bt.get("completed") and str(bt.get("status", "")).startswith(("Completed", "Runtime Error", "Error")):
        break
    time.sleep(30)
time.sleep(5)
bt = call("backtests/read", {"projectId": pid, "backtestId": bid}).get("backtest", {})
rs = bt.get("runtimeStatistics") or {}
err = str(bt.get("error") or "")
why = []
if err not in ("", "None"):
    why.append("backtest error")
if any(k.startswith("ERR") for k in rs):
    why.append("ERR statistic")
if "exceeded maximum number of orders" in json.dumps(bt):
    why.append("stopped at the order cap (partial run)")
if not any(not k.split(" ")[0] in ("Equity", "Fees", "Holdings", "Net", "Probabilistic", "Return", "Unrealized", "Volume") for k in rs):
    why.append("no custom statistics (died or template)")
print(f"### SWING {label} | project {pid} backtest {bid} | {'VALID' if not why else 'INVALID: ' + '; '.join(why)} | collected {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}")
for k in sorted(rs):
    if k.split(" ")[0] in ("Equity", "Fees", "Holdings", "Net", "Probabilistic", "Return", "Unrealized", "Volume"):
        continue
    print(k, "=", rs[k])
print("err", err[:500])
lines = []
for s0 in range(0, 20000, 200):
    r = call("backtests/read/log", {"projectId": pid, "backtestId": bid, "start": s0, "end": s0 + 200, "format": "json", "query": " "})
    L = r.get("logs", [])
    lines += L
    if len(L) < 200:
        break
print("--- LOG ---")
for l in lines:
    l = re.sub(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ", "", l)
    if l.startswith(("Launching", "Warning", "Request for future")):
        continue
    print(l)
