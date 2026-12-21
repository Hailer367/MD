# Rank 2 — 40 Acres

**Chains:** DefiLlama lists Base, Avalanche, Optimism; the repo also contains an Ethereum mainnet deployment for the YieldBasis strategy (`addresses/mainnet/yieldbasis-eth.json`).  
**DefiLlama TVL snapshot:** ~$23.0M  
**Audit-priority confidence:** **Medium-High**  
**Status:** Discovery-only. Oracle path and live mainnet source state verified; live portfolio/debt enumeration and economics are still incomplete. No PoC.

## 1. Why confidence is Medium-High

**Why it is high enough to rank #2:**
- The collateral oracle path is source-verified and uses on-chain LP valuation, not a static feed:
  - `YieldBasisCollateralManager` / `DynamicYieldBasisCollateralManager` value collateral via `IYieldBasisLP.pricePerShare()` and `preview_withdraw(shares)`.
  - The YieldBasis LP (`yb-WETH` at `0x931d40dD07b25B91932b481B63631Ea86d236e09` per source comment) implements `pricePerShare()` as a fair-value calculation based on `_price_oracle()` = `CRYPTOPOOL.price_scale() * agg.price() / 1e18`.
  - We have live mainnet state for the Curve pool and verified source for the aggregator and LP (`LT.vy`, `boom.vy`, `AggregatorStablePrice`).
- The 40 Acres repo itself contains comments acknowledging the critical assumption: `YieldBasisLpClaimingFacet.sol` says it "trusts IYieldBasisLP.pricePerShare() to be the YB protocol's stated 'non-manipulatable fair price' oracle" and warns that if the pool exposes a spot-derived `pricePerShare`, the surplus computation and basis preservation are only as honest as that feed.
- The live lending manager uses **deposit-time `_resolveBasisValue` (pps-only) to stamp `depositedAssetValue`**, while borrow-side LTV uses `min(current collateral value, depositedAssetValue)`. If `pricePerShare()` can be inflated at deposit time (or manipulated around harvest), that can affect collateral basis and borrowing power.

**Why not High / confirmed:**
- No live portfolio enumeration has been done: we do not yet know how much collateral/debt is in the mainnet YieldBasis market or the Base/Avalanche/Optimism deployments.
- The valuation design has multiple defensive guards that may block a simple exploit:
  - `_resolveCollateralValue()` returns `min(fundamental pps value, current Curve withdrawable)`.
  - `getBorrowableCollateralValue()` caps at the lower of current valuation and stored cost basis, so post-deposit appreciation generally does not raise borrow power.
  - `getTotalCollateralValue()` clamps tracked shares to actual LP + gauge-receivable LP.
  - `harvestLpFees()` has an 85% floor against `pricePerShare()` and calls out Curve-burn haircuts.
- We do not yet know whether the pool's `price_scale()` can be moved atomically enough to move `pricePerShare()` and exploit the deposit-time basis/borrow path, nor whether `agg.price()` (crvUSD stable-price aggregator) can be manipulated.

**What would raise confidence to High:** live state showing a material YieldBasis market with borrowable debt and a manipulable `pricePerShare()` path at deposit/harvest time that yields net profit after LP/Curve/flash-loan costs.  
**What would downgrade/kill it:** live YieldBasis portfolios are tiny/paused, `price_scale()` cannot move atomically without prohibitive cost, and `pricePerShare()` / `preview_withdraw()` guards plus basis cap prevent extraction.

## 2. Scope and source inventory

Local repo: `/tmp/opencode/repos/loan-contracts`

Key files:

