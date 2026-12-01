---
name: holder-distribution-checker
description: Check a token's holder distribution before buying — top-10 holder share, dev and team wallets, bundled sniper wallets, and holder count — with a SAFE TO BUY, BUY WITH CARE, or DO NOT BUY verdict. No network, no API key.
summary: Read a token's holder facts before buying, score the concentration risk, and say plainly whether the supply is dispersed enough to buy.
version: 1.0.0
tags:
  - holder distribution
  - whale concentration
  - top holders
  - dev wallets
  - bundled wallets
  - sniper wallets
  - trading
  - crypto
  - onchain
keywords:
  - holder distribution check
  - top holders percent
  - whale concentration
  - dev wallet holdings
  - bundled wallets
  - holder count
  - token concentration risk
use_cases:
  - Check whether a token's supply is concentrated in a few wallets before buying it
  - See how much of the supply the dev and team wallets still hold
  - Spot bundled sniper wallets that can dump together
  - Decide whether a low holder count makes a token too thin to trade
  - Explain to a user exactly why a token's holder base is dangerous
docs_url: https://github.com/mrsaepudin40/holder-distribution-checker
---

# Holder Distribution Checker

Check a token's holder distribution before buying: the top-10
holders' share of supply, the single largest wallet, what the
dev and team wallets still hold, how much sits in bundled
sniper wallets, and how many holders there are at all — scored
0 to 100, with a verdict of SAFE TO BUY, BUY WITH CARE, or
DO NOT BUY.

Use this skill when the user asks whether a token is safe to
buy, how concentrated its supply is, whether the dev can dump
on holders, whether snipers bundled the launch, or whether a
token has enough holders to trade safely.

Do NOT use it to check a pool's liquidity lock (that is the
liquidity-lock-checker's job), to check an upcoming unlock
(that is the token-unlock-checker's job), to audit a wallet's
approvals (that is the token-approval-audit's job), to value a
token, or to predict a price. A SAFE TO BUY verdict is not a
guarantee: a dispersed supply can still fall, and facts the
snapshot does not list cannot be scored.

## What this skill does NOT do

This skill never trades, signs, approves, or pays anything on
its own. Every state-changing action — a buy, a sell, an
approval — needs the user's explicit instruction for that
exact token, on that chain, at that time. A check report is
not an instruction to trade. A DO NOT BUY verdict is not an
instruction to sell.

It never fetches the holder facts itself and never checks a
contract on its own. The facts in the snapshot — holder shares,
dev wallets, bundled wallets, holder count — are gathered by
the agent from the block explorer's holder list; the checker
only scores the facts in the input file.

## Requirements

Python 3, a terminal, and read and write access to the working
files. No network calls, no API key, nothing to install. The
checker is `scripts/check.py`, standard library only,
self-contained. The holder facts in the input are gathered by
the agent from the explorer; the checker only does the scoring
on the numbers in the input file.

## Workflow

### 1. Gather the holder snapshot

Ask for the token and the chain, then read the holder facts
from the block explorer — the holder list, the top wallets,
the dev and team wallets, the liquidity pair address — and
build one JSON object in the format in
`reference/holder-rules.md`:

- `token`, `chain`: what is being checked.
- `as_of`: the date the snapshot was taken.
- `total_supply`: total token supply.
- `top10_pct_excl_lp`: share of supply held by the top 10
  holders, EXCLUDING the liquidity pair address and the burn
  address. This exclusion matters: a pair holding 40% of
  supply is locked liquidity, not a whale.
- `top1_pct_excl_lp`: share held by the single largest holder,
  same exclusion (`null` when unknown).
- `dev_team_pct`: share held by known dev and team wallets
  (`null` when unknown — never guess which wallets are the
  dev's).
- `bundled_pct`: share held by wallets funded from the same
  source at launch — the sniper bundle (`null` when unknown).
- `lp_pct`: share held in the liquidity pair, for context.
- `burn_pct`: share held in the burn address, for context.
- `holder_count`: number of holders.
- `holders_over_1pct`: how many wallets hold over 1% each
  (`null` when unknown).

A missing fact scores as no flag — never as safe. When a fact
cannot be confirmed, put `null`, not a guess. When the user
has no real token yet, offer
`examples/sample-holders-safe.json` as a test first, and say
clearly that it is invented sample data, not a real token.

Refuse a snapshot that is not JSON, or that lacks `token`,
`chain`, `total_supply`, `top10_pct_excl_lp`, or
`holder_count`. Never invent a holder share, a dev wallet, a
bundle, or a holder count.

### 2. Run the checker

Run the checker from the skill folder. It writes a check
report and prints the verdict.

```bash
python3 scripts/check.py --input holders.json --output report.json
```

The checker reads only the input file given on the command
line. It makes no network calls and reads no other file. If
it exits with an error, report the error exactly and do not
hand-write a check report to replace it.

### 3. Present the check and get the go-ahead

Report the check before any trade:

- The verdict: SAFE TO BUY, BUY WITH CARE, or DO NOT BUY,
  with the risk score.
- The top-10 share, the largest single wallet, the dev and
  team share, the bundled share, and the holder count.
- Every hard blocker, when there is one: a single wallet over
  25% of supply, dev and team over 30%, or a sniper bundle
  over 25%.
- Every flag, with its weight and reason, so the user sees
  exactly what is wrong with the holder base.
- The green flags, when there are any, so the user sees what
  checked out.

A DO NOT BUY verdict means do not buy that token — one wallet
can move the price alone. A BUY WITH CARE verdict means small
size only, or wait for the supply to disperse. A SAFE TO BUY
verdict still means re-check before every trade — holders sell
and bundles form every day. Get the user's explicit go-ahead
before any trade, even for a report that says SAFE TO BUY.

### 4. Trade and verify

After the user's explicit instruction to trade, trade only
the token and size the user named. Then read the holder list
back from the explorer and confirm nothing changed between
the check and the trade. When the holder facts moved, or a
trade fails, stop, report the reason, and do not retry by
changing the inputs. Never mark a token safe from the attempt
alone.

## Files

- `SKILL.md` — this workflow.
- `scripts/check.py` — the complete checker in dependency-free
  Python 3. Run it as shown above. It takes `--input` and
  `--output`.
- `reference/holder-rules.md` — the snapshot schema, the flag
  weights, the hard blockers, and the verdict bands.
- `examples/sample-holders-safe.json` — an invented token with
  a dispersed base: top 10 hold 22%, largest wallet 2.5%, dev
  0%, bundle 1%, 12,400 holders. Its check report is in
  `examples/sample-report-safe.json`.
- `examples/sample-holders-risky.json` — an invented token
  with a middling base: top 10 hold 48%, largest wallet 8%,
  dev 8%, bundle 6%, 950 holders. Its check report is in
  `examples/sample-report-risky.json`.
- `examples/sample-holders-danger.json` — an invented token
  with a captured supply: top 10 hold 82%, largest wallet 31%,
  dev 35%, bundle 28%, 64 holders. Its check report is in
  `examples/sample-report-danger.json`.

## Provenance

Built from proven trading practice: never buy a token whose
top 10 holders can dump the float together; treat dev wallets
over 20% as sell pressure until proven otherwise; a launch
bundle over 15% is one seller wearing many wallets; and a
token with under 300 holders is thin enough for one wallet to
move the price. The rules come from real onchain experience:
holder concentration is the quietest rug signal — the chart
looks fine right up until the biggest wallet sells.
