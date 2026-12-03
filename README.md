# Holder Distribution Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py)
[![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/holder-rules.md)

Check a token's holder distribution before buying — top-10
holder share, dev and team wallets, bundled sniper wallets,
and holder count — scored 0 to 100, with a **SAFE TO BUY**,
**BUY WITH CARE**, or **DO NOT BUY** verdict.

No network calls. No API key. Python 3 standard library only.

## Quick start

```bash
python3 scripts/check.py --input holders.json --output report.json
```

Example output:

```
DUMPCOIN (Solana): 100/100 — DO NOT BUY
Top 10 holders: 82.0% of supply (excl. LP and burn)
Holders: 64
HARD BLOCKER: Single wallet holds over 25% of supply — one seller can crash the price alone
HARD BLOCKER: Dev and team wallets hold over 30% of supply — the team controls the float
HARD BLOCKER: Bundled sniper wallets hold over 25% of supply — one group controls a quarter of the token
```

## How it works

1. Gather the holder facts (top-10 share excluding the LP
   pair and burn address, largest wallet, dev and team share,
   bundled share, holder count) into one JSON snapshot — see
   `reference/holder-rules.md` for the schema.
2. Run `scripts/check.py` on the snapshot. It scores the
   concentration risk and writes a JSON report.
3. Read the verdict before any trade: **SAFE TO BUY** (0–19),
   **BUY WITH CARE** (20–49), or **DO NOT BUY** (50–100, or
   any hard blocker).

Hard blockers — any one ends the check at DO NOT BUY:

- **Single wallet dominance** — one wallet holds over 25% of
  supply (excluding LP and burn).
- **Team controls supply** — dev and team wallets hold over
  30% of supply.
- **Sniper bundle** — bundled wallets hold over 25% of supply.

## Examples

Three invented snapshots with verified reports, in `examples/`:

| Snapshot | Result |
| --- | --- |
| `sample-holders-safe.json` | **0/100 — SAFE TO BUY** (top 10 hold 22%, dev 0%, 12,400 holders) |
| `sample-holders-risky.json` | **35/100 — BUY WITH CARE** (top 10 hold 48%, dev 8%, bundle 6%, 950 holders) |
| `sample-holders-danger.json` | **100/100 — DO NOT BUY** (top 10 hold 82%, largest wallet 31%, dev 35%, bundle 28%, 64 holders, 3 hard blockers) |

## Files

- `SKILL.md` — the full workflow for an agent using this skill.
- `scripts/check.py` — the checker (dependency-free Python 3).
- `reference/holder-rules.md` — snapshot schema, flag weights,
  hard blockers, verdict bands, worked examples.
- `examples/` — three sample snapshots and their verified
  check reports.

## What it does NOT do

It never trades, signs, approves, or pays anything. It never
fetches holder facts itself — the snapshot is gathered by the
agent from the block explorer's holder list. A SAFE TO BUY
verdict is not a guarantee, and a DO NOT BUY verdict is not
an instruction to sell. Every trade needs the user's explicit
instruction.

## License

MIT — see `LICENSE`.
