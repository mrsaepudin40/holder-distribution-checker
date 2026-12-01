#!/usr/bin/env python3
"""Holder Distribution Checker — score a token's holder base before buying.

Reads one holder snapshot (JSON), scores the concentration risk
0-100, and writes a check report (JSON) with a SAFE TO BUY /
BUY WITH CARE / DO NOT BUY verdict.

Standard library only. No network calls, no API key, no file reads
other than the input given on the command line.

Usage:
    python3 scripts/check.py --input holders.json --output report.json
"""

import argparse
import json
import sys

VERSION = "1.0.0"

# Verdict bands: (max score, verdict, meaning)
BANDS = [
    (19, "SAFE TO BUY", "No red flag found in the supplied facts"),
    (49, "BUY WITH CARE", "Real concentration risk — small size only, or wait for the supply to disperse"),
    (100, "DO NOT BUY", "Do not buy — one wallet or one group can move the price alone"),
]

FLAG_RULES = [
    # (flag, weight, condition, reason)
    ("top10_over_70pct", 30,
     lambda s: s["top10_pct_excl_lp"] > 70,
     "Top 10 holders own over 70% of supply — a few wallets can dump the float together"),
    ("top10_over_50pct", 20,
     lambda s: 50 < s["top10_pct_excl_lp"] <= 70,
     "Top 10 holders own over 50% of supply"),
    ("top10_over_35pct", 10,
     lambda s: 35 < s["top10_pct_excl_lp"] <= 50,
     "Top 10 holders own over 35% of supply"),
    ("top1_over_15pct", 20,
     lambda s: s["top1_pct_excl_lp"] is not None
     and s["top1_pct_excl_lp"] > 15,
     "Single largest wallet holds over 15% of supply"),
    ("top1_over_10pct", 10,
     lambda s: s["top1_pct_excl_lp"] is not None
     and 10 < s["top1_pct_excl_lp"] <= 15,
     "Single largest wallet holds over 10% of supply"),
    ("top1_over_5pct", 5,
     lambda s: s["top1_pct_excl_lp"] is not None
     and 5 < s["top1_pct_excl_lp"] <= 10,
     "Single largest wallet holds over 5% of supply"),
    ("dev_over_20pct", 20,
     lambda s: s["dev_team_pct"] is not None
     and s["dev_team_pct"] > 20,
     "Dev and team wallets hold over 20% of supply"),
    ("dev_over_10pct", 10,
     lambda s: s["dev_team_pct"] is not None
     and 10 < s["dev_team_pct"] <= 20,
     "Dev and team wallets hold over 10% of supply"),
    ("dev_over_5pct", 5,
     lambda s: s["dev_team_pct"] is not None
     and 5 < s["dev_team_pct"] <= 10,
     "Dev and team wallets hold over 5% of supply"),
    ("bundled_over_15pct", 15,
     lambda s: s["bundled_pct"] is not None
     and s["bundled_pct"] > 15,
     "Bundled sniper wallets hold over 15% of supply — one seller wearing many wallets"),
    ("bundled_over_10pct", 10,
     lambda s: s["bundled_pct"] is not None
     and 10 < s["bundled_pct"] <= 15,
     "Bundled sniper wallets hold over 10% of supply"),
    ("bundled_over_5pct", 5,
     lambda s: s["bundled_pct"] is not None
     and 5 < s["bundled_pct"] <= 10,
     "Bundled sniper wallets hold over 5% of supply"),
    ("holders_under_100", 15,
     lambda s: s["holder_count"] < 100,
     "Under 100 holders — too thin for one wallet not to move the price"),
    ("holders_under_300", 10,
     lambda s: 100 <= s["holder_count"] < 300,
     "Under 300 holders — a thin base"),
    ("holders_under_1000", 5,
     lambda s: 300 <= s["holder_count"] < 1000,
     "Under 1,000 holders — a small base"),
    ("many_whales", 10,
     lambda s: s["holders_over_1pct"] is not None
     and s["holders_over_1pct"] > 15,
     "Over 15 wallets each hold more than 1% of supply"),
    ("some_whales", 5,
     lambda s: s["holders_over_1pct"] is not None
     and 10 < s["holders_over_1pct"] <= 15,
     "Over 10 wallets each hold more than 1% of supply"),
]

GREEN_RULES = [
    ("dispersed_top10", lambda s: s["top10_pct_excl_lp"] <= 25,
     "Top 10 holders own 25% or less of supply — well dispersed"),
    ("small_top1", lambda s: s["top1_pct_excl_lp"] is not None
     and s["top1_pct_excl_lp"] <= 3,
     "Largest wallet holds 3% or less of supply"),
    ("no_dev_holdings", lambda s: s["dev_team_pct"] == 0,
     "Dev and team wallets hold nothing"),
    ("wide_base", lambda s: s["holder_count"] >= 5000,
     "5,000 holders or more — a wide base"),
    ("no_bundle", lambda s: s["bundled_pct"] is not None
     and s["bundled_pct"] <= 2,
     "Bundled wallets hold 2% or less of supply"),
    ("few_whales", lambda s: s["holders_over_1pct"] is not None
     and s["holders_over_1pct"] <= 5,
     "5 or fewer wallets hold over 1% each"),
]


def fail(message):
    print("error: " + message, file=sys.stderr)
    sys.exit(2)


