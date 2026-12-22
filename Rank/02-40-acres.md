# Rank 2 — 40 Acres

**Audit checkpoint:** 2026-12-22  
**Chains audited:** Ethereum (1), Base (8453), Optimism (10), Avalanche (43114)  
**DefiLlama TVL snapshot:** ~$23.0M *(not yet reconciled with observed live vaults; see §2.4)*  
**Audit-priority confidence:** **Low–Medium (downgraded)** — the live YieldBasis LP oracle path exists and was verified, but the only live market using it has negligible liquidity and zero debt. The material live markets use lock-amount-based collateral formulas, not AMM/LP/spot price oracles.  
**Status:** Live inventory, source verification, oracle dependency map, and economic assessment are complete for all PortfolioManager factories on Ethereum/Base/Optimism, the standalone Avalanche Blackhole loan/vault, and the legacy Avalanche Pharaoh factory (partial). **No confirmed oracle-manipulation finding and no passing PoC.** Remaining work: legacy Pharaoh exposure check, DefiLlama TVL reconciliation, and final report.

---

## 1. Bottom line

- **The only market that consumes an on-chain LP price is Ethereum mainnet `yieldbasis-eth`.** Its collateral manager uses `IYieldBasisLP.pricePerShare()` and `preview_withdraw()`. Live state shows the vault holds **0.01 WETH total** and has **zero outstanding debt**; one portfolio holds ~1.36e13 LP shares with zero debt. Even extreme hypothetical pps inflation cannot extract meaningful value because there is no debt and essentially no lending liquidity.
- **Every material live lending market uses locked-veNFT amount times an admin-set rewards rate/multiplier, not a market price oracle:**
  - Base Aerodrome/StakedAero: `activeAssets = 4,884,271.212011 USDC`, 572 portfolios, `ltv=0, rr=1650, mult=42`.
  - Base Hydrex: `totalAssets = 557,291.205800 USDC`, `activeAssets = 67,747.918254 USDC`, 116 portfolios, `ltv=0, rr=74, mult=14, maxu=1`.
  - Optimism Velodrome: `activeAssets = 575,162.455932 USDC`, 202 portfolios, `ltv=0, rr=72, mult=42`.
  - Avalanche Blackhole: `totalAssets = 628,231.278864 USDC`, `activeAssets = 627,236.148012 USDC`, `getRewardsRate() = 0` (new borrowing disabled), `_multiplier = 4`.
  - Base legacy Aerodrome factory (`0xc3b96d...`): `activeAssets = 0`, `ltv = 0`, inactive.
- **YieldBasis oracle economics fail on both cost and live exposure:** `pricePerShare` is an EMA/price-scale-driven fair value with low elasticity to the manipulable inputs (roughly ×1.91 to Curve `virtual_price`, ×0.91 to aggregator price, ×-0.047 to `price_scale`). Raising pps ~9× to turn the 11% LTV into full extraction is not achievable atomically given Curve's `ma_time=601s`, pool depth, and the vault's `min(preview_withdraw, pps)` and deposit-basis caps.
- **No PoC was written because no candidate passed the economics gate.** Any YB exploit would be limited to a vault holding 0.01 WETH with zero debt.

---

## 2. Live market inventory (2026-12-22)

Tooling used: Foundry v1.11.0 (`forge`, `cast`, `anvil`), eRPC 0.7.0 at `http://127.0.0.1:4000/main/evm/{chainId}`. Full raw enumeration: `/tmp/opencode/audit/inventory_out.txt` (script `/tmp/opencode/audit/inventory.py`).

### 2.1 Live markets with debt or lending infrastructure

