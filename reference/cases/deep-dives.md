# Oracle Manipulation — Worked Case Breakdowns

Sixteen representative incidents across the pattern cards. Each shows the full
`source → manipulation → consumer → extraction` chain and the question an auditor should
have asked. Full descriptions for all 166 cases are in `data/oracle_cases_tagged.json`
and `cases/index.md`; DeFiHackLabs reproductions matched to cases live in
`benchmark/dfhl_pocs/`.

---

## 1. Harvest Finance — Curve pool imbalance + vault share pricing (O006, P04)

**Loss:** ~$24M · Oct 2020 · Ethereum

- **Source:** Curve y-pool (USDT/USDC) balance ratio used to value fTokens / vault shares.
- **Move:** $50M flash loan skewed the y-pool; attacker deposited/withdrew repeatedly
  (~30 times in 7 minutes), minting fTokens when the pool valuation was depressed and
  redeeming when normal.
- **Consumer:** vault `deposit`/`withdraw` priced shares from the manipulable Curve state.
- **Why missed by generic audit:** the vault math is "correct"; the bug is that the
  valuation input is a live pool state. No reentrancy, no access-control issue.
- **Questions:** What is the share-price formula? Which pool inputs can be moved in one
  tx? Are deposit and redeem both priced from the same live state? Any cooldown/fee?
- **Fix:** internal accounting / manipulation-resistant LP oracle; deposit/withdraw fees;
  per-block caps.
- **PoC:** `benchmark/dfhl_pocs/2020-10/HarvestFinance_exp.sol` (mainnet fork block 11,129,473).

## 2. Inverse Finance — Curve LP collateral (O035, P04/P01)

**Loss:** ~$5.8M · Jun 2022 · Ethereum

- **Source:** `yvcrv3crypto` (Curve tricrypto LP) price from pool state.
- **Move:** flash-borrow 27K wBTC, swap into Curve tricrypto to inflate LP price.
- **Consumer:** borrow DOLA against inflated LP collateral.
- **Questions:** Can LP price be moved in one tx? Is there an independent price or
  virtual-price bound? What is the LTV vs cost to move?
- **Fix:** TWAP/EMA of LP price with deviation bounds; borrow caps.

## 3. Zunami Protocol — donation inflates share price (O069, P04)

**Loss:** ~$2.1M · Aug 2023 · Ethereum

- **Source:** `calcTokenPrice = total_holdings / token_supply`.
- **Move:** attacker donated assets to inflate `total_holdings`, raising price per UZD
  share ~3.5×, then withdrew.
- **Consumer:** withdrawal valued shares by that formula.
- **Questions:** Does the share price count raw `balanceOf(this)` / `total_holdings`?
  Can anyone donate? Is there a virtual shares offset or internal accounting?
- **Fix:** internal `totalAssets` not updated by transfers; deposit/withdraw fees; cap
  share-price jumps.

## 4. BonqDAO — Tellor reporter posts arbitrary price (O055, P08)

**Loss:** ~$1.8M realized (nominal $120M) · Feb 2023 · Polygon

- **Source:** TellorFlex last reported value read directly, no TWAP/dispute delay/bounds.
- **Move:** attacker staked 10 TRB to become a reporter, posted an arbitrary wALBT price,
  minted 98.65M BEUR against near-worthless collateral, then reversed the price to
  liquidate other troves.
- **Consumer:** BEUR minting against collateral; trove liquidations.
- **Questions:** Who can write the price? What stake/cost? Bounds? Dispute window?
  Median over reporters? What does the protocol do if the reporter is malicious?
- **Fix:** threshold/multi-reporter oracles, bounds, dispute period, sane stake economics.

## 5. Typus Perp — missing assertion + access control on `update_v2` (O117, P08)

**Loss:** ~$3.44M · Oct 2025 · Sui

- **Source:** protocol's custom price oracle, updater `update_v2`.
- **Move:** called `update_v2` with arbitrary price pairs due to missing assertion and
  improper access control.
- **Consumer:** perp trading / settlement at attacker-set prices.
- **Questions:** Who can call every price writer? What validation runs before storing?
- **Fix:** strict role gate, input bounds, independent price cross-check, timelock.

## 6. MakerDAO — stale oracle + zero-bid liquidations (O004, P06)