| File | Role |
|---|---|
| `/tmp/opencode/repos/loan-contracts/src/facets/account/yieldbasislp/YieldBasisCollateralManager.sol` | Core YB LP collateral accounting: `_resolveCollateralValue()`, `_resolveBasisValue()`, `getTotalCollateralValue()`, `getBorrowableCollateralValue()`, `addCollateral()`, `removeCollateral()` |
| `/tmp/opencode/repos/loan-contracts/src/facets/account/yieldbasislp/DynamicYieldBasisCollateralManager.sol` | Dynamic-debt variant with same valuation model (debt read from pool) |
| `/tmp/opencode/repos/loan-contracts/src/facets/account/yieldbasislp/YieldBasisLpClaimingFacet.sol` | `harvestLpFees()`; trusts `pricePerShare()` and computes surplus shares |
| `/tmp/opencode/repos/loan-contracts/src/facets/account/yieldbasislp/YieldBasisLpFacet.sol`, `DynamicYieldBasisLpFacet.sol` | Stake/unstake and LP operations |
| `/tmp/opencode/repos/loan-contracts/src/facets/account/yieldbasislp/YieldBasisLpLendingFacet.sol`, `DynamicYieldBasisLpLendingFacet.sol` | Borrow/repay entrypoints using the manager |
| `/tmp/opencode/repos/loan-contracts/addresses/mainnet/yieldbasis-eth.json` | Ethereum mainnet PortfolioManager, walletFactory, strategy factory/config/loanConfig/supplyVault |
| `/tmp/opencode/repos/loan-contracts/addresses/` | Other chains/platforms (`base/aerodrome.json`, `optimism/velodrome.json`, `avalanche/pharaoh.json`, `avalanche/blackhole.json`, `mainnet/supernova.json`) |

Addresses already in the repo (Ethereum mainnet `yieldbasis-eth.json`, not yet re-verified live):
- PortfolioManager: `0x40Ac2e40ACb7bdD6EC83E468143262fe216529ec`
- WalletFactory: `0xaE7B5751c370dC566a2BcD63bE3E20729d050264`
- `usdc-loan` strategy factory: `0xDef2781c0b9a76C317f74d97a09A1671B1979969`
- `usdc-loan` config: `0x8706FD061241266959e6A6E9e084f34935087012`
- `usdc-loan` loanConfig: `0xF0bD3142BdFe8458F41D3513fb91eeDC9aF1C661`
- `usdc-loan` supplyVault: `0xB543dBe91be1D34B5cEe98E8A4366dA7B999e4A1`
- Base `aerodrome` platform PortfolioManager (prod): same `0x40Ac2e40ACb7bdD6EC83E468143262fe216529ec`
- Base `aerodrome` `usdc-loan` factory: `0x967361472f99Fedc26A2B8BB3cfc1d0966979c8e`; config `0xf43Fc8752F138636a003408AcE519976567ed032`; loanConfig `0xa5b8bC2C39c669132930AdFD3e56E988e5629C88`; supplyVault `0xb99b6df96d4d5448cc0a5b3e0ef7896df9507cf5`

Verified external YieldBasis / Curve / aggregator sources and live addresses (Ethereum mainnet snapshot):
- YieldBasis LP token (`yb-WETH`): `0x931d40dD07b25B91932b481B63631Ea86d236e09`
- Curve cryptopool: `0x6e5492f8ea2370844ee098a56dd88e1717e4a9c2`
  - Live snapshot: coins `crvUSD` / `WETH`; `price_scale` ~1405.83; `price_oracle` ~1507.45; `ma_time = 601`.
- crvUSD `AggregatorStablePrice`: `0x18672b1b0c623a30089a280ed9256379fb0e4e62`
- Verified source snapshots:
  - `/tmp/opencode/discovery/LT.vy`
  - `/tmp/opencode/discovery/sourcify/0x6e5492f8ea2370844ee098a56dd88e1717e4a9c2_boom.vy`
  - `/tmp/opencode/discovery/sourcify/0x18672b1b0c623a30089a280ed9256379fb0e4e62_AggregatorStablePrice-aggregatorofstablecoinpricesforcrvUSD.vy`
  - `/tmp/opencode/discovery/ybLP_sourcify.json`

## 3. Oracle dependency map

