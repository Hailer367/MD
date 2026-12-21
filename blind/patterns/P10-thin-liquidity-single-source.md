# P10 — Thin-Liquidity / Few-Source Oracle

**Core invariant:** The security of a price oracle is bounded by the depth and diversity
of its sources. If one shallow market or one/two sources can determine the price, an
attacker can move it for less than the profit.

**One-line test:** For every priced asset, list the source markets and sources. Can an
attacker dominate the price with small capital relative to protocol TVL? Are there enough
independent sources and outlier resistance?

**Priority:** High — thin-liquidity/few-source oracles are a major manipulation class and
often combine with P01.

**Flash-loan lens:** Thin markets are the cheapest place to move a spot price, but
thin-pool spot attacks usually classify as primary P01. Many few-source/median attacks
use own capital, CEX prices, or multi-block pushes rather than a single atomic loan. For a
flash-fundable P10 candidate, compare pool depth/source count to extractable value, verify
the move can happen atomically (not just via low liquidity), and check caps/median/outlier
defenses.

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
- **Auction/borrow cascade**: thin collateral enables liquidation cascades and bad debt.

## Where to look

- Oracle source configuration per asset: list of feeds/markets, weights, quorum, median
  logic, number of sources.
- On-chain liquidity for collateral tokens: pool depth, volume, holders, number of
  markets; is the token listed on major venues or only one DEX?
- Protocol thresholds: minimum liquidity, collateral cap, LTV, listing review checks.
- `median`, `sources`, `feeds[]`, `getPriceWithSources`, `quorum`, `outlier`,
  `deviation`, `minLiquidity`, `pools[]`, `priceSource`.

## Audit questions

1. **For each asset**: how many independent expensive-to-manipulate sources feed the
   oracle? Is it 1? 2? A single DEX pool? A single CEX?
2. What is the market cap / pool depth of the asset relative to how much a borrower can
   extract from the protocol? Small token = high manipulation risk.
3. Does the oracle filter outliers / use median? What if a majority of sources are
   attacker-controlled or thin?
4. Can the attacker create a pool or feed that becomes a source (permissionless source
   registration)?
5. Is a TWAP used on the thin source? A TWAP is still unsafe if the pool is tiny/deep
   cost of manipulation is low (see P03).
6. Are listing caps / supply caps / borrow caps enforced for newly added or illiquid
   assets? Are they above the manipulation cost?
7. Does the protocol cap total exposure to thin assets or require a liquidity floor?
8. Can the attacker prevent arbitrage (locks, rate limits, isolated markets)?

## Feasibility / risk score

For each collateral asset, rough manipulation score:

```
manipulation_cost ≈ capital_to_move_price_to_target (from pool depth)
extractable      ≈ collateral_value_recognized × LTV × protocol_liquidity_factor
risk             = extractable / manipulation_cost
```

Also: source count `n`; an oracle with `n ≤ 2` or majority-thin sources is a red flag.
If the asset's total on-chain liquidity is `< protocol TVL` or `< max borrowable amount`,
treat as high risk.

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
  outlier checks and source-count minimums.
- Never let users/permissionless actors register arbitrary price sources; whitelist
  pools via factory + liquidity checks.
- Apply per-asset collateral caps, borrow caps, and LTV reductions for thin/volatile assets;
  add supply caps on new listings.
- Use TWAPs over long windows on deep pools; combine with liquidity checks.
- Monitor pool depth and automatically pause/adjust assets whose liquidity falls.
- For assets with insufficient depth: delist or price conservatively / disallow borrowing.

## Common false positives

- Mature assets with deep multi-source oracles and high-liquidity venues, with caps and
  deviation checks.
- Thin asset listed only as isolated collateral with a tiny supply/borrow cap and no
  cross-market borrow — verify caps are actually small.
- A source is thin but the protocol's oracle ignores it or bounds its weight — verify.
