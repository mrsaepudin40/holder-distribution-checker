# Holder distribution rules

How a holder snapshot is scored: the schema, the flag weights,
the hard blockers, and the verdict bands. The checker
(`scripts/check.py`) implements exactly these rules.

## Snapshot schema

One JSON object. Required: `token`, `chain`, `total_supply`,
`top10_pct_excl_lp`, `holder_count`. Everything else is
optional, but a missing fact scores as no flag — never as safe.

All percentage fields are shares of `total_supply`. The
`top10_pct_excl_lp` and `top1_pct_excl_lp` figures MUST exclude
the liquidity pair address and the burn address: a pair
holding 40% of supply is locked liquidity, not a whale, and
counting it would flag every healthy token.

| Field | Type | Meaning |
| --- | --- | --- |
| `token` | string | Token symbol or name, e.g. `SAFECOIN` |
| `chain` | string | Chain, e.g. `BSC` |
| `as_of` | string | Date the snapshot was taken, e.g. `2026-12-01` |
| `total_supply` | number | Total token supply |
| `top10_pct_excl_lp` | number (0–100) | Share held by the top 10 holders, excluding LP pair and burn |
| `top1_pct_excl_lp` | number (0–100) or `null` | Share held by the single largest holder, same exclusion |
| `dev_team_pct` | number (0–100) or `null` | Share held by known dev and team wallets |
| `bundled_pct` | number (0–100) or `null` | Share held by wallets funded from the same source at launch |
| `lp_pct` | number (0–100) or `null` | Share held in the liquidity pair, for context |
| `burn_pct` | number (0–100) or `null` | Share held in the burn address, for context |
| `holder_count` | number | Number of holders |
| `holders_over_1pct` | number or `null` | How many wallets hold over 1% each |

## Hard blockers

Any one of these ends the check at DO NOT BUY, whatever the score:

1. **Single wallet dominance** — `top1_pct_excl_lp > 25`. One
   wallet holds over a quarter of the supply and can crash the
   price alone.
2. **Team controls supply** — `dev_team_pct > 30`. The team
   holds over 30% of the supply; the float is theirs to sell.
3. **Sniper bundle** — `bundled_pct > 25`. Wallets funded from
   one source at launch hold over a quarter of the supply —
   one group wearing many wallets.

## Flag weights

Score is 0–100 (higher = riskier), capped at 100. Weights add up.

| Weight | Flag | Condition |
| --- | --- | --- |
| +30 | `top10_over_70pct` | top 10 hold over 70% of supply |
| +20 | `top10_over_50pct` | top 10 hold over 50% of supply |
| +10 | `top10_over_35pct` | top 10 hold over 35% of supply |
| +20 | `top1_over_15pct` | largest wallet holds over 15% |
| +10 | `top1_over_10pct` | largest wallet holds over 10% |
| +5 | `top1_over_5pct` | largest wallet holds over 5% |
| +20 | `dev_over_20pct` | dev and team hold over 20% |
| +10 | `dev_over_10pct` | dev and team hold over 10% |
| +5 | `dev_over_5pct` | dev and team hold over 5% |
| +15 | `bundled_over_15pct` | bundled wallets hold over 15% |
| +10 | `bundled_over_10pct` | bundled wallets hold over 10% |
| +5 | `bundled_over_5pct` | bundled wallets hold over 5% |
| +15 | `holders_under_100` | under 100 holders |
| +10 | `holders_under_300` | under 300 holders |
| +5 | `holders_under_1000` | under 1,000 holders |
| +10 | `many_whales` | over 15 wallets hold more than 1% each |
| +5 | `some_whales` | over 10 wallets hold more than 1% each |

Green flags (no weight, shown for what checked out): top 10
hold 25% or less; largest wallet 3% or less; dev and team
hold nothing; 5,000 holders or more; bundled wallets 2% or
less; 5 or fewer wallets hold over 1% each.

## Verdict bands

| Score | Verdict | Meaning |
| --- | --- | --- |
| 0–19 | SAFE TO BUY | No red flag found in the supplied facts |
| 20–49 | BUY WITH CARE | Real concentration risk — small size only, or wait for the supply to disperse |
| 50–100 | DO NOT BUY | Do not buy — one wallet or one group can move the price alone |
| any hard blocker | DO NOT BUY | Regardless of score |

## Worked examples

- **SAFECOIN** (sample-holders-safe): top 10 hold 22%, largest
  wallet 2.5%, dev 0%, bundle 1%, 12,400 holders, 4 wallets
  over 1% — no flags, **0/100, SAFE TO BUY**.
- **RISKYCOIN** (sample-holders-risky): top 10 hold 48%,
  largest wallet 8%, dev 8%, bundle 6%, 950 holders, 11
  wallets over 1% — +10 concentration, +5 top wallet, +5
  dev, +5 bundle, +5 thin base, +5 whales — **35/100,
  BUY WITH CARE**.
- **DUMPCOIN** (sample-holders-danger): top 10 hold 82%,
  largest wallet 31%, dev 35%, bundle 28%, 64 holders, 22
  wallets over 1% — three hard blockers, flags totalling 110
  capped at **100/100, DO NOT BUY**.