| Consumer | Value moved | Price variable / call | Source | Transform | Pattern |
|---|---|---|---|---|---|
| `YieldBasisCollateralManager.getTotalCollateralValue()` | Collateral value for health/LTV | `IYieldBasisLP.pricePerShare()`, `preview_withdraw(shares)` | YieldBasis LP `0x931d...` | `fundamental = shares * pps / 1e18`; `withdrawable = preview_withdraw(shares)` rescaled to 18 decimals; returns `min(fundamental, withdrawable)` | P04/P01/P13 |
| `YieldBasisCollateralManager.addCollateral()` | Stamps `depositedAssetValue` (cost basis) | `_resolveBasisValue(vault, shares)` | Same LP `pricePerShare()` | `shares * pps / 1e18` (pps-only, **no withdrawable cap**) | P04/P13 |
| `YieldBasisCollateralManager.getBorrowableCollateralValue()` | LTV / max loan | `getTotalCollateralValue()`, stored `depositedAssetValue` | Above | `min(current, basis)` | P04/P13 |
| `YieldBasisLpClaimingFacet.harvestLpFees()` | Removes surplus shares / enables yield claim | `pricePerShare()`, `_resolveBasisValue()` | LP `pricePerShare()` | `currentValue > depositedValue`; `surplusShares = trackedShares * (current - deposited) / current`; min slippage floor 85% of pps | P04/P11/P13 |
| YieldBasis LP `pricePerShare()` | LP fair value | `_price_oracle()` | `CRYPTOPOOL.price_scale() * agg.price() / 1e18` (writes use `agg.price_w()`) | `_calculate_values(p_o)` → `v.total * 1e18 / v.supply_tokens` | P01/P02/P03/P04 |
| YieldBasis `preview_withdraw(tokens)` | Withdrawable underlying | `_price_oracle()`, AMM state, Curve `calc_withdraw_fixed_out()` | Curve pool + AMM state | Computes fraction of AMM collateral/debt then Curve fixed-out quote | P01/P02/P04 |

Key implementation notes already read:

