# P12 — Perp / Options / Liquidation Settlement

**Core invariant:** Perpetual PnL, mark price, funding, options payout, and liquidation
engines are price sinks with leverage. A manipulable or predictable execution/mark price
or a liquidation design that lets bad debt accumulate turns a small price move into a
leveraged drain.

**One-line test:** For every perp/options/leverage/liquidation path, which price is used
at open, close, mark, settlement, and liquidation? Can attacker open and close around a
manipulated move, or force liquidations / bad debt?

**Priority:** High severity leverage multiplier — can be primary or a cross-tag with
manipulable spot/order-book/TWAP sources.

**Flash-loan lens:** Flash-loan relevant for same-tx open/close/settle, mark-price manipulation, or liquidation cascades. Check oracle update timing, OI/leverage/liquidation caps, funding/settlement freshness, and whether the protocol reads price before/after its own state updates.

---

## Mechanism

1. **Manipulated entry/exit or mark price** — open leveraged position at distorted low,
   close at real high; or repeated buys/sells at manipulated prices.
2. **Oracle timing / predictable update** — position around predictable oracle updates
   (P09).
3. **Liquidation with stale/wrong price** — stale price triggers unwarranted liquidations
   or zero-bid auctions.
4. **Liquidation cascade / bad debt** — inflated collateral + liquidation cascade drains
   protocol.
5. **Per-block caps prevent liquidations** — leveraged longs at inflated price;
   per-block liquidation caps or cooldown-style limits stop liquidating all toxic
   positions → bad debt.
6. **Options mispricing** — wrong/malformed price input makes options mispriced and paid
   out.
7. **Leverage + slippage guards absent** — swap path defeats margin slippage protection;
   sandwich or price manipulation on liquidity-add paths.

## Where to look

```
openPosition         openLong             openShort
closePosition        settle               liquidate
markPrice            indexPrice           entryPrice
liquidationPrice     fundingRate          pnl
getPnL               unrealized           margin
maxLiquidationsPerBlock  maxLeverage          openInterest
exercise             option               payout
auction              bid                  collateralFactor
```

For perp DEXs on any chain, check the price module used for PnL and liquidation; for
lending protocols, check the liquidation flow and bad-debt handling.

## Audit questions

1. **Which price for which step?** Open, close, mark, liquidation, funding. Are any of
   them manipulable spot/order book/vAMM (P01/P02/P09)?
2. Can attacker open and close in the **same transaction** around a price move? Is there
   a minimum holding period / cooldown?
3. **Max leverage / OI caps**: does leverage amplify the extractable value vs move cost?
   Are there position limits, per-block trade limits?
4. **Liquidation mechanics**: can attacker profitably trigger liquidations or push their
   own position into bad debt? Are liquidation caps blocking timely liquidation of toxic
   positions?
5. **Slippage protections**: can user-supplied swap paths bypass margin module slippage
   checks? Are price impact limits enforced on every path?
6. **Options**: is the pricing input validated (sanity bounds, source, freshness)?
   Can attacker buy mispriced options and immediately exercise?
7. **Bad debt socialization**: what happens when collateral is insufficient — insurance
   fund, auto-deleverage, socialized loss? Can attacker drain LP/insurance?
8. **Oracle fallback/freshness** for settlement: does it use the same price as normal
   trading, with deviation bounds?

## Feasibility checklist

- Profit = position size × manipulated price delta × leverage − fees − funding − price
  impact of moving the oracle. Leverage can make even a small distortion profitable.
- Check max position size / OI cap to bound extractable value.
- Check whether the attacker can reverse the price move and close at fair price in the
  same tx, and whether the protocol pauses/marks suspicious activity.
- For liquidation attacks: cost to push price + acquire collateral vs liquidation bonus
  and bad debt captured.

## Vulnerable vs safe

```solidity
// VULNERABLE — PnL settled at instantaneous order-book/vAMM price, same-tx open+close
function pnl(address user) public view returns (int256) {
    return (currentPrice() - entry[user]) * size[user]; // currentPrice manipulable
}

// SAFE — independent mark/TWAP, cooldown, leverage caps, liquidation guard
function settle(address user) internal returns (int256) {
    require(block.timestamp >= lastTrade[user] + MIN_HOLD, "cooldown");
    uint256 p = oracle.twap(asset, 30 minutes);
    require(within(p, lastMark, 5), "deviation");
    return (int256(p) - int256(entry[user])) * int256(size[user]);
}
```

## Fix patterns

- Use an independent, manipulation-resistant mark/index price (TWAP + multi-source).
- Add minimum hold time / anti-same-tx settlement, per-block trade limits, leverage and
  open-interest caps.
- Enforce price impact/slippage limits on **all** swap paths, including margin modules and
  multi-hop routes.
- Fix liquidation design so caps cannot trap toxic positions; use auction/backstop
  mechanisms; watch bad debt.
- Validate options pricing inputs with bounds and freshness; pause on anomalies.
- Circuit breakers on large price moves; auto-deleveraging/insurance fund.

## Common false positives

- Perp using a robust independent oracle with TWAP, deviation bounds, cooldowns, and caps —
  verify each path (entry/exit/mark/liquidation).
- Liquidation caps accompanied by other defenses (pause, auction extension, bad-debt fund)
  and not blocking liquidation of unhealthy positions.
- Options pricing validated with independent spot + sanity bounds.