| Chain | Platform / Factory | Loan / Vault | Lending asset | Live vault / debt | Portfolios | Loan config | Collateral valuation | Oracle exposure |
|---|---|---|---|---:|---:|---|---|---|
| Base | Aerodrome / StakedAero `0x967361472f99fedc26a2b8bb3cfc1d0966979c8e` | Loan `0x87f18b377e625b62c708d5f6ea96ec193558efd0`; Vault `0xb99b6df96d4d5448cc0a5b3e0ef7896df9507cf5` | USDC `0x833589...` | `activeAssets = 4,884,271.212011 USDC` | 572 | `ltv=0, rr=1650, mult=42, maxu=8000` | `StakedAeroCollateralManager`: `locked veAERO amount * rewardsRate * multiplier`; no price oracle | None |
| Base | Hydrex `0x74488ee5f1599cc4b89fa42134b9c5a142cba7d6` | Loan+Supply `0x16edb4dfc1d3368d051370699edfb280e9a1b474` | USDC | `totalAssets = 557,291.205800 USDC`; `activeAssets = 67,747.918254 USDC` | 116 | `ltv=0, rr=74, mult=14, maxu=1` | `HydrexCollateralManager`: locked veHydrex amount × constants; no price oracle | None |
| Optimism | Velodrome `0x8a71e4bab42ddc3d996fa4b4780919567e367924` | Loan `0xf132bd888897254521d13e2c401e109caaba06a7`; Vault `0x08dcdbf7bade91ccd42cb2a4ea8e5d199d285957` | USDC `0x0b2c639c...` | `activeAssets = 575,162.455932 USDC` | 202 | `ltv=0, rr=72, mult=42, maxu=8000` | Legacy veNFT locked-amount formula; no spot/LP oracle | None |
| Avalanche | Blackhole standalone (`BlackholeLoanV2` architecture) | Loan `0x5122f5154DF20E5F29df53E633cE1ac5b6623558`; Vault `0xC0485C4bafB594Ae1457820fb6e5B67e8A04BCFD` | USDC `0xB97EF9Ef...` | `totalAssets = 628,231.278864 USDC`; `activeAssets = 627,236.148012 USDC`; idle = `995.130852 USDC` | n/a | `getRewardsRate()=0`, `_multiplier=4`, `getZeroBalanceFee()=100` | `_getLockedAmount = max(locked.amount, ve.balanceOfNFT(id))`; ve `0xEac562...` | Only Chainlink USDC/USD `0xF096872672F44d6EBA71458D74fe67F9a77a23B9` (`answer >= 0.999e8`, 25h staleness) |
| Ethereum | YieldBasis `0xDef2781c0b9a76C317f74d97a09A1671B1979969` | Loan+Vault `0xB543dBe91be1D34B5cEe98E8A4366dA7B999e4A1` | WETH | `totalAssets = 0.01 WETH (1e16 wei)`; `activeAssets = 0`; `totalSupply = 1e34` | 5 | `ltv=1100 (11%), maxu=8000, rr=0, mult=0` | `DynamicYieldBasisCollateralManager`: `min(pps value, preview_withdraw)`; basis stored at deposit | YieldBasis LP `0x931d...` `pricePerShare()` / `preview_withdraw()` |

### 2.2 Ethereum mainnet non-lending / dead factories

- `0x581333879b1b6726dd92a740da0109193640a395` (supernova / veNOVA): 18 portfolios, `loan = 0`, `loancfg.ltv = None`, all debts = 0. Collateral token `0x4c3e7640b3e3a39a2e5d030a0c1412d80fee1d44` = veNOVA (18 decimals, totalSupply ~7.371e26). Not a lending market.
- `0x8f1F0270bf0A547925945997e3ad53967dcf4ffe` (yieldbasisbtc): 0 portfolios; config pointer resolves to vault `0x9C4c32...`; no facets configured. Dead/misconfigured.
- `0x3721414f0aeb287c604b8e8a55b7986a19f687af` (yieldbasiscbbtc): no config, no facets, 0 portfolios.
- `0xae7b5751c370dc566a2bcd63be3e20729d050264` (wallet), `0x26d13b9f...` / `0x8a71e4...` / `0x967361...` (bridge): no loan.

### 2.3 Base/Optimism inactive and auxiliary factories

