# P10 — Thin-Liquidity / Price Formation / Few-Source Oracle

**Core invariant:** The security of a price oracle is bounded by **how its price is
formed** and the depth and diversity of its sources — not merely by who can write the
feed. If one shallow market or one/two sources can determine the price, an attacker can
move it for less than the profit. A branded, permissioned, or push oracle that tracks a
thin underlying market is not automatically safe.

**One-line test:** For every priced asset, list the source markets and how each price is
formed, then estimate how much capital moves that price (atomically or across blocks)
relative to extractable value. Are there enough independent, deep sources and outlier
resistance, and do caps/LTV match actual liquidity?

**Priority:** High — thin-liquidity/few-source oracles are a major manipulation class and
often combine with P01, P04, and P13.

**Flash-loan lens:** Thin markets are the cheapest place to move a spot price, but
thin-pool spot attacks usually classify as primary P01. Many few-source/median/branded
feed attacks use held capital, inventory accumulation, or repeated cross-block pushes
rather than a single atomic loan; both execution shapes are valid. Compare pool depth
and source quality to extractable value, model the cost of moving and sustaining the
price, and check caps/median/outlier defenses.

---

## Mechanism

- **Illiquid token as collateral**: attacker buys/pumps a low-liquidity token, oracle
  (even a median or TWAP) reflects the pump, attacker borrows liquid assets. A tiny
  notional can inflate collateral by orders of magnitude when the asset trades in only one
  or two thin venues.
- **Single source / fake pool**: oracle selects one pool or accepts attacker-created
  pools as price sources.
- **Oracle source selection flaws**: median of few sources can be dominated; outlier
  filter disabled; sources list stale/duplicated; asset has one trading venue.
- **Locking arbitrage**: attacker prevents the pool from rebalancing so the distorted
  price persists.
- **Staged price pressure / branded feed following a thin market**: a permissioned or
  push oracle does not have to be directly writable to be economically movable. It may
  aggregate one or two shallow venues or track spot/mid prices; repeated swaps or held
  inventory can push those venues across blocks until the feed updates. A static fork
  showing no feed move after a local swap is not proof of safety — evaluate price
  formation and how the feed would reprice if the market were pushed.
- **Cap-to-liquidity mismatch and receipt-token amplification**: a listing or supply cap
  can allow exposure far larger than the asset's real depth, especially if the cap is
  measured in shares/deposits while direct transfers/donations bypass it. If the asset is
  deposited into a lending receipt token, recognized collateral is
  `shares × exchangeRate × oraclePrice`; thin-liquidity price inflation and exchange-rate
  inflation can multiply (see P04).
- **Auction/borrow cascade**: thin collateral enables liquidation cascades and bad debt.

## Mandatory per-asset liquidity triage

Before deep-diving any oracle adapter's bytecode, fill in a row for every priced asset
(and every market where it is used as collateral). Update the table as you learn more;
live market state and source code should be inspected together.

| Field | What to record |
|---|---|
| Valuation chain | `shares × exchange rate × price` or LP/perp formula; what else multiplies the price |
| Price source(s) & formation | venues/data sources, spot vs TWAP, aggregation/median rules, update mechanism, heartbeat |
| On-chain depth | pool TVL / active tick liquidity, float, number of venues, holders, available inventory |
| Cost to move price | capital to shift price 25/50/100% or to a target, for one tx and for a staged/multi-block push |
| Protocol limits | supply/borrow caps, LTV/collateral factor, isolation, borrowable liquidity |
| Max extractable | recognized collateral × LTV, capped by protocol liquidity/caps |
| Risk ratio | max extractable / manipulation cost; red-flag when ≥ 1 or caps exceed depth |
| Live-state anomalies | inspect deployed/fork state: balances, totalSupply, exchange rate, caps, oracle config, liquidity |

Prioritize newly listed or thin assets, but inspect live deployed market state for every
asset; do not spend the entire audit inside one oracle adapter before completing the
asset/market triage.

## Where to look

- Oracle source configuration per asset: list of feeds/markets, weights, quorum, median
  logic, number of sources, and how each feed constructs its answer (spot/TWAP/CEX/
  on-chain venues, update mechanism, heartbeat, keeper cadence).
- On-chain liquidity for collateral tokens: pool depth, active liquidity, volume,
  holders, number of markets; is the token listed on major venues or only one DEX?
- Protocol thresholds: minimum liquidity, collateral/supply/borrow caps, LTV, listing
  review checks, isolated-market limits; whether caps cover total underlying exposure.
- `median`, `sources`, `feeds[]`, `getPriceWithSources`, `quorum`, `outlier`,
  `deviation`, `minLiquidity`, `pools[]`, `priceSource`, `heartbeat`, `updatedAt`,
  `supplyCap`, `borrowCap`, `collateralFactor`.

