# Rank 5 — Curve LlamaLend + LlamaLend V2

**Chains (DefiLlama):**
- LlamaLend: Arbitrum, Ethereum, Fraxtal, Optimism
- LlamaLend V2: Ethereum, Optimism

**DefiLlama TVL snapshot:** ~$82.2M (LlamaLend) + ~$21.6M (V2) = ~$103.8M combined  
**Audit-priority confidence:** **Medium**  
**Status:** Discovery-only. Oracle source and deployment JSONs inspected locally; live market/controller/oracle exposure mapping is incomplete. No PoC and no confirmed finding.

## 1. Why confidence is Medium

**Why it made the top five:**
- Combined TVL is substantial (~$103.8M across both versions).
- The Curve stablecoin/LlamaLend repo contains a wide, actively developed oracle set, including:
  - `AggregatorStablePrice` (v1): aggregates multiple Stableswap pools' `price_oracle()` weighted by pool virtual liquidity, with `MIN_LIQUIDITY = 100,000e18` and a softmax-like weighting around `SIGMA`.
  - V2 oracles: `ChainlinkEMA`, `CurvePoolOracle`, `ERC4626EMAOracle`, `ERC4626EMAWrapper`, `OracleFromCurvePools`, `StableSwapNGLPOracle`, `ChainOracle`, `CrvUSDAggregatorWrapper`, and adapter contracts.
- Some v2 source contains explicit manipulation-resistance commentary and design:
  - `ERC4626EMAOracle` / `ERC4626EMAWrapper` dampen upward `convertToAssets` moves with an EMA while passing downward moves through immediately (`min(spot, ema)`) because instantaneous ERC4626 share price is manipulable via donation/pump.
  - `ChainlinkEMA` computes an EMA over Chainlink rounds with `OBSERVATIONS`, `INTERVAL`, and `SMOOTHING_FACTOR`.
  - `CurvePoolOracle` reads the pool's `price_oracle` (not spot balances), and `OracleFromCurvePools` / `ChainOracle` chain oracle prices multiplicatively.