- Base legacy Aerodrome `0xc3b96d5e971407902c563194bf8386ca5dad787b`: 169 portfolios, loan/vault `0x8f9aea4e0ba2db9da519144672e9e5359fb22e2c`, `activeAssets = 0`, `ltv = 0`, `rr = 0`. No live exposure.
- Base wallet factory (`0xae7b57...`): 7 portfolios, no loan.
- Base bridge/aux factories (`0x26d13b...` 281 portfolios, `0x8a71e4...` 202, fixed-fee `0xdac953...` 25, seized custody `0x2adaff...` 1): all `loan = 0`.
- Optimism relayer factory `0xce904f1c...`: 48 portfolios, no loan; wallet/bridge factories have no loan.

### 2.4 DefiLlama TVL reconciliation status

Observed live lending vault assets ≈ **$6.65M** (4.884M + 0.557M + 0.575M + 0.628M) plus ~0.01 WETH on mainnet. DefiLlama reports ~$23.0M. The ~$16M gap is **unreconciled**; likely candidates are staked collateral/veNFT TVL counted by DefiLlama, an uncounted standalone deployment, or the legacy Pharaoh market. This must be closed before finalizing the report.

---

## 3. Legacy Pharaoh factory on Avalanche (partial)

- Factory: `0x52d43C377e498980135C8F2E858f120A18Ea96C2` (older factory version with `getAllPortfolios()`, no `portfolioFactoryConfig()` / `portfolioManager()` getters; **118 portfolios**).
- Registry: `0x9bCa68D9c613Dc9B07B2727c28b5ce46204943de`, version 16, two registered facets:
  - `0x2E92345305cf7791a8Af02D80a1af16D4B44B8b3` — `XPharaohLegacyClaimFaccet`, registered selector `0x94463462`.
  - `0x121650C31ce82b13efb454Cceb1255e7abA40aA4` — `XPharaohFacet`, 13 registered selectors (`xPharRequestLoan`, `xPharIncreaseLoan`, `xPharIncreaseCollateral`, `xPharClaim`, `xPharProcessRewards`, etc.).
- Facet immutables (read directly from facet bytecode): `_portfolioFactory = 0x52d43C...`, `_accountConfigStorage = 0x17cd3c65daf5b2F806d053D948Ad7d59191fd397`, `_voter = 0x922b9Ca8e2207bfB850B6FF647c054d4b58a2Aa7`, `_voteModule = 0x34F233F868CdB42446a18562710eE705d66f846b`.
- Source review of `src/legacy/XPharaohFacet.sol`: collateral is locked `xPhar`/`phar33` position amount via `VoteModule`; no spot or LP price oracle in the facet. Remaining step: locate the approved loan contract(s) in `AccountConfigStorage`, query vault/debt TVL, and inspect the matching `PharaohLoanV2`/`XPharaohLoan` for any price input (likely only USDC Chainlink confirmation).
- DefiLlama lists Avalanche; the legacy Pharaoh ecosystem may explain part of the TVL gap but not yet quantified.

---

## 4. Ethereum YieldBasis oracle path — quantified

### 4.1 Live external state (latest snapshot)

- YieldBasis LP (`yb-WETH`): `0x931d40dD07b25B91932b481B63631Ea86d236e09`
  - `totalSupply = 29,436.784112611056733e18`
  - `updated_balances = (29,436.784112611056731e18, 6,367.372360407707917e18)`
  - `liquidity = (0, 30,216.528165011165958e18, 6,681.946342004607118e18, 6,536.036189596770926e18)`
  - `pricePerShare() ≈ 1.026583053434896228e18` (snapshot moved slightly from 1.026582162985896283 in earlier block)
  - `preview_withdraw(1e18) ≈ 1.025508144421644828e18`
  - `amm() = 0x35095d94E0f1F4a78386B7eB74BB64768A2341e4`
- Gauge (`0xe4e656B5215a82009969219b1bAbB7c0757A3315`):
  - `totalSupply = 6,680.745611722899319e18`
  - `totalAssets = 6,367.372360407707917e18`
  - `convertToAssets(1e18) = 0.953093072311374016e18`
  - LP balance held by gauge = `6,367.372360407707919e18`