**Loss:** ~$8.3M · Mar 2020 · Ethereum

- **Source:** Maker Medianizer oracle failed to update during 43% ETH crash.
- **Move:** liquidators bid zero DAI for collateral worth millions (62K ETH); 36% of
  liquidations zero-bid → bad debt.
- **Consumer:** liquidation auction pricing; no freshness/keeper liveness protection.
- **Questions:** What happens to liquidations when the oracle stalls? Are auction
  parameters/bid floors protective? Can stale price be used for liquidations?
- **Fix:** freshness checks, circuit breakers/pause, auction parameters, keeper incentives.
- **Note:** also check the live-vs-stale source in O147 Solido Cash (stale SOLID fell back
  to ~par → unbacked CASH minted).

## 7. Venus LUNA — frozen feed + hardcoded floor (O032, P06)

**Loss:** ~$11.2M · May 2022 · BSC

- **Source:** Chainlink LUNA feed froze at $0.10 (protocol hardcoded a $0.10 minimum).
- **Move:** bought LUNA far below $0.10, deposited as collateral valued at $0.10, borrowed
  other assets.
- **Consumer:** borrow against LUNA collateral.
- **Questions:** Is there a `max(answer, floor)` clamp? What if the feed stalls? Is there a
  market pause on extreme deviation?
- **Fix:** no hardcoded floors, stale detection with market pause, circuit breakers.

## 8. Yearn yUSDT — oracle pointer misconfiguration (O059, P07)

**Loss:** ~$11.5M · Apr 2023 · Ethereum

- **Source:** yUSDT vault oracle referenced Fulcrum's USDC contract instead of USDT.
- **Move:** wrong share price allowed minting 1.2 quadrillion yUSDT from 10K USDT, then
  selling for $11.5M.
- **Consumer:** vault deposit/withdraw pricing.
- **Questions:** For every asset, verify the feed/contract address actually matches the
  asset; does it price the right token and units?
- **Fix:** config verification, invariant tests asserting oracle price ≈ ground truth per
  asset on a fork, timelocked config changes.

## 9. Moonwell cbETH — missing exchange-rate multiply (O122, P07)

**Loss:** ~$1.78M · Feb 2026 · Base

- **Source:** cbETH oracle configured as ETH/USD price (≈$1.12) without multiplying by
  cbETH/ETH exchange rate (~2,200× missing).
- **Move:** borrow against mispriced cbETH / trigger abnormal liquidations.
- **Consumer:** lending market collateral valuation/liquidation.
- **Questions:** For LST/LRT/yield-bearing assets: is `price = rate × underlying`? Was
  the oracle config generated/handwritten? Does a sanity test compare to market price?
- **Fix:** multiply by live exchange rate, add bounds + deviation checks, automated config
  tests.

## 10. Weft V2 — wrong price feed valuation (O156, P07)

**Loss:** ~$47K · Aug 2026 · Radix

- **Source:** `Default PriceFeed` valued HUG at ~1,330 XRD vs real ~0.000131 XRD (~10M×).
- **Move:** bought HUG cheaply; used a still-enabled `flash_remove_collateral` /
  `flash_add_collateral` path despite normal HUG deposits being disabled; borrowed.
- **Consumer:** collateral valuation.
- **Questions:** Is there an allowlist of enabled collateral paths? Does the disabled
  asset still have a path? Are oracle values sanity-bounded vs market?
- **Fix:** disable all entry paths for delisted assets; bounds; re-review configs.

## 11. Mango Markets — thin market + perp collateral (O042, P10/P12)

**Loss:** ~$115M · Oct 2022 · Solana

- **Source:** liquidity-sensitive price feeds for MANGO spot/perp from thin venues.
- **Move:** $5M position pumped MANGO spot on another account, making perp collateral
  worth $423M; borrowed $110M+ across assets.
- **Consumer:** collateral valuation + borrow.
- **Questions:** How deep are the venues? Can one account dominate price? Are collateral
  caps / position limits tied to liquidity?
- **Fix:** multi-venue oracle, liquidity-based caps, isolate illiquid collateral, lower
  LTV, position limits.

## 12. Bonzo Lend — $5 SAUCE → $9M via Supra oracle (O144, P10/P08)

