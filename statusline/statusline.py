#!/usr/bin/env python3
"""Claude Code status line.

Renders: <dir> | <model> <effort> | ctx 34% | 5h 42% (2h10m) | 7d 61% | $1.23 [CAVEMAN]
Colors: green < 50%, yellow < 80%, red >= 80%.
Reads the JSON Claude Code sends on stdin; never raises.
"""
import json
import os
import sys
import time

ESC = "\x1b["
RESET = ESC + "0m"
GREY, BLUE, ORANGE = ESC + "38;5;245m", ESC + "38;5;39m", ESC + "38;5;172m"
SEP = " " + ESC + "38;5;240m|" + RESET + " "


def pct_color(p):
    return ESC + ("38;5;71m" if p < 50 else "38;5;178m" if p < 80 else "38;5;196m")


def pct(label, p):
    return "%s%s %d%%%s" % (pct_color(p), label, round(p), RESET)


def until(ts):
    s = max(0, int(ts - time.time()))
    h, m = divmod(s // 60, 60)
    return "%dd%dh" % divmod(h, 24) if h >= 24 else "%dh%02dm" % (h, m)


def main():
    try:
        d = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except ValueError:
        d = {}
    parts = []

    cwd = (d.get("workspace") or {}).get("current_dir") or d.get("cwd") or ""
    if cwd:
        parts.append(BLUE + os.path.basename(cwd.rstrip("\\/")) + RESET)

    model = (d.get("model") or {}).get("display_name", "")
    effort = (d.get("effort") or {}).get("level", "")
    if model:
        parts.append(GREY + model + (" " + effort if effort else "") + RESET)

    ctx = (d.get("context_window") or {}).get("used_percentage")
    if ctx is not None:
        parts.append(pct("ctx", ctx))

    rl = d.get("rate_limits") or {}
    five = rl.get("five_hour") or {}
    if "used_percentage" in five:
        s = pct("5h", five["used_percentage"])
        if five.get("resets_at"):
            s += GREY + " (" + until(five["resets_at"]) + ")" + RESET
        parts.append(s)
    week = rl.get("seven_day") or {}
    if "used_percentage" in week:
        parts.append(pct("7d", week["used_percentage"]))

    cost = (d.get("cost") or {}).get("total_cost_usd")
    if cost:
        parts.append(GREY + "$%.2f" % cost + RESET)

    line = SEP.join(parts)
    try:
        with open(os.path.join(os.path.expanduser("~"), ".claude", ".caveman-active"), encoding="utf-8") as f:
            level = f.read().strip()
        if level:
            line += " " + ORANGE + ("[CAVEMAN]" if level == "full" else "[CAVEMAN:%s]" % level) + RESET
    except OSError:
        pass

    sys.stdout.buffer.write(line.encode("utf-8"))


if __name__ == "__main__":
    main()
