# P02 — Concentrated-Liquidity slot0 / Tick

**Core invariant:** A Uniswap V3-style pool's `slot0` price (`sqrtPriceX96`) is the
*instantaneous* price. A vault or lending market that values LP positions or assets from
`slot0` / current tick can be manipulated in one transaction, often with far less capital
than a V2 pool because liquidity is concentrated in a narrow range.

**One-line test:** Does any valuation call `slot0()`, `currentTick()`, `getTotalAmounts()`
on a V3/CL position, or convert `sqrtPriceX96` to a price without using `observe()` TWAP
and bound checks?

**Priority:** High — concentrated-liquidity pools can be moved cheaply within their active
range even when total TVL looks deep.

**Flash-loan lens:** Flash-loan atomic: swap through active liquidity in one tx to push
`slot0`/tick, value LP/shares at the extreme, then swap back and repay. Check fee tier,
tick liquidity, and whether LP mint/burn happens inside the same tx.

---

## Mechanism

1. A V3 pool's active liquidity `L` may be thin around the current tick even if the pool
   has large TVL in other ranges.
2. Attacker swaps across the range with a flash loan, pushing `sqrtPriceX96` far from the
   true price (or driving it to an extreme / near-zero).
3. Protocol reads `slot0` / computes LP position value via `getTotalAmounts()` or
   `currentTick()` and believes the collateral or vault share is worth vastly more (or
   less).
4. Attacker borrows against the inflated value, or mints shares cheap / redeems shares
   expensive, then reverses the swap.

Concentrated liquidity makes the price impact **non-linear**: crossing a tick can jump
the price dramatically when there is little liquidity at that range. A "deep TVL" pool
can still be shallow at the tick. Also watch for **no bounds checks** — extreme
`sqrtPriceX96` can produce `price = 0`, `type(uint256).max`, or revert.

## Variants

| Variant | Signal to confirm |
|---|---|
| `slot0()` used directly as price | price = `sqrtPriceX96` math; no TWAP or fallback |
| V3 LP position valued via `getTotalAmounts()` / `currentTick()` | vault share price derived from a V3 position at the live tick |
| Missing bounds check → extreme price | oracle returns `type(uint256).max` / near-infinite or zero price |
| Liquidity-gradient pool | narrow active range / low active liquidity around spot |
| Fake position / manipulated tick | fabricated or attacker-supplied LP position marked at an absurd value |
| V3 spot in withdraw logic | live pool price used to settle withdrawals or share redemptions |

## Where to look

```
slot0(              sqrtPriceX96        currentTick(       ticks(
observe(            increaseObservationCardinalityNext(
liquidity(          getTotalAmounts(    IUniswapV3Pool
position(           positions(          feeGrowthInside
getAmountsForLiquidity(                 LiquidityAmounts
```

Trace any "share price", "collateral value", "NAV", or "withdraw amount" that comes from a
V3 pool. Also check V4 / other V3-style forks (same math, different structs).

## Audit questions

1. Is the price `slot0` (instant) or `observe()` TWAP? If `observe()`, what window and is
   the observation cardinality sufficient? (see P03)
2. If LP positions are valued: does the code use the pool's `slot0` tick + `liquidity`,
   or a fair-price formula that still depends on the manipulated tick?
3. Is there a sanity range on `sqrtPriceX96`, tick, and the resulting price (min/max,
   zero check, overflow check)?
4. How much active liquidity sits in the current tick range? Compute the cost to push the
   tick out of range and the resulting price.
5. Can an attacker create a fake position / NFT / pool that the protocol accepts? Is the
   position manager and pool whitelisted?
6. Does the protocol value the position at the **lower/upper** tick boundaries or at
   `slot0`? Is `getTotalAmounts` clamped to position range?
7. Is a secondary independent oracle / deviation check used?

## Feasibility checklist

- Get active liquidity `L` and the tick spacing / liquidity distribution around spot.
- Estimate swap size to move `sqrtPriceX96` to target tick using
  `Δ√P = Δx / L` (within the current range); remember crossing a tick changes `L`.
- Compare cost (swap fee tiers 0.01%/0.05%/0.3%/1%, slippage, flash fee) against
  protocol extraction.
- Check whether a **single-block** move is enough (yes for slot0) or whether the code
  averages over time.

## Vulnerable vs safe

```solidity
// VULNERABLE — instant slot0 price used to value collateral
(uint160 sqrtPriceX96,,,) = pool.slot0();
uint256 price = (uint256(sqrtPriceX96) * 1e18) >> 96;
collateralValue = amount * price / 1e18;

// SAFE — TWAP via observe(), deviation guard, and bounds
(int24 tickAvg,,) = pool.observe(secondsAgos);        // 30-min window
uint256 twapPrice = tickToPrice(tickAvg);
require(twapPrice >= MIN_PRICE && twapPrice <= MAX_PRICE, "bounds");
require(spotWithinDeviation(twapPrice, pool), "deviation");
collateralValue = amount * twapPrice / 1e18;
```

For LP valuation, use a TWAP tick over a window and compute amounts at that tick
**and/or** use `getTotalAmounts` only with an external fair-price sanity check; do not
trust `getTotalAmounts()` from a manipulable tick alone.

## Fix patterns

- Never use `slot0()` for value-moving prices. Use `observe()` with a meaningful window
  and adequate cardinality (check `liquidity()`/`observationCardinality`).
- Add explicit price/tick bounds; guard `sqrtPriceX96 == 0` and overflow.
- For vault share pricing, use internal accounting or an independent oracle; value LP
  positions with TWAP and cap position weight.
- Validate the pool and position manager against a factory allowlist; reject unknown pools.
- Add deposit/withdraw fees, withdrawal delays, or per-block caps against repeated
  share-price arbitrage.

## Common false positives

- V3 pool used for **execution** with user-supplied `amountOutMinimum` (slippage-protected)
  is not an oracle bug.
- TWAP via `observe()` validated by a second oracle — verify window/cardinality, not just
  the presence of `observe`.
- View helpers not consumed in state-changing logic.