**Loss:** ~$9.05M · Jul 2026 · Hedera

- **Source:** Supra oracle accepted a fabricated SAUCE price inflated ~12 orders of
  magnitude.
- **Move:** deposited 250 SAUCE (~$5) as collateral, pushed fabricated price, borrowed
  6.63M USDC + 34.5M WHBAR.
- **Consumer:** borrow against SAUCE collateral.
- **Questions:** Why can a single thin asset be a collateral with no caps? Does the oracle
  validate against secondary sources/bounds? Can an oracle reporter/push be manipulated?
- **Fix:** source diversity, sanity bounds, collateral caps for thin assets, incident
  pause.

## 13. Papertrade — order-book midpoint, no TWAP (O162, P09/P12)

**Loss:** ~$1.28M · Oct 2026 · HyperEVM

- **Source:** Hyperliquid ETH order-book midpoint / BBO, instantaneous.
- **Move:** external trades moved the midpoint while opening/closing highly leveraged
  synthetic positions; PnL settled at manipulated price.
- **Consumer:** perp execution + PnL settlement against the Martingaler LP.
- **Questions:** Which price for entry/exit/mark? Is it a midpoint/last trade? Any TWAP,
  deviation guard, cooldown? Can open+close happen in one tx?
- **Fix:** independent index/TWAP, deviation bounds, min hold, leverage/OI caps.

## 14. Vesper Finance — V3 oracle returns infinite price (O024, P02)

**Loss:** ~$3.37M · Nov 2021 · Ethereum

- **Source:** Uniswap V3 oracle (slot0/tick math) with missing bounds checks.
- **Move:** pushed price to an extreme → oracle returned infinite VUSD price → attacker
  claimed unlimited collateral and borrowed.
- **Consumer:** collateral valuation/borrow.
- **Questions:** Does the code bound `sqrtPriceX96`/tick and check overflow/zero? Does it
  use `slot0` vs TWAP? What happens at price extremes?
- **Fix:** TWAP + explicit min/max price bounds + overflow-safe math + independent check.

## 15. Conic Finance — read-only reentrancy on Curve LP oracle (O064, P05/P04)

**Loss:** ~$3.26M + $300K · Jul 2023 · Ethereum

- **Source:** CurveLPOracleV2 reading live Curve LP virtual price.
- **Move:** reentered the lending/omnipool via the Curve pool's ETH-transfer callback while
  LP state was transiently inconsistent; read inflated LP price; drained ETH omnipool.
- **Consumer:** LP collateral valuation during the callback window.
- **Questions:** Can the source pool call out before finalizing state? Does the oracle
  check the pool lock or use a cached/TWAP price? Is the borrow atomic with the callback?
- **Fix:** reject reads when source pool is locked; stale/cached oracle; no same-tx price
  dependency across callbacks.

## 16. ElevateFi — spot-pumped staking principal (O139, P11/P01)

**Loss:** ~$16K (repeated 100×) · May 2026 · Polygon

- **Source:** Uniswap V2 EFI/DAI pair spot, raw reserves.
- **Move:** flash-loaned buying pressure inflated EFI spot; staking recorded $2.5M principal
  for 713.5 EFI, repeated 100 times; payout later extracted.
- **Consumer:** staking principal/reward accounting.
- **Questions:** Does the staking formula use live spot price? Are per-block caps or
  sanity checks on recorded value present? Can the same tx deposit at inflated price and
  claim?
- **Fix:** fixed-unit staking accounting (no price in principal), TWAP/independent oracle,
  caps, cooldown.

---

### Cross-cutting lessons from these 16

1. **The bug is a trust assumption, not a typo.** Code can be clean and still trust a
   manipulable number.
2. **Most losses are spot-based** (P01/P04/P10). Start there, but P07 misconfiguration is
   nearly as common and often easier to confirm (wrong feed/decimals/rate).
3. **Check the oracle adapter/config**, not only the protocol contract.
4. **Always do the economics.** A manipulable price is only a bug if extraction exceeds
   movement cost after caps/LTV/fees.
5. **Check the second-order paths**: rewards, interest, liquidations, share mint/redeem,
   recorded principals — the same price often has multiple consumers.
6. **A passing PoC is the standard of proof.** Fork at the pre-exploit block and show the
   balance delta.