- The verified `AggregatorStablePrice` deployment at `0x18672b1b0c623a30089a280ed9256379fb0e4e62` is used on Ethereum both by external protocols (e.g. 40 Acres' YieldBasis LT) and by LlamaLend markets per local deployment JSONs.
- Deployment JSONs list concrete Ethereum markets with controller/vault/oracle addresses, enabling immediate read-only verification of live exposure.

**Why not Medium-High / High yet:**
- No live exposure mapping was completed: we do not know the current collateral/debt per market, active oracle type per market, or whether the largest markets rely on AMM/oracle surfaces that can be moved economically.
- Many v2 oracles are intentionally defensive (EMAs, TWAP/observation streams, ERC4626 asymmetric smoothing). A generic "share price is manipulable" story is explicitly addressed in the v2 ERC4626 oracle design.
- V1 `AggregatorStablePrice` uses pool `price_oracle()` (often an EMA) plus virtual-price weighting; manipulation requires affecting a pool's oracle within its update rules, not simply spot reserves. The actual pair list, liquidity weights, and `SIGMA` matter and are not yet live-verified for the LlamaLend usage.
- We have not yet identified a concrete misconfiguration or guard gap to prioritize.

**What would raise confidence:** live enumeration showing a material market whose controller oracle is a manipulable spot-oracle wrapper, short-window/uninitialized EMA, misconfigured Chainlink EMA/Curve pool oracle, ERC4626 vault with a decimals offset bypassing the `convertToAssets(1e18)` assumption, or `AggregatorStablePrice` with a shallow qualifying pair and enough exposure to make manipulation profitable.  
**What would kill/downgrade it:** all large markets use robust, correctly configured EMAs/oracles with sufficient liquidity and caps, or live exposure is small relative to manipulation cost.

## 2. Scope and source inventory

Local repo: `/tmp/opencode/repos/curve-stablecoin`

Key oracle source files:

| File | Role |
|---|---|
| `curve_stablecoin/price_oracles/aggregate_stable_price/AggregateStablePrice.vy` | V1 stablecoin price aggregator over Stableswap pools; `MIN_LIQUIDITY`, `SIGMA`, `price_pairs`, `price()` |
| `curve_stablecoin/price_oracles/aggregate_stable_price/AggregateStablePrice2.vy` etc. | Other aggregator variants; check live usage |
| `curve_stablecoin/price_oracles/aggregate_stable_price/weighted_price.vy`, `capped_share.vy` | Supporting weighted/capped price logic |
| `curve_stablecoin/price_oracles/v2/ChainlinkEMA.sol` | EMA over Chainlink rounds with configurable observations/interval |
| `curve_stablecoin/price_oracles/v2/CurvePoolOracle.vy` | Wraps Curve pool `price_oracle(i)` with base/quote coin indices |
| `curve_stablecoin/price_oracles/v2/ERC4626EMAOracle.vy` | Asymmetric EMA on `convertToAssets(1e18)`; `min(spot, ema)` |
| `curve_stablecoin/price_oracles/v2/ERC4626EMAWrapper.vy` | Base oracle × asymmetric ERC4626 share price |
| `curve_stablecoin/price_oracles/v2/OracleFromCurvePools.vy` | Chains up to 8 Curve pool oracles multiplicatively |
| `curve_stablecoin/price_oracles/v2/StableSwapNGLPOracle.vy` | StableSwap-NG LP oracle |
| `curve_stablecoin/price_oracles/v2/ChainOracle.vy` | Multiplies up to 10 chained price oracles |
| `curve_stablecoin/price_oracles/v2/CrvUSDAggregatorWrapper.vy` | Wraps crvUSD aggregator price |
| `curve_stablecoin/price_oracles/v2/adapters/*` | `FxSAVEAdapter`, `ReusdCrvUSDAdapter`, `SyrupUSDCAdapter`, `UsgAggregatorAdapter` |

Deployment artifacts:

- `/tmp/opencode/repos/curve-stablecoin/deployments/llamalend/ethereum/markets/*.jsonc`
- `/tmp/opencode/repos/curve-stablecoin/deployments/llamalend/optimism/markets/*.jsonc`
- `/tmp/opencode/repos/curve-stablecoin/deployments/llamalend/ethereum/factory.jsonc`
- `/tmp/opencode/repos/curve-stablecoin/deployments/llamalend/optimism/factory.jsonc`

## 3. Known verified/live and config evidence

### Ethereum verified source snapshot

- `AggregatorStablePrice`: `0x18672b1b0c623a30089a280ed9256379fb0e4e62` (same verified source used by 40 Acres). Source snapshot: `/tmp/opencode/discovery/sourcify/0x18672b1b0c623a30089a280ed9256379fb0e4e62_AggregatorStablePrice-aggregatorofstablecoinpricesforcrvUSD.vy`.
- `MIN_LIQUIDITY = 100_000 * 10**18` (pools below supply are ignored).
- `SIGMA` immutable set at deploy; `price()` reads each qualifying pool's `price_oracle()` and `get_virtual_price() * totalSupply() / 1e18` as liquidity weight, inverts prices when `is_inverse`, then applies a softmax-style weighting by deviation from the virtual-liquidity-weighted average.
- If no pool qualifies, `price()` returns `1e18` (placeholder). This edge case should be checked live: if all pairs fell below `MIN_LIQUIDITY`, the aggregator returns exactly 1 rather than reverting.

### Example Ethereum market configs (from deployment JSON, NOT live-verified)

- `USD3/frxUSD`:
  - `price_oracle`: `0x83dB5bFD34dEd0a9A70aee94D65Edb2730ae355c`
  - `usdc_ema`: `0x9fadb7D142517f951fF80019eFba0Ac18F090B6D` (ChainlinkEMA; config includes `usdc_usd_feed`, `observations=10`, `interval=60`)
  - `controller`: `0x539187dfB83Ff82e3bA828F8abeaC0a1F620e35D`
  - `vault`: `0xeE412eEe6b5180089556E564b6dE3f7AcCEf20F5`
  - `amm`: `0xc25FBFF9484e9A19D94831e43bE739EA126f2ECD`
  - `ema_time=866`, `A=610`, `loan_discount=3.5%`, `liquidation_discount=0.6%`
- `fxSAVE/fxUSD`:
  - `price_oracle`: `0x4458A7482EfcF3c001C3362132c35e559f2eC88D`
  - `adapter`: `0x2aBc255a84ec7f2cf9068105E0D076c6Ec1BcFBE`
  - `controller`: `0x2EB250312917aD28e367C8Ad62d7Cc0C7c19caC1`
  - `vault`: `0x11bB2eF43b9b6604713Fd0b0C11C37F6784256A2`
  - `ema_time=866`
- `reUSD/sfrxUSD LP/crvUSD`:
  - `lp_oracle`: `0x3BF219df889cf285c95b647c0a513CA0BedF3a90`
  - `price_oracle`: `0xF9F3BEaC3BD194B86114a76790d7f2D5FE1b6078`
  - `agg`: `0x18672b1b0c623a30089A280Ed9256379fb0E4E62`
  - `controller`: `0x4922995d8CbF9e1f368B2EE521bD2fa2F49eADb1`
  - `vault`: `0xFe33BB533bb51E8b36a3AFd160bdC4F80ADcCA40`
  - `ema_time=866`
- `sDOLA/crvUSD`:
  - `pool_oracle`: `0x22cBFD0f788c75F52e3a3f1Fe379dE2833996EDD`
  - `agg_wrapper`: `0xA4414fa8ac7a76425F496BC2D6F7d388317149e9`
  - `price_oracle`: `0x0117ba42D18EaC940b469F81eD0a135ca23A1003`
  - `controller`: `0xC77d97cF01737EB7aCE46cAb7cd9F60eC51a40c0`
  - `vault`: `0x2b5a321C3cb1F33e1ABECD047C2649D0b4C47eBa`

Note: deployment JSONs contain many markets and may include locally recorded dry-run/test deployments; do not assume every entry is live production. Verify code and factory/controller state on-chain.

## 4. Oracle dependency map

| Consumer | Value moved | Price variable / call | Source | Transform | Pattern |
|---|---|---|---|---|---|
| LlamaLend controller borrow/liquidate/soft-liquidate | Collateral value, debt health, AMM liquidation bands | `price()` / `price_w()` from configured oracle | V1 aggregator or V2 oracle chain | Depending on oracle: EMA, Curve `price_oracle`, Chainlink EMA, ERC4626 share price | P01/P02/P03/P04/P12 |
| `AggregatorStablePrice.price()` | Stablecoin USD price for crvUSD markets | `Stableswap.price_oracle()`, `get_virtual_price()`, `totalSupply()` | Multiple Curve stable pools | Inverse if needed; virtual-liquidity weighted; softmax weighting with `SIGMA`; ignores pools below `MIN_LIQUIDITY`; returns 1e18 if none | P03/P10/P01 |
| `CurvePoolOracle.price()` | Base/quote price | Curve pool `price_oracle(i)` (auto-detects no-arg) | Curve pool oracle | Select base/quote indices; product chain in `OracleFromCurvePools` | P03/P01 |
| `ChainlinkEMA.price()` | Chained asset price | Chainlink `latestRoundData`/historical rounds | Chainlink feed | EMA over intervals (`SMOOTHING_FACTOR = 2e18/(N+1)`), walk historical rounds, reset on phase change | P06/P03/P07 |
| `ERC4626EMAOracle.price()` | Vault share price in underlying | `vault.convertToAssets(1e18)` | ERC4626 vault | `min(spot, EMA_up)`; downside snaps immediately; `price_w` persists | P04/P03 |
| `ERC4626EMAWrapper.price()` | Wrapped vault asset price | base oracle × share-price EMA | Base oracle + vault | `p1 * min(spot, EMA) / WAD` | P04/P03 |
| `OracleFromCurvePools` | Chained collateral price | Up to 8 pool `price_oracle` readings | Curve pools | Product of collateral/borrowed ratios | P03/P10 |
| `ChainOracle` | Chained asset price | Up to 10 oracle `price()` values | Chained oracles | Product with 1e18 rescaling; `price_w` calls each `price_w` | P03/P04 |

## 5. Already checked / killed hypotheses

- **Simple spot-reserve read assumption:** not true for the inspected oracle sources; v2 `CurvePoolOracle` reads `price_oracle`, `AggregatorStablePrice` reads `price_oracle` + virtual price/supply, and Chainlink EMA uses historical rounds.
- **Naive ERC4626 donation attack on v2:** the v2 `ERC4626EMAOracle`/`Wrapper` explicitly smooths upward share-price moves and uses `min(spot, ema)`, blocking an instantaneous upward donation from raising the oracle price. It also warns about a **decimals offset** issue: if a vault has `_decimalsOffset()` (virtual shares), `convertToAssets(1e18)` is off by `10**offset` with no revert. This is a configuration/deployment check, not a generic donation bug.
- No live-specific hypotheses have been killed yet.

## 6. Open questions / unknowns

1. **Live market exposure:** Which LlamaLend/V2 markets on Ethereum/Optimism/Arbitrum/Fraxtal hold the most collateral and debt? What are their controllers, vaults, oracles, AMMs, and collateral tokens? The DefiLlama chain TVL split is not yet mapped to specific markets.
2. **Oracle type per market:** Which markets use `AggregatorStablePrice`, `ChainlinkEMA`, `ERC4626EMA*`, `CurvePoolOracle`, `OracleFromCurvePools`, `StableSwapNGLPOracle`, `ChainOracle`, or other custom oracles? Are any controllers still using legacy spot or unprotected price sources?
3. **`AggregatorStablePrice` live configuration:** What are `n_price_pairs`, each `price_pairs(i)` (pool + `is_inverse`), `SIGMA`, `stablecoin()`? What are current pool supplies, virtual prices, and oracle prices? Are any qualifying pools thin enough to manipulate, and what is the cost to move one pool's `price_oracle`?
4. **Edge cases:** If all pairs drop below `MIN_LIQUIDITY`, the aggregator returns `1e18`. Could an attacker force that condition (e.g. by moving supply out) and make the price default to exactly $1? What does the consumer do with that?
5. **ChainlinkEMA assumptions:** For each deployed instance, what are `OBSERVATIONS`, `INTERVAL`, `chainlinkFeed`, and current price? Can stale rounds, feed phase changes, or `MAX_LOOKBACK` behavior be exploited? Does a feed with very few updates or an old first round distort EMA?
6. **ERC4626 decimals offset:** Do any listed/relevant ERC4626 vaults use OZ virtual shares (`_decimalsOffset() != 0`)? The source explicitly warns that this makes `convertToAssets(1e18)` off by `10**offset` without reverting.
7. **V1 vs V2 deployment status:** Which markets are V1 vs V2, and do both use verified current code? Check local deployment JSONs against on-chain controllers and factories.
8. **Soft liquidation mechanics:** How does the AMM consume oracle price and `price_w` state? Can an attacker trigger/exploit soft liquidation or band rebalancing with a short-lived price move? Check caps/borrow caps and whether `price_w` is called in the same transaction as trades.
9. **Read-only reentrancy:** Can oracles be read during Curve pool callbacks/ETH transfers/liquidity operations while pool state is inconsistent? Check pool reentrancy locks and whether oracle consumers are reachable mid-callback.
10. **TVL verification and liquidity:** Does the protocol actually hold enough borrowable crvUSD/other assets to pay out an exploit, and what are supply/borrow caps?

## 7. Attack hypotheses to test (ordered)

1. **Oracle configuration mismatch per market (P07):** Enumerate each live controller's `price_oracle()` / oracle contract and verify its type, token/coin indices, base/quote direction, decimals, and whether it is initialized with current data.
2. **`AggregatorStablePrice` weighted-source manipulation (P03/P10):** For the live pair list, model moving one qualifying pool's `price_oracle` (within pool EMA/oracle update constraints) and compute the aggregator price shift vs cost; test whether a pool can be pushed below `MIN_LIQUIDITY` to shift weights or trigger the 1e18 fallback.
3. **ERC4626 decimals-offset mispricing (P04/P07):** Check all vaults used with `ERC4626EMAOracle`/`Wrapper` for decimals mismatch or decimals offset; if present, quantify over/under-valuation and borrow capacity.
4. **ChainlinkEMA freshness/phase transition (P06/P07):** Test how price behaves across long gaps in Chainlink rounds, phase changes, and `MAX_LOOKBACK`; check for stale answer use or excessive smoothing that misprices a real depeg.
5. **`price_w` state-update timing (P03/P04):** Determine who calls `price_w` and when. If the EMA only advances when `price_w` is called, can an attacker time deposits/borrows before/after an update to exploit the difference between `price()` and `price_w()`?
6. **Curve pool oracle manipulation (P03/P01):** For markets using `CurvePoolOracle`, inspect `ma_time`/oracle update rules and pool depth. Check whether a large swap can move the pool's `price_oracle` enough within the LlamaLend loan discount/liquidation threshold.
7. **Soft-liquidation / AMM interaction (P12):** Simulate oracle movement causing soft liquidation at unfavorable bands or allow attacker to buy collateral cheaply and reverse the price.
8. **Read-only reentrancy during Curve liquidity operations (P05):** Test whether `AggregatorStablePrice.price()` or a market oracle reads manipulable virtual price during add/remove liquidity/ETH callback.

## 8. Next-session checklist

### Step A — map live markets
1. Use local deployment JSONs and Curve factory/lens contracts to enumerate live Ethereum and Optimism markets, then check Arbitrum/Fraxtal as supported.
2. For each material market, call `controller`, `vault`, `amm`, `price_oracle`, `collateral_token`, `borrowed_token`, `total_debt`, `total_collateral`, monetary policy/vault debt.
3. Identify which markets correspond to the Top TVL and whether the deployment JSON oracle addresses are deployed and active.

### Step B — inspect oracle implementations in live markets
1. For Ethereum `AggregatorStablePrice` `0x18672b...`: call `n_price_pairs()`, `price_pairs(0..n-1)`, `price()`, `sigma()`, `stablecoin()`. For each pool, call `coins`, `price_oracle`, `get_virtual_price`, `totalSupply`, `ma_time`/`ma_exp_time`, balances.
2. For example market oracles in configs (`0x83dB...`, `0x4458...`, `0x0117...`, `0x22cB...`, `0xF9F3...`), verify code/source and call `price()`, plus type-specific getters (`chainlinkFeed`, `OBSERVATIONS`, `INTERVAL`, `VAULT`, `ORACLE`, `POOLS`, `ORACLES`).
3. Check every deployed ERC4626 oracle's `VAULT` for `decimals()` vs underlying decimals and whether it uses OZ `_decimalsOffset`/virtual shares.
4. Check `ChainlinkEMA` instances for feed freshness, phase changes, observations, interval, and current `price()`/`price_w()`.

### Step C — live exposure and economics
- Aggregate collateral/debt per oracle type. Prioritize markets with large debt/collateral and custom/EMA oracles.
- Model cost to move the oracle input vs borrow/liquidation extraction, including pool depth, fees, swap slippage, EMA delay, flash-loan premium, caps, and whether the move must persist across blocks.
- For Curve pools, use actual reserves/liquidity and `ma_time` to estimate achievable oracle movement; do not assume spot manipulation moves `price_oracle` 1:1.

### Step D — PoC plan (Foundry unavailable now)
- Write fork tests for Ethereum and Optimism using real controllers/oracles/pools; assert net profit after unwinding and all costs.
- Test both atomic paths and multi-block paths; label multi-block / capital-locked paths accordingly.
- Until compiled and run, keep findings unverified.

## 9. Relevant local files and commands

- Repo: `/tmp/opencode/repos/curve-stablecoin`
- Price oracle sources: `curve_stablecoin/price_oracles/`
- Aggregator source: `curve_stablecoin/price_oracles/aggregate_stable_price/AggregateStablePrice.vy`
- Markets: `deployments/llamalend/ethereum/markets/*.jsonc`, `deployments/llamalend/optimism/markets/*.jsonc`
- Verified source snapshot: `/tmp/opencode/discovery/sourcify/0x18672b1b0c623a30089a280ed9256379fb0e4e62_AggregatorStablePrice-aggregatorofstablecoinpricesforcrvUSD.vy`
- Helper: `/tmp/opencode/eth.py`; Ethereum chainId 1 via local eRPC if running; Optimism chainId 10.
- Do not modify protocol source. Do not use historical incident/benchmark data.

## 10. Evidence rules reminder

- Discovery evidence only: current DefiLlama metadata, official docs, verified source, read-only live state.
- No mainnet transactions; protocol source remains read-only.
- No finding without economics and a passing fork PoC; do not report a hypothesis as confirmed.
