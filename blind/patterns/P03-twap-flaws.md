# P03 — TWAP Construction Flaws

**Core invariant:** A TWAP is only resistant to manipulation if the averaging window is
long enough, the observations are written in a way an attacker cannot forge, and the pool
has enough liquidity across that window.

**One-line test:** For every `observe()` / `consult()` / cumulative-price oracle: can the
attacker move the price within the observation window, or write/omit observations, at a
cost below the extractable value?

**Priority:** Conditional — a common near-miss cause when implemented with a short window,
missing history, forgeable observations, or a spot fallback.

**Flash-loan lens:** Often **not** flash-loan exploitable: a genuine multi-block TWAP
cannot be moved cheaply in one tx. Check whether the window is short, observation
history/cardinality can be bypassed, observations can be pre-seeded, or the code falls back
to spot.

---

## Mechanism

A TWAP is the time-weighted average of the pool price over a window `W`. It is only safe
if an attacker cannot hold the distorted price for a meaningful fraction of `W` cheaply.
Attack patterns:

1. **No TWAP at all** on a new collateral type — protocol lists an asset with raw spot.
2. **Window too short / one block.** Attacker pushes the price, waits one block, or calls
   at the boundary; with a short window and flash-loaned capital the average is dominated
   by the manipulated price.
3. **Cumulative price written from spot during a callback / same tx** — an attacker can
   insert an artificial observation through deposits/withdrawals or direct pool interaction.
4. **Cardinality not grown.** `observe()` window longer than history → reverts or wraps /
   only latest observation available. Protocol falls back to spot.
5. **Low-liquidity pool.** Even a long TWAP is cheap to skew if pool depth is small; cost
   to hold skew for the window vs profit. (See P10.)
6. **TWAP of a manipulable supply-based price** — attacker changes supply or burns tokens,
   moving the price series used for rewards (see P04).
7. **Spot used to check freshness / update the TWAP** — a "TWAP oracle" that updates its
   stored price from the current spot when called, or a keeper that writes spot, is just
   P01 with extra steps.
8. **Observation bookkeeping bugs** — `observationCardinality` initialized to 1, index
   wrap, timestamp overflow (pre-0.8), or protocol reading the wrong array index.

## Where to look

```
observe(               consult(               twap
cumulativePrice        price0CumulativeLast   price1CumulativeLast
getTimeElapsed         secondsAgos            observation
cardinality            increaseObservationCardinalityNext
period                 window                 averagePrice
latestTimestamp        priceCumulativeLast
```

Also review the **oracle setup / deployment scripts** (initial cardinality, pools added,
assets listed, minimum liquidity).

## Audit questions

1. What is the window `W` in seconds/blocks? How many observations are stored?
2. Is `increaseObservationCardinalityNext` called enough for `W`? If the requested
   window exceeds available history, what does the code do — revert, fall back to spot,
   or silently use a shorter window?
3. Can an attacker supply the observation / update the cumulative price in the same
   transaction (callback, deposit/withdraw, direct pool interaction)?
4. Is liquidity in the pool enough to hold a skew for `W`? Compute the cost.
5. Does the protocol fall back to spot when the TWAP is unavailable/stale? That fallback
   is the actual oracle.
6. Is the TWAP built from **one** pool? Could a new/fake pool or a second source be used?
7. Is the price derived from a manipulable supply/totalAssets formula (see P04) rather
   than just pool price?
8. Are there sanity bounds on the TWAP vs spot / secondary oracle?

## Feasibility checklist

- Estimate capital to move the pool by `p`; estimate the average distortion achieved if
  the attacker holds it for fraction `f` of window `W`.
- Profit condition: `extractable × distortion_fraction > capital_cost(f, W) + fees`.
- On a flash loan, the attacker must repay within one block; if the TWAP window requires
  multi-block exposure, the attack is more expensive (but not impossible with a
  multi-block / held position — do not dismiss without math).
- If there are fewer than `ceil(W / block_time)` observations available, the effective
  window is shorter than intended.

## Vulnerable vs safe

```solidity
// VULNERABLE — 30-second window on a shallow pool, fallback to spot
function getPrice() public view returns (uint256) {
    try pool.observe(30) returns (uint256 twap) { return twap; }
    catch { return spotFromSlot0(); } // fallback = exploitable
}

// SAFE — long window, adequate cardinality, no spot fallback, deviation bound
function getPrice() public view returns (uint256) {
    uint256 twap = oracle.consult(token, 30 minutes); // cardinality pre-grown
    uint256 ref  = feed.latestAnswer();               // independent source
    require(twap > 0 && within(twap, ref, 5), "deviation");
    return twap;
}
```

## Fix patterns

- Grow observation cardinality at deployment/liquidity-add time; verify requested window
  is covered.
- Use a window long enough that holding a skew is uneconomic (often ≥ 30–60 min on deep
  pools; longer for thin assets).
- Never fall back to spot on failure.
- Combine with an independent oracle + deviation bounds.
- Do not let unprivileged deposits/withdrawals write oracle observations in ways that
  inject manipulated prices; check how the oracle series is updated.
- For reward/payout use (P11), use a separate long TWAP / independent price and cap payout
  rates — do not let the payout price be set by the same transaction's trades.

## Common false positives

- A TWAP oracle used only as a reference with a wide deviation check while the primary
  price is an independent feed.
- Protocol using `observe()` TWAP on a deep pool with a long window and adequate
  cardinality and no spot fallback.
- Execution-level slippage checks (not a price oracle).