- Curve cryptopool (`0x6e5492F8ea2370844EE098A56DD88e1717e4A9C2`, crvUSD/WETH):
  - `virtual_price = 1.068472111523998960e18`
  - `price_scale = 1,412.861144368886075797e21`
  - `price_oracle = 1,481.868677177231831611e21`
  - `last_prices = 1,481.868677177231831366e21`
  - `ma_time = 601` seconds; `totalSupply = 1,046.220201627128776823e18`
- LevAMM (`0x35095d94E0f1F4a78386B7eB74BB64768A2341e4`):
  - `LEVERAGE = 2e18`, `fee = 1.5e16`
  - `collateral_amount = 1,045.729665407604405760e18` (Curve LP)
  - `get_debt = 41,135.039715247932192723e21` (crvUSD, 18 decimals)
  - `get_state = (collateral 1,045.729665407604405760e18, debt 41,135.039715247932192723e21, x0 127,643.771848692592867455e21)`
  - `value_oracle = (80.045581611464102428e18, 42,547.923949564197622485e21)`
  - `get_p = 82.725465099075935597e18`
  - `PRICE_ORACLE_CONTRACT = 0x84E7F75fF75A0935847D72e1F76Ceb392174EE17`; `price() = 80.045581611464102428e18` (USD per Curve LP)
- crvUSD `AggregatorStablePrice` (`0x18672b1b0c623a30089a280ed9256379fb0e4e62`): `price() = 0.996539315285043371e18`, `sigma() = 1e15`.

### 4.2 Dependency map

| Consumer | Value moved | Price variable / call | Source | Transform | Pattern |
|---|---|---|---|---|---|
| `DynamicYieldBasisCollateralManager.getTotalCollateralValue()` | Collateral value / health | `IYieldBasisLP.pricePerShare()`, `preview_withdraw(shares)` | YB LP `0x931d...` | `fundamental = shares * pps / 1e18`; `withdrawable = preview_withdraw(shares)`; returns `min(fundamental, withdrawable)` | P04/P01/P13 |
| `addCollateral()` | Stamps `depositedAssetValue` basis | `_resolveBasisValue()` → `pricePerShare()` | YB LP | `shares * pps / 1e18` (pps only, no withdrawable cap) | P04/P13 |
| `getBorrowableCollateralValue()` | Max loan | current vs stored basis | Above | `min(currentValue, depositedAssetValue)` | P04/P13 |
| `harvestLpFees()` | Surplus share accounting | `pricePerShare()` | YB LP | surplus shares from current vs deposited value; 85% pps floor | P11/P04/P13 |
| LP `pricePerShare()` | LP fair value | `_price_oracle()` | Curve `virtual_price` / `price_scale` + aggregator `agg.price()` + LevAMM state | `_calculate_values(p_o)` | P01/P02/P04 |
| LP `preview_withdraw()` | Withdrawable quote | Curve `calc_withdraw_fixed_out()` + AMM state | Curve + LevAMM | Fixed-out withdrawal simulation | P01/P04 |

### 4.3 Economics / guard analysis

- Numerically, `pricePerShare` elasticity to the observed inputs is approximately **×1.91 to Curve `virtual_price`**, **×0.91 to aggregator price**, and **×-0.047 to `price_scale`** in the current state. Reaching ~9× pps inflation (needed to turn a 11% LTV into near-100% extraction) would require an impossible move in the Curve/aggregator state, far beyond pool depth and the EMA parameters.
- Curve `ma_time = 601s` and the `price_scale`/`price_oracle` EMA mechanism prevent a single-transaction spot shock from translating into `preview_withdraw`/pps; `agg.price()` itself reads the Curve `price_oracle`.
- Defenses verified in `DynamicYieldBasisCollateralManager.sol`:
  - `getTotalCollateralValue` clamps tracked shares to actual LP + gauge-receivable LP.
  - `_resolveCollateralValue` uses `min(pps fundamental, preview_withdraw)` so a pure pps inflation does not raise the LTV mark above withdrawable value.
  - `getBorrowableCollateralValue` caps at `min(current, deposited basis)`, blocking post-deposit appreciation from increasing borrow power; deposit-time basis inflation is still capped by the same manipulation economics.
  - `harvestLpFees` enforces an 85% floor against pps and uses actual withdraw quotes/balance deltas.
  - `DynamicFeesVault` reward-streaming/auto-decrement and `PortfolioManager.multicall` ordering were reviewed; no path to raise borrowable value was found.