def check_blockers(s):
    """Return a list of hard blockers. Any one ends the check at DO NOT BUY."""
    blockers = []
    if s["top1_pct_excl_lp"] is not None and s["top1_pct_excl_lp"] > 25:
        blockers.append({
            "id": "single_wallet_dominance",
            "reason": "Single wallet holds over 25% of supply — "
                      "one seller can crash the price alone",
        })
    if s["dev_team_pct"] is not None and s["dev_team_pct"] > 30:
        blockers.append({
            "id": "team_controls_supply",
            "reason": "Dev and team wallets hold over 30% of supply — "
                      "the team controls the float",
        })
    if s["bundled_pct"] is not None and s["bundled_pct"] > 25:
        blockers.append({
            "id": "sniper_bundle",
            "reason": "Bundled sniper wallets hold over 25% of supply — "
                      "one group controls a quarter of the token",
        })
    return blockers


def _pct(value, field):
    if value is None:
        return None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        fail(field + " must be a number or null")
    if value < 0 or value > 100:
        fail(field + " must be between 0 and 100")
    return float(value)


def score_snapshot(data):
    if not isinstance(data, dict):
        fail("input must be a JSON object")
    for field in ("token", "chain", "total_supply", "top10_pct_excl_lp",
                  "holder_count"):
        if field not in data or data[field] is None:
            fail("missing required field: " + field)
    if not isinstance(data["total_supply"], (int, float)) \
            or isinstance(data["total_supply"], bool) \
            or data["total_supply"] <= 0:
        fail("total_supply must be a number > 0")
    if not isinstance(data["holder_count"], (int, float)) \
            or isinstance(data["holder_count"], bool) \
            or data["holder_count"] < 1:
        fail("holder_count must be a number >= 1")
    top10 = _pct(data["top10_pct_excl_lp"], "top10_pct_excl_lp")

    holders_over_1pct = data.get("holders_over_1pct")
    if holders_over_1pct is not None:
        if not isinstance(holders_over_1pct, (int, float)) \
                or isinstance(holders_over_1pct, bool) \
                or holders_over_1pct < 0:
            fail("holders_over_1pct must be a number >= 0 or null")

    s = {
        "token": data["token"],
        "chain": data["chain"],
        "as_of": data.get("as_of"),
        "total_supply": float(data["total_supply"]),
        "top10_pct_excl_lp": top10,
        "top1_pct_excl_lp": _pct(data.get("top1_pct_excl_lp"), "top1_pct_excl_lp"),
        "dev_team_pct": _pct(data.get("dev_team_pct"), "dev_team_pct"),
        "bundled_pct": _pct(data.get("bundled_pct"), "bundled_pct"),
        "lp_pct": _pct(data.get("lp_pct"), "lp_pct"),
        "burn_pct": _pct(data.get("burn_pct"), "burn_pct"),
        "holder_count": int(data["holder_count"]),
        "holders_over_1pct": (int(holders_over_1pct)
                              if holders_over_1pct is not None else None),
    }

    flags = []
    score = 0
    for flag_id, weight, cond, reason in FLAG_RULES:
        try:
            hit = bool(cond(s))
        except (TypeError, ValueError):
            hit = False
        if hit:
            flags.append({"id": flag_id, "weight": weight, "reason": reason})
            score += weight

    green = []
    for flag_id, cond, reason in GREEN_RULES:
        try:
            hit = bool(cond(s))
        except (TypeError, ValueError):
            hit = False
        if hit:
            green.append({"id": flag_id, "reason": reason})

    blockers = check_blockers(s)
    score = min(score, 100)

    verdict = None
    for max_score, name, meaning in BANDS:
        if score <= max_score:
            verdict, meaning_text = name, meaning
            break
    if blockers:
        verdict, meaning_text = "DO NOT BUY", "Hard blocker — one wallet or group controls too much supply"

    return {
        "skill": "holder-distribution-checker",
        "version": VERSION,
        "token": s["token"],
        "chain": s["chain"],
        "as_of": s["as_of"],
        "total_supply": s["total_supply"],
        "top10_pct_excl_lp": s["top10_pct_excl_lp"],
        "top1_pct_excl_lp": s["top1_pct_excl_lp"],
        "dev_team_pct": s["dev_team_pct"],
        "bundled_pct": s["bundled_pct"],
        "lp_pct": s["lp_pct"],
        "burn_pct": s["burn_pct"],
        "holder_count": s["holder_count"],
        "holders_over_1pct": s["holders_over_1pct"],
        "risk_score": score,
        "verdict": verdict,
        "verdict_meaning": meaning_text,
        "hard_blockers": blockers,
        "flags": flags,
        "green_flags": green,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Score a token's holder distribution (0-100) with a "
                    "SAFE TO BUY / BUY WITH CARE / DO NOT BUY verdict.")
    parser.add_argument("--input", required=True,
                        help="holder snapshot JSON file")
    parser.add_argument("--output", required=True,
                        help="check report JSON file to write")
    args = parser.parse_args(argv)

    try:
        with open(args.input, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        fail("cannot read input: " + str(exc))

    report = score_snapshot(data)

    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")

    print("{token} ({chain}): {score}/100 — {verdict}".format(
        token=report["token"], chain=report["chain"],
        score=report["risk_score"], verdict=report["verdict"]))
    print("Top 10 holders: {pct}% of supply (excl. LP and burn)".format(
        pct=report["top10_pct_excl_lp"]))
    print("Holders: {count}".format(count=report["holder_count"]))
    for blocker in report["hard_blockers"]:
        print("HARD BLOCKER: " + blocker["reason"])
    for flag in report["flags"]:
        print("  +{weight} {reason}".format(
            weight=flag["weight"], reason=flag["reason"]))
    print("Report written to " + args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
