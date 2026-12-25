# Pattern Cards — Oracle Manipulation

Thirteen protocol-agnostic attack-pattern cards, plus a flash-loan execution lens and a
live target-discovery guide. Each card has the invariant, mechanism, where to look, audit
questions, feasibility math, safe/vulnerable code, fix patterns, and common false
positives. The cards focus on mechanism reasoning, not protocol-name recall.

| ID | Card | Why it matters |
|---|---|---|
| [P01](P01-amm-spot-price.md) | AMM Spot Reserve Price | The dominant bug: live DEX reserves as oracle |
| [P02](P02-concentrated-liquidity-slot0.md) | Concentrated-Liquidity slot0 / Tick | `slot0` / V3 LP valuation is instant-manipulable |
| [P03](P03-twap-flaws.md) | TWAP Construction Flaws | Short windows, missing cardinality, spot fallback |
| [P04](P04-share-receipt-valuation.md) | Share / Receipt / NAV / Conversion-Rate Valuation & Donation | Share-price / NAV / exchange-rate inflation via donation or pool imbalance; self-issued receipt collateral |
| [P05](P05-readonly-reentrancy.md) | Read-Only Reentrancy in Price Paths | Transient oracle state during pool callbacks |
| [P06](P06-stale-frozen-oracle.md) | Stale / Frozen Oracle & Freshness | Frozen feeds, old rounds, hardcoded floors, bad fallbacks |
| [P07](P07-oracle-misconfiguration.md) | Oracle Misconfiguration | Wrong feed, decimals, missing rate, immutable/stale config |
| [P08](P08-oracle-update-authority.md) | Oracle Update Authority / Signer | Permissionless writers, weak signatures, compromised keys |
| [P09](P09-offchain-orderbook-internal-amm.md) | Off-Chain / Order-Book / Internal AMM | Midpoints, vAMMs, self-trades, predictable updates |
| [P10](P10-thin-liquidity-single-source.md) | Thin-Liquidity / Price Formation / Few-Source Oracle | Small pumps or branded feeds tracking thin markets; sources; caps vs depth |
| [P11](P11-reward-payout-consumer.md) | Reward / Payout / Interest Consumer | Spot price used in rewards/fees/interest, not just borrow |
| [P12](P12-perp-options-settlement.md) | Perp / Options / Liquidation Settlement | Leveraged price sinks, liquidation cascades, bad debt |
| [P13](P13-price-consumer-accounting.md) | Price-Consumer Accounting Edge Case | Duplicates, sync/burn, snapshot timing, cap bypasses, state reuse |

## Execution shape: flash-loan vs staged/multi-block

If the goal is specifically **flash-loan-funded oracle manipulation**, start with
[`flash-loan-execution.md`](flash-loan-execution.md) **before** or alongside the pattern
cards. It explains providers/callbacks, atomic attack sequencing, fee math, pattern-by-
pattern relevance, a PoC skeleton, and flash-loan kill criteria. Atomic flash-loan paths
and staged/multi-block paths are both first-class; do not discard a candidate because it
needs held capital, multiple transactions, or a push-oracle update.

Highest flash-loan relevance: **P01, P02, P04, P05, P09, P11, P12, P13**, with **P10** as
a price-formation/liquidity modifier (often tagged with P01). Conditional: **P03** (only if
window/history/spot-fallback is atomic). Usually **not** flash-loan bugs: **P06, P07,
P08** (report them as free-money/authority bugs first). P11/P13 flash evidence is often
in the payout/accounting path rather than classic pool spot pricing. Many P04/P10 paths
(direct donation, receipt-token exchange-rate inflation, thin-market price pressure,
branded/push feeds tracking shallow markets) are staged/multi-block and should be
evaluated with the same rigor rather than rejected for lacking a one-tx PoC.

## Live target discovery

If the user asks you to **find protocols to audit** or to run a live DefiLlama search
rather than giving you a repository, start with
[`protocol-discovery.md`](protocol-discovery.md). It covers current protocol-metadata
filtering, source verification, code triage, confidence levels, and the candidate report
format. It needs web/HTTP and source access; use current data only and never historical
exploit/incident pages or fields.

## How to use these cards

1. Start with `../AGENTS.md` — complete the consumer-first valuation-surface worksheet
   for all markets/assets before deep-diving any oracle adapter or peripheral contract.
2. Read the **relevant** card(s) when you reach that stage; do not load all 13 at once into
   a context if you can avoid it.
3. For each candidate finding, fill in the card's **feasibility checklist** before
   reporting it. A finding without an economic calculation is a hypothesis.
4. **Evaluate primitives both alone and in combination.** A valuation is often
   `units/shares × exchange rate/index × oracle price`, and components can multiply. Do
   not reject a vector in isolation if another manipulable factor, large attacker share
   of a receipt token, cap-bypassing transfer, or thin market could make the combination
   profitable.
5. Verify the invariant against the target code and live/fork state; reason from the code
   and mechanics, not from protocol names. Do not cite remembered incident names, dates,
   or transaction hashes as evidence.

## Priority order (typical frequency)

1. **P01 / P04 / P10 / P07** — most common primary classes: spot AMM prices, LP/share
   valuation, thin liquidity, misconfiguration.
2. **P06 / P11 / P08 / P13** — stale feeds, reward consumers, update authority, accounting.
3. **P02 / P03 / P09 / P05 / P12** — concentrated liquidity, TWAP flaws, off-chain/internal
   prices, read-only reentrancy, perp/liquidation mechanics.

Never stop after finding one issue: these classes often co-occur (e.g. P08 writer + P01
spot; LP oracle view = P04 + P05; thin market = P10 + P01; lending receipt-token donation
+ mint-only cap bypass + thin-market price inflation = P04 + P13 + P10).