- **Live exposure kills the path regardless of feasibility:** vault `0xB543...` holds 0.01 WETH, `activeAssets = 0`, and the only collateral portfolio with shares (`0x9048Cd...`, 1.361e13 LP shares) has zero debt. There is no material lender liquidity or borrower debt to extract.

---

## 5. Killed hypotheses

| Hypothesis | Pattern | Verdict | Reason |
|---|---|---|---|
| Same-tx pps inflation → high deposit basis → borrow | P04/P13 | **Killed (economics + zero exposure)** | pps cannot be moved ~9× atomically (EMA, depth, elasticity); min(basis, current) and min(pps, preview_withdraw) guards; YB vault has 0.01 WETH and zero debt |
| Curve `price_scale` manipulation | P01/P02/P04 | **Killed** | `ma_time=601s` EMA and low pps elasticity (-0.047); no material YB debt |
| Aggregator stable-price manipulation | P03/P10 | **Killed** | Aggregator reads Curve oracle + sigma guard; no material YB exposure |
| Harvest surplus manipulation | P11/P04 | **Killed** | 85% pps floor, preview_withdraw min, authorization, and zero debt |
| Gauge/share accounting manipulation | P13 | **Killed** | Shares clamped to actual LP + gauge balance; `min(pps, preview_withdraw)`; basis cap |
| Base StakedAero collateral oracle manipulation | P01/P04/P10 | **Killed** | No price oracle; `locked_amount * rewardsRate * multiplier`, admin-configured rate; `ltv=0` |
| Base Hydrex collateral oracle manipulation | P01/P04/P10 | **Killed** | Locked veHydrex amount × constants; no AMM/LP read |
| OP Velodrome collateral oracle manipulation | P01/P04/P10 | **Killed** | Legacy locked-veNFT amount formula; no spot/LP read |
| Avalanche Blackhole `balanceOfNFT` boost manipulation | P04/P13 | **Killed** | Verified `VotingEscrow` source: SM NFT bonus `calculate_sm_nft_bonus(1e18)=1e17` (10% max), and `balanceOfNFT` returns smNFT+bonus/permanent amount; `_getLockedAmount` takes max with locked amount (already includes bonus). No price oracle; `getRewardsRate()=0` disables new borrows |
| Chainlink USDC depeg / P06/P07/P08 config | P06/P07/P08 | **Killed as manipulation vector** | Only external feed is USDC/USD stability confirmation (`>= 0.999e8`, 25h staleness); no asset feed/decimals/direction misconfiguration found |
| Read-only reentrancy via price views | P05 | **Killed (live scope)** | Material live markets do not call AMM/LP price views; YB exposure is negligible |
| Mainnet YB BTC / cbBTC markets | — | **Killed (dead)** | `yieldbasisbtc` has 0 portfolios and misconfigured config pointer; `yieldbasiscbbtc` empty |
| Mainnet supernova/veNOVA | — | **Killed (non-lending)** | `loan = 0`, all debts 0 |
| Base legacy Aerodrome factory | — | **Killed (inactive)** | `activeAssets = 0`, `ltv = 0` |

---

## 6. Artifacts and evidence paths

