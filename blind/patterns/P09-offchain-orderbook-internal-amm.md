# P09 — Off-Chain / Order-Book / Internal AMM / Predictable Update

**Core invariant:** Prices sourced from an order book midpoint, last trade, internal AMM /
vAMM, off-chain pricing module, or a predictably-timed update can be moved or front-run by
an attacker who can trade, self-trade, or time the update.

**One-line test:** Is any value-moving price sourced from best bid/ask/midpoint, last
trade, an internal AMM/vAMM curve, an off-chain signer's arbitrary module, or an oracle
whose update schedule is known and manipulable?

**Priority:** High for perp DEXs, order-book/RFQ protocols, and non-EVM ecosystems where
prices derive from internal markets or off-chain modules.

**Flash-loan lens:** Flash-loan relevant when vAMM/order-book/last-trade/same-block-fill pricing updates synchronously inside the tx. Check update timing, TWAP/deviation bounds, self-trade rules, and whether midprice is read before or after the attacker's fill.

---

## Mechanism

1. **Order-book midpoint / BBO** — oracle = `(bestBid + bestAsk) / 2` or last trade.
   Attacker places aggressive trades / spoofs the book / crosses spreads to move the
   midpoint, then opens/closes leveraged positions or borrows at the distorted mark.
   Thin books make this cheap.
2. **Internal AMM / vAMM** — protocol's own pool formula sets price; attacker self-trades
   or manipulates pool weights/skew with low or no real liquidity. Watch for deposit/burn
   paths that skew the curve with little or no real capital.
3. **Block/order-fill-derived price** — price computed from fills in the current block:
   attacker self-trades both sides to push the volume-weighted average or block-fill
   ratio.
4. **Predictable oracle update** — oracle updates on a known schedule or from a known
   input; attacker positions before/after the update and captures the delta.
5. **Stale/arbitrary off-chain module** — off-chain pricing service or keeper can submit
   prices without on-chain validation/bounds, or the module misprices instruments.
6. **Self-trade / wash-trade** — attacker controls both sides, moving volume-weighted or
   TWAP-of-trades prices.

## Where to look

```
bestBid               bestAsk               bestBidAsk
midpoint              midPrice              lastPrice
getMidPrice           oraclePrice           markPrice
indexPrice            vamm                  getPrice
blockVolume           blockNotional         fillPrice
publishTime           updateAt              nextUpdate
heartbeat             offchain              submitPrice
latestTrade           tradePrice            quote(
weight                skew
```

Also review off-chain pricing modules / keepers / bots in the repo, oracle update
schedules, and order-book matching engines or perp DEX adapters.

## Audit questions

1. **What exactly is the price?** Midpoint? Last trade? Volume-weighted average? A vAMM
   formula? Write it down.
2. **Who can influence the inputs?** Any trader? Does the attacker need capital, or can
   they self-trade / wash-trade with near-zero net cost?
3. **Book depth:** how much size is needed to move best bid/ask or last trade? Compare
   with extractable value.
4. **Can attacker be both sides?** Are self-trades allowed? Is there a cancel/spoof rate?
   Is there a per-account/per-block cap?
5. **Timing:** is the oracle update predictable (cron, block number, keeper tx visible in
   mempool)? Can the attacker front-run the update or trade at the stale pre-update
   price and settle at post-update?
6. **Validation:** does the protocol validate off-chain prices against an independent
   on-chain price / bounds / deviation / confidence? Is there a dispute/finality window?
7. **Internal AMM accounting:** does the formula allow attacker to skew weights via
   deposits/burns with no real liquidity?
8. **Perp specifics:** entry, mark, settlement, liquidation price — which one uses which
   source? Can open+close happen in the same tx at manipulated prices?

## Feasibility checklist

- Midpoint/order-book: cost = spread + fees + book impact; profit = position size × price
  distortion × leverage/PnL.
- vAMM/internal AMM: cost = deposit/liquidity required; check whether deposits are
  instant and withdrawable.
- Predictable update: attacker captures the delta between pre-update and post-update price
  with leverage; check fees, funding, max position, and whether the update is in a
  different tx the attacker can sandwich.
- Off-chain module: if arbitrary price submission is possible by a compromised/ lax
  signer, treat like P08.

## Vulnerable vs safe

```solidity
// VULNERABLE — instantaneous order-book midpoint, no TWAP/deviation
function markPrice() external view returns (uint256) {
    return (bestBid + bestAsk) / 2;
}

// SAFE — independent index price, TWAP, bounds, and update validation
function markPrice() external view returns (uint256) {
    uint256 idx = oracle.indexTwap(asset, 30 minutes);
    require(within(idx, lastValidPrice, 5), "deviation");
    require(block.timestamp - lastUpdate >= MIN_INTERVAL, "cooldown");
    return idx;
}
```

## Fix patterns

- Use an independent, manipulation-resistant index price (external oracle or multi-venue
  median/TWAP), not a single book's midpoint or last trade.
- If using an internal AMM/vAMM, add manipulation guards, limits on deposit skew, and an
  independent price cross-check.
- Make updates non-predictable or use TWAP over filled orders; add front-running
  protection and cooldowns; require price bounds and confidence intervals on off-chain
  submissions.
- Add position limits, leverage caps, per-block trade/liquidation caps, and circuit
  breakers on price jumps.
- Two-step settlement / delay on liquidation and PnL realization where possible.

## Common false positives

- Order-book data used only for display / user quoting with slippage bounds.
- Off-chain price submission with strong threshold signatures + bounds + timelock +
  on-chain cross-check — document the residual trust.
- vAMM with real liquidity and an independent oracle guard; confirm the attacker cannot
  cheaply skew it.
