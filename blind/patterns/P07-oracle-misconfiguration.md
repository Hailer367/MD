# P07 — Oracle Misconfiguration

**Core invariant:** A price feed must be the right asset, the right quote currency, the
right decimals, the right transformation (e.g. exchange rate × price), and sanity-bounded.
Configuration mistakes turn a "correct" oracle into a free-money faucet.

**One-line test:** For every asset/feed mapping, verify feed address → asset, base/quote
direction, decimals/scale, exchange-rate multiplication, cached/immutable vs live, and
min/max sanity checks.

**Priority:** High — configuration mistakes are a frequent and frequently missed source
of free money. Audit every asset/feed mapping.

**Flash-loan lens:** Usually free money with **no flash loan** (wrong feed/decimals/rate). If caps or available liquidity limit single-tx extraction, a flash loan may amplify borrowing against the mispriced asset; report the misconfiguration as primary.

---

## Mechanism

Misconfigurations vary but fall into repeatable categories:

| Subclass | What can go wrong | Concrete check |
|---|---|---|
| **Wrong asset/feed mapping** | Asset A priced with an asset B feed; vault pointed at a different token's contract | compare feed `description()`, asset address, symbol/decimals |
| **Scale / decimals error** | 6 vs 18 decimals; scale factor wrong by 10^n; missing feed-decimals division | trace every multiplication/division against feed and token decimals |
| **Missing exchange-rate multiply** | derives-asset price uses base feed without multiplying by the wrapper/underlying rate | check wrapper/restaking/LP conversion path |
| **Reversed base/quote** | feed returns USD per token vs token per USD; inverted pair | verify quote direction against a known source |
| **Wrong contract pointer** | oracle references a different token's contract or pool | compare every configured address to the intended asset |
| **Immutable/static price** | oracle hardcodes a rate that no longer matches market | check whether stored rate updates and how far it has drifted |
| **Missing bounds/sanity** | no min/max, zero/negative accepted, absurd values pass | test extreme feed answers and negative/zero values |
| **Bad oracle integration** | new asset integrated with wrong config, missing fallback, or wrong source | diff new listing config against established assets |
| **Stale config snapshot** | snapshot exchange rate diverges from live rate and triggers liquidations | compare snapshot vs live rate and update cadence |

## Where to look

- Oracle adapter contracts / price feed registries (`PriceOracle`, `OracleLib`,
  `getAssetPrice`, `getPrice`, `_getPrice`, `assetSources`, `feeds[asset]`).
- Deployment/config scripts, JSON configs, governance proposals that add assets or set
  feeds (search repo for feed addresses and asset config).
- Every `latestRoundData` / `latestAnswer` call: check the feed address's on-chain
  `description()`, `decimals()`, and base/quote.
- Math around the feed: is there a `* exchangeRate`, `/ 1e8`, `* 1e18`, `decimals()`
  conversion? Are token decimals assumed (6 vs 18)?
- Any hardcoded/immutable price, rate, or scale factor.

## Audit questions

For **each** priced asset:

1. **Identity:** feed address → what does `description()` say? Is it the same asset?
   Same chain? Same wrapper (staked vs wrapped asset, wrapper vs underlying)?
2. **Direction:** is it `ASSET/USD` or `USD/ASSET`? Does the code invert when needed?
3. **Decimals:** feed decimals (often 8, sometimes 18) vs token decimals (6, 8, 18) vs
   protocol precision. Is every division/multiplication scaled correctly?
4. **Derived assets:** if asset is a receipt/restaking/LP token, does the oracle multiply
   by the live exchange rate? Is the exchange rate source correct and fresh? Is it
   immutable when it should be live?
5. **Sanity:** are there min/max bounds, zero check, deviation vs another source? Would a
   10^12× wrong answer be caught?
6. **Pipeline:** is there a transform chain (e.g. exchange rate, decimals, snapshot) where
   one step can be misconfigured or shown stale? Was the config changed recently (diff)?
7. **Fallback:** if primary fails, what's used? Is the fallback priced the same asset/unit?
8. **New listings:** was the asset added with an oracle that hasn't been tested? Is the
   test suite verifying prices against ground truth?

## Feasibility checklist

- A mispriced asset is immediately exploitable if attacker can acquire/deposit it and
  borrow more than cost. Compute `borrowable = inflated_price × LTV` vs purchase price.
- If mispricing is only a few %, check whether liquidation of healthy positions or
  borrow at wrong LTV is still profitable after gas/fees.
- Check if asset can be bought in size; for liquid staking tokens, wrapping cost.

## Vulnerable vs safe

```solidity
// VULNERABLE — no rate, wrong scale, no bounds
(uint256 price) = oracle.getAssetPrice(stakedAsset); // returns stakedAsset/USD? actually ETH/USD?
return amount * price / 1e18;                        // ignores stakedAsset/ETH exchange rate

// SAFE — explicit asset, scale, rate, bounds, and cross-check
uint256 ethUsd = priceFeed[ETH].latestAnswerChecked();
uint256 stakedPerEth = stakedAsset.exchangeRate();   // validated / bounded
uint256 price = ethUsd * stakedPerEth / 1e18;
require(price >= minPrice && price <= maxPrice, "sanity");
require(within(price, secondaryOracle.price(stakedAsset), 5), "deviation");
return amount * price / 1e18;
```

## Fix patterns

- Per-asset config review + automated invariant tests: for every asset, assert
  `oraclePrice(asset)` ≈ manual ground-truth price within a tolerance in fork tests.
- Explicit decimals/scale handling using feed `decimals()` and token `decimals()`, not
  assumed constants.
- Multiply by exchange rate for yield-bearing/restaking/LST/LRT/LP tokens; source the rate
  correctly.
- Add min/max bounds, zero check, deviation check against a secondary source.
- Prefer immutable/verified feed registries; add timelocks and review for config changes.
- Never hardcode a rate that can drift; if using a snapshot rate, verify it matches the
  live rate within bounds.

## Common false positives

- Feed address verified correct against on-chain `description()`, decimals handled,
  exchange rate included, bounds and deviation checks present.
- Hardcoded price only for a stable pegged asset with an active circuit breaker and
  redemption guarantee (still flag if depeg possible).