- Protocol repo clone: `/tmp/opencode/repos/loan-contracts` at commit `ee101df5fb6072ff7733714f2b0e802bd71a8cb4` (unshallowed: 309 commits; main tip matches most live facets, but some live facets were deployed from earlier commits and were fetched/verified separately).
- Live inventory: `/tmp/opencode/audit/inventory_out.txt`; enumeration script `/tmp/opencode/audit/inventory.py`; eRPC config `/tmp/opencode/audit/erpc.yaml`.
- Verified live sources (`/tmp/opencode/discovery/live_src/`):
  - Ethereum: `1_DynYBLendingFacet_0x00D2f4...`, `1_DynYBFacet_0xCbE1Ef...`, `1_YBVaultImplEth_0x0715f1...`, YB gauge `1_YBGauge_0xe4e656...`.
  - Base: `8453_StakedAeroCollateralFacet_0x391B81...`, `8453_StakedAeroLendingFacet_0x898f90...`, `8453_StakedAeroMarketplaceFacet_0x2fDABD...`, Hydrex facets.
  - Avalanche: Blackhole ve verified source `43114_BlackholeVe_0xEac562...`, legacy Pharaoh factory/registry sources `43114_PharaohFactory_0x52d43C...`, `43114_PharaohRegistry...`, `43114_PharaohAccount...`.
  - YieldBasis externals: `src_0x931d40.../contracts/LT.vy`, `src_0x6e5492...` (Curve pool), `src_0x18672b...` (AggregatorStablePrice), `/tmp/opencode/discovery/AMM.vy`.
- Repo source files read: `DynamicYieldBasisCollateralManager.sol`, `YieldBasisCollateralManager.sol`, `DynamicYieldBasisLpFacet.sol`, `YieldBasisLpFacet.sol`, `DynamicYieldBasisLpLendingFacet.sol`, `DynamicYieldBasisLpClaimingFacet.sol`, `DynamicYieldBasisLpRewardsProcessingFacet.sol`, `CollateralManager.sol`, `DynamicCollateralManager.sol`, `DynamicERC4626CollateralManager.sol`, `ERC4626CollateralManager.sol`, `StakedAeroCollateralManager.sol`, `StakedAeroCollateralFacet.sol`, `HydrexCollateralManager.sol`, `BlackholeVotingEscrowFacet.sol`, `BlackholeCollateralFacet.sol`, `LoanV2.sol`, `LoanUtils.sol`, `PortfolioLoanLib.sol`, `BlackholeLoanV2.sol`, `VaultV2.sol`, `DynamicFeesVault.sol`, `PortfolioManager.sol`, `PortfolioFactory.sol`, `FortyAcresPortfolioAccount.sol`.
- External source reads: `LT.vy`, `AMM.vy`, Curve `boom.vy`, `AggregatorStablePrice`, YB gauge `LiquidityGauge.vy`/`erc4626.vy`, Blackhole `VotingEscrow.sol`/`VotingBalanceLogic.sol`, legacy `XPharaohFacet.sol`.

---

## 7. Remaining work before final report

1. **Legacy Pharaoh exposure:** query `AccountConfigStorage` (`0x17cd3c...`) approved-contract list/events to find Pharaoh loan/vault addresses, then read vault assets, outstanding debt, and the `PharaohLoanV2`/`XPharaohLoan` contract for any price input. Confirm whether any of the 118 portfolios hold collateral/debt and whether any LP/AMM oracle exists.
2. **Reconcile DefiLlama ~$23M TVL:** observed vaults total ~$6.65M. Identify whether the gap is staked collateral TVL (veAERO/veVELO/veHydrex/veBLACK), legacy Pharaoh, or a missed deployment/factory on Avalanche/Base/Optimism. Check all chains/factories not referenced by the central `PortfolioManager`.
3. **Final report using AGENTS.md format:** report no confirmed oracle-manipulation findings for the current live state, list killed candidates with the live numbers above, and note analytically why the YB path fails even ignoring the 0.01 WETH vault.
4. **PoC only if new material exposure is found.** Do not write a Foundry PoC for killed/immaterial candidates; fork only if a live market with debt and a manipulable price consumer is identified.