## Audit questions

1. **For each asset**: how many independent expensive-to-manipulate sources feed the
   oracle? Is it 1? 2? A single DEX pool? A single CEX?
2. **How is the price formed?** Not just who can update it: which venues/data sources
   feed the feed, spot or TWAP, aggregation/median rules, update cadence? Can a
   branded/permissioned/push feed follow a thin market if that market is pushed?
3. What is the market cap / pool depth / active liquidity of the asset relative to how
   much a borrower can extract from the protocol? Small token = high manipulation risk.
   What capital moves the price 25/50/100%, and what does it cost to hold that move
   across blocks until a push oracle updates?
4. Does the oracle filter outliers / use median? What if a majority of sources are
   attacker-controlled or thin?
5. Can the attacker create a pool or feed that becomes a source (permissionless source
   registration)?
6. Is a TWAP used on the thin source? A TWAP is still unsafe if the pool is tiny and the
   cost of manipulation is low (see P03); a multi-block TWAP may be costly atomically
   but still beatable with held capital.
7. Are listing caps / supply caps / borrow caps / LTV enforced for newly added or illiquid
   assets? Are caps and borrowable liquidity larger than the cost to move the asset's
   price? Do caps bound total underlying exposure, or only mint/deposit paths (see P13)?
8. Does the protocol cap total exposure to thin assets or require a liquidity floor?
9. Can the attacker prevent arbitrage (locks, rate limits, isolated markets)?
10. On a static fork, does the oracle fail to move after a local swap? Treat that as a
    limitation of the fork, not proof the oracle is safe — model price formation,
    multi-block updates, and staged cost.
11. If the thin asset is deposited into a receipt/vault token and used as collateral,
    does price inflation combine with exchange-rate/donation inflation? What is the
    combined recognized value?

## Feasibility / risk score

For each collateral asset, rough manipulation score:

```
manipulation_cost ≈ capital to move and sustain price to target
                    (single-tx depth and staged/multi-block cost, fees, slippage)
recognized_collateral ≈ shares × exchange_rate × oracle_price
extractable      ≈ recognized_collateral × LTV × protocol_liquidity_factor
risk             = extractable / manipulation_cost
```

Also: source count `n`; an oracle with `n ≤ 2`, majority-thin sources, or a branded/push
feed tracking a shallow venue is a red flag. If the asset's total on-chain liquidity is
`< protocol TVL` or `< max borrowable amount`, treat as high risk. A small cap only helps
if it bounds total exposure and cannot be bypassed by direct transfers, donations, or
secondary receipt tokens.

## Vulnerable vs safe

```solidity
// VULNERABLE — single thin pool is the only source
function price(token) external view returns (uint256) {
    return dexPair[token].spotPrice(); // one shallow pool
}

// SAFE — diversified sources, outlier-resistant aggregation, caps for thin assets
function price(token) external view returns (uint256) {
    uint256[] memory ps = gatherSources(token); // ≥ N deep sources
    uint256 p = median(ps);
    require(ps.length >= minSources[token], "sources");
    require(within(p, maxSource(ps), 10) && within(p, minSource(ps), 10), "dispersion");
    return p;
}
// plus: per-asset borrowing cap, liquidity floor, no permissionless source creation
```

## Fix patterns

- Diversify oracle sources and require deep, independent venues; use median with
  outlier checks and source-count minimums. Do not assume a permissioned, off-chain, or
  branded feed is resistant — verify its underlying venues and aggregation.
- Never let users/permissionless actors register arbitrary price sources; whitelist
  pools via factory + liquidity checks.
- Apply per-asset collateral caps, borrow caps, and LTV reductions for thin/volatile assets;
  size caps relative to actual liquidity depth, add supply caps on new listings, and
  ensure caps bound total exposure including direct transfers/donations.
- Use TWAPs over long windows on deep pools; combine with liquidity checks.
- Monitor pool depth and automatically pause/adjust assets whose liquidity falls.
- For assets with insufficient depth: delist or price conservatively / disallow borrowing.

## Common false positives

- Mature assets with deep multi-source oracles, high-liquidity venues, caps and deviation
  checks; verify price formation actually uses the deep venues.
- Thin asset listed only as isolated collateral with a tiny total-exposure supply/borrow
  cap and no cross-market borrow — verify caps are actually small and cannot be bypassed
  through direct transfers/donations or receipt-token exchange-rate inflation.
- A source is thin but the protocol's oracle ignores it or bounds its weight — verify.
- A branded/permissioned feed whose price is genuinely based on deep, diverse venues with
  meaningful deviation bounds and whose asset caps are below manipulation cost — still
  check multi-block/staged price pressure rather than assuming update authority equals
  safety.
