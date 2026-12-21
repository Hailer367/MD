# P06 — Stale / Frozen Oracle & Freshness

**Core invariant:** An oracle price that is older than the asset's heartbeat, frozen by
the provider, or replaced by a hardcoded floor/fallback is not a price — it is a stale
claim an attacker can trade against.

**One-line test:** Does the code call `latestRoundData()` / `latestAnswer()` / a push
oracle `getPrice()` without validating `updatedAt`, round completeness, staleness vs
heartbeat, positive price, and without a harsh fallback/floor?

**Priority:** High when reachable — stale/frozen feeds are often free-money bugs that do
not require borrowed capital.

**Flash-loan lens:** Not usually flash-loan-caused: a stale/frozen/mispriced feed is already wrong without borrowed capital. Flash loans only amplify extraction or loop around caps; do not force a flash-loan narrative — check atomicity and repeatability separately.

---

## Mechanism

The protocol trusts the last oracle answer even when it no longer reflects market price.
Attack paths:

1. **Feed frozen during volatility** — a feed returns its last answer while the market
   collapses. Attacker buys the asset cheaply, deposits at the stale high price, and
   borrows other assets. A stale oracle during a crash can also let liquidators win
   zero-bid auctions.
2. **Stale report remains usable** — an old but syntactically valid report can still open
   and close a leveraged position at a wrong price in one transaction.
3. **No freshness/rate-limit on updates** — protocol accepts updates without validating
   freshness or enforcing rate limits; attacker moves the price, opens low, closes high.
4. **Hardcoded floor / minimum price** — protocol clamps price at a floor, so when market
   is far below, collateral is overvalued.
5. **Fallback on stale** — when the primary feed goes stale it falls back to par or a
   constant while the asset trades far away, letting an attacker mint unbacked assets.
6. **Push-oracle staleness + gas/fee conditions** — stale price usable during volatile
   windows when updates are expensive or delayed.
7. **Liquidation-specific staleness** — stale price triggers wrongful liquidations or
   zero-bid auctions.

Missing checks in `latestRoundData`:
- `updatedAt == 0` / too old (`block.timestamp - updatedAt > heartbeat`)
- `answeredInRound < roundId` (carry-over stale round)
- `answer <= 0`
- `roundId == 0`
- L2 sequencer uptime feed not checked
- feed heartbeat different per asset; hardcoded timeout too generous

## Where to look

```
latestRoundData(     latestAnswer(        updatedAt
answeredInRound      roundId              startedAt
getPriceUnsafe(      publishTime          getPrevPriceUnsafe
heartbeat            staleness            maxDelay
minAnswer            maxAnswer            minimumPrice
fallback             lastPrice            lastUpdated
```

Also read the **oracle adapter** and protocol config (per-asset heartbeat, min/max price,
fallback settings, price clamps, keeper update scripts).

## Audit questions

1. Is `updatedAt` checked? Against what heartbeat? Is the heartbeat tighter than the
   asset's real volatility?
2. Is `answeredInRound >= roundId` checked? Is `answer > 0` checked?
3. What happens when the price is stale — revert, use last value, clamp to a floor, or
   fall back to a different source? Any of the latter three can be attacked.
4. Is there a **min price floor** (`max(answer, 0.10e8)`) or max cap? Can market trade
   far outside the clamp?
5. Can an attacker force the stale window (pause updates, grief keeper, congest gas)?
6. Are liquidations using the same stale price? Can attacker buy underpriced collateral
   or trigger bad-debt liquidations?
7. Is push-oracle freshness enforced (`publishTime`, confidence ratio)?
8. Does the protocol rely on an **updateable** stored price that a keeper must push? What
   if the keeper is late or the update is predictable (see P09)?
9. Are there rate limits / max jump per update and circuit breakers on large deviations?
10. For L2: check sequencer uptime / grace period too.

## Feasibility checklist

- Compare stale price vs current market price; if difference × LTV > ~0, borrow/arb is
  profitable.
- Check available liquidity to buy the underpriced asset and protocol liquidity to borrow.
- Check whether the feed is frozen deliberately/indefinitely or only stale for a window an
  attacker can create.
- For liquidations: can attacker acquire collateral at stale/zero price; is there bad debt.

## Vulnerable vs safe

```solidity
// VULNERABLE — no freshness, no round check, no floor awareness
(, int256 answer,,,) = feed.latestRoundData();
return uint256(answer);

// SAFE — full validation + breaker + no exploitable clamp
(uint80 roundId, int256 answer, , uint256 updatedAt, uint80 answeredInRound) =
    feed.latestRoundData();
require(answer > 0, "non-positive");
require(updatedAt != 0 && block.timestamp - updatedAt <= heartbeat[asset], "stale");
require(answeredInRound >= roundId, "stale round");
require(answer >= minPrice[asset] && answer <= maxPrice[asset], "bounds");
return uint256(answer);
```

## Fix patterns

- Enforce `updatedAt`, `answeredInRound`, `answer > 0`, roundId != 0 for every feed.
- No hardcoded floors or silent fallbacks; stale → revert / pause the market (or use a
  circuit breaker), not fall back to a different price.
- Circuit breakers on large jumps; per-update deviation / rate limits.
- For push oracles: check `publishTime`/`timestamp` freshness and confidence interval;
  for L2 add sequencer uptime check.
- Per-asset heartbeats chosen from actual feed update cadence; monitor and auto-pause on
  staleness.
- Liquidation mechanisms: auction parameters / bad-debt handling that can't be exploited
  by stale prices; add fallback price only with independent deviation bounds.

## Common false positives

- Strict freshness check + market pause on stale + circuit breakers + no clamp/fallback.
- Feed intentionally frozen only for a paused / deprecated market with no borrows.
- Stale check present but heartbeat set absurdly high relative to asset volatility — still
  flag it.