- `LT.vy` claims `pricePerShare()` is a "Non-manipulatable 'fair price per share' oracle", but its `_price_oracle()` uses `CRYPTOPOOL.price_scale()` (the pool's stored price scale) multiplied by `agg.price()`. It does **not** use `price_oracle()` in that line. Next session must inspect how `price_scale()` updates in `boom.vy` and whether it can be moved within a transaction/block.
- `DynamicYieldBasisCollateralManager` has the same `_resolveCollateralValue` / `_resolveBasisValue` logic as the non-dynamic manager.
- `YieldBasisLpClaimingFacet.harvestLpFees()` computes surplus using pps (`_resolveBasisValue`) on both sides so real pps growth unblocks harvest, while LTV/liquidation uses `min(pps, preview_withdraw)`. It enforces an 85% floor of pps for `minUnderlyingPerShare`, and comments that mainnet Curve burn haircut can be up to ~26% during volatile blocks.
- `getBorrowableCollateralValue()` capping at `depositedAssetValue` means simple post-deposit pps inflation should not increase borrowable value; the more interesting path is **deposit-time basis inflation** (stamp high `depositedAssetValue` then borrow) or distorting `harvestLpFees` surplus accounting.

## 4. Live evidence collected (snapshot 2026-12-21)

- DefiLlama metadata: 40 Acres, category Lending, chains Base/Avalanche/Optimism, TVL ~$23.0M, URL `https://www.40acres.finance/`.
- Ethereum mainnet code verified present (via `eth_getCode`) for:
  - `0x931d40dD07b25B91932b481B63631Ea86d236e09` (23,086 bytes)
  - `0x6e5492f8ea2370844ee098a56dd88e1717e4a9c2` (23,613 bytes)
  - `0x18672b1b0c623a30089a280ed9256379fb0e4e62` (3,986 bytes)
- Live pool state snapshot for `0x6e5492...`: coins `crvUSD` and `WETH`, `price_scale` ~1405.83, `price_oracle` ~1507.45, `ma_time=601`.
- Sourcify verified sources for `ybLP`, `boom.vy`, and `AggregatorStablePrice` were downloaded under `/tmp/opencode/discovery/sourcify/`.

## 5. Already checked / killed hypotheses

- No hypotheses have been fully killed yet.
- Noted defensive properties that reduce (but do not eliminate) straightforward attacks:
  - `getBorrowableCollateralValue = min(current, deposited basis)` blocks simple borrow-power inflation from post-deposit pps appreciation.
  - `getTotalCollateralValue` clamps tracked shares to actual LP balance plus gauge assets.
  - `_resolveCollateralValue` uses min of pps fundamental and `preview_withdraw`, so inflating pps alone does not raise the LTV mark above current withdrawable value.
  - `harvestLpFees` enforces an 85% floor vs pps and uses actual withdraw quotes/balance deltas; caller must use `preview_withdraw` quote.

## 6. Open questions / unknowns

1. **Live exposure:** What are current collateral, debt, number of portfolios, and caps in the Ethereum mainnet YieldBasis `usdc-loan` strategy and any Base/Optimism/Avalanche deployments? Use PortfolioManager/factory/config/supplyVault calls and events.
2. **Which chains carry the $23M TVL?** DefiLlama lists Base/Avalanche/Optimism, while the YieldBasis LP integration analyzed is from the Ethereum mainnet deployment. Resolve whether the mainnet market is material and how TVL maps to chains.
3. **`price_scale` update mechanics:** In Curve `boom.vy`, how is `price_scale` updated? Can it be moved atomically by a large swap, or is it an EMA/ramped variable? If rampable, what is the max per-block/tx movement and cost?
4. **`agg.price()` aggregation:** What pairs are configured in `0x18672...`, how much liquidity is in each pool, and can any pool's `price_oracle()` or TVL weight be manipulated to move `agg.price()`? Check `n_price_pairs`, `price_pairs`, `MIN_LIQUIDITY`, `SIGMA`, `last_price`.
5. **Deposit-time basis:** Can an attacker manipulate `pricePerShare()` upward in the same transaction as `addCollateral`, causing `depositedAssetValue` to be stamped high, then borrow against `min(current, basis)` before unwinding? Model exact ordering, caps, and whether any lock/snapshot (`_snapshotIfNeeded`) blocks it.
6. **Snapshot/ratchet logic:** Fully inspect `_snapshotIfNeeded` and shortfall handling (there is a `startShortfall`, `snapshotBlockNumber` in storage); check if manipulation changes debt/health after unwind.
7. **Harvest path:** Can an attacker manipulate pps or `preview_withdraw` around `harvestLpFees` to mint/burn surplus shares, trigger lender-premium flow, or bypass the 85% floor? Check access controls (`onlyAuthorizedCaller`) and whether attacker can call indirectly through portfolio operations.
8. **AMM / leverage interactions:** YieldBasis LP itself uses a LevAMM and debt; check whether `pricePerShare` also depends on AMM state, fees, or `liquidity` values that can be manipulated via deposits/withdrawals/checkpoints.
9. **Liquidation / bad debt:** 40 Acres markets are self-repaying/non-liquidating; determine what happens on collateral depreciation, how shortfall is absorbed, and whether inflated basis creates bad debt extraction.

## 7. Attack hypotheses to test (ordered)

1. **Same-tx pps inflation → high cost basis → borrow (P04/P13):** push `pricePerShare()` up via pool/aggregator manipulation, call `addCollateral` so `depositedAssetValue` records inflated value, borrow USDC against `min(current, basis)` while inflated, unwind manipulation, leave undercollateralized debt.
2. **Curve `price_scale` manipulation (P01/P02/P04):** test whether `CRYPTOPOOL.price_scale()` can be moved by a large crvUSD/WETH trade/swap and how that flows through `_calculate_values()` to `pricePerShare()` and `preview_withdraw()`. Compare cost vs borrow capacity at live LTV.
3. **Aggregator stable price manipulation (P03/P10):** inspect `AggregatorStablePrice` pair list/weights; determine if one shallow pool can shift the weighted median/average (softmax-like weighting) enough to alter `pricePerShare()` or `preview_withdraw()`, including whether the minimum-liquidity threshold can be crossed.
4. **Harvest surplus manipulation (P11/P04):** if pps can be inflated temporarily, can `harvestLpFees` remove/sell surplus shares or alter lender-premium flow profitably? Check authorization and 85% floor.
5. **Gauge/share accounting manipulation (P13):** inspect gauge `convertToAssets()` and share reconciliation; see if flash deposit/withdraw or gauge exchange rate manipulation can corrupt reported collateral shares/value.
6. **Read-only reentrancy (P05):** check whether `pricePerShare()`/`preview_withdraw()` can be read during Curve LP add/remove or in a callback while pool state is inconsistent (Curve pools often have reentrancy locks; verify).

## 8. Next-session checklist

### Step A — enumerate live 40 Acres markets/portfolios
1. Read `addresses/mainnet/yieldbasis-eth.json`, `addresses/base/aerodrome.json`, `addresses/optimism/velodrome.json`, `addresses/avalanche/pharaoh.json`.
2. On Ethereum (`chain 1` via local eRPC) verify code at PortfolioManager `0x40Ac2e...`, factory/config/loanConfig/supplyVault addresses; call public getters to discover current portfolioFactory, facets, lending pool, supported vaults, minimum collateral, LTV parameters, caps.
3. Inspect `PortfolioManager.sol`, `PortfolioFactory.sol`, `PortfolioFactoryConfig.sol`, `LendingPool`/`LendingVault` interfaces to find view functions for total collateral, total debt, max loan, active portfolios.
4. Enumerate accounts via factory events while pacing RPC calls; at minimum find total debt/collateral for the YieldBasis LLTV market.
5. Repeat lightweight checks on Base/Avalanche/Optimism deployments if eRPC supports those chain IDs.

### Step B — live YieldBasis LP / Curve / aggregator state
Call on Ethereum:
- LP `0x931d40dD07b25B91932b481B63631Ea86d236e09`:
  - `pricePerShare()`, `preview_withdraw(1e18)`, `totalSupply()`, `CRYPTOPOOL()`, `agg()`, `STABLECOIN()`, `ASSET_TOKEN()`, `amm()` (if exposed)
- Curve pool `0x6e5492f8ea2370844ee098a56dd88e1717e4a9c2`:
  - `coins(0)`, `coins(1)`, `balances(0)`, `balances(1)`, `price_scale()`, `price_oracle()`, `ma_time()`, `get_virtual_price()`, `totalSupply()`, `fee()`, `A()`/`gamma()` if relevant
- Aggregator `0x18672b1b0c623a30089a280ed9256379fb0e4e62`:
  - `n_price_pairs()`, `price_pairs(i)` (for i=0..n-1), `price()`, `SIGMA()`, `stablecoin()`, any `last_price`/`last_timestamp` getters if present
  - For each pair pool: `coins`, `price_oracle`, `get_virtual_price`, `totalSupply`, `ma_time`; compute current `price()` and weights off-chain to see sensitivity.

### Step C — source review details
1. Read full `boom.vy` around `price_scale`, `price_oracle`, `exchange`, `add_liquidity`, `remove_liquidity_fixed_out`, `calc_withdraw_fixed_out`; determine how `price_scale` adjusts and whether a single trade can shift it.
2. Read `LT.vy` around `_calculate_values`, `pricePerShare`, `preview_withdraw`, `deposit`, `withdraw`, `_checkpoint_gauge`, and any `set_rate`/`price_w` logic.
3. Read `_snapshotIfNeeded` in both `YieldBasisCollateralManager` and `DynamicYieldBasisCollateralManager`.
4. Read `PortfolioFactoryConfig` and LTV/loan calculation code to know exact borrowable ratios, origination fees, and caps.

### Step D — economics and PoC
- Model attacker cost to move `price_scale`/`agg.price()`: pool depth, swap fee, slippage, flash-loan fee, curve imbalance fees, and whether the move reverts via oracle/EMA guard.
- Compare against live debt/borrow capacity and protocol liquidity.
- If profitable, design a Foundry fork test once Foundry is available; otherwise write it and mark **unverified**.

## 9. Relevant local files and commands

- Repo: `/tmp/opencode/repos/loan-contracts`
- Verified sources:
  - `/tmp/opencode/discovery/LT.vy`
  - `/tmp/opencode/discovery/sourcify/0x6e5492f8ea2370844ee098a56dd88e1717e4a9c2_boom.vy`
  - `/tmp/opencode/discovery/sourcify/0x18672b1b0c623a30089a280ed9256379fb0e4e62_AggregatorStablePrice-aggregatorofstablecoinpricesforcrvUSD.vy`
- Helper: `/tmp/opencode/eth.py`; use `ethereum` via `http://127.0.0.1:4000/main/evm/1` (verify eRPC still running). For Base/Optimism use eRPC chain IDs `8453` / `10`.
- Avoid: mainnet tx, historical incident data, `/tmp/opencode/DeFiHackLabs`, `bench-results`, `bench-run`, `/home/runner/OP-original/`.
