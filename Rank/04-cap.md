# Rank 4 — Cap

**Chain:** Ethereum mainnet (chainId 1)  
**DefiLlama TVL snapshot:** ~$92.6M  
**Audit-priority confidence:** **Medium**  
**Status:** Discovery-only. Source and deployment configs inspected locally; **no live Cap addresses, feeds, prices, or exposures have been verified yet.** No PoC and no confirmed finding.

## 1. Why confidence is Medium

**Why it made the top five:**
- Cap has high TVL (~$92.6M) and DefiLlama lists RedStone and Chainlink as primary oracles.
- The local repo contains a non-trivial oracle implementation with multiple adapters rather than a single immutable feed:
  - `ChainlinkAdapter` for push feeds.
  - `LBTCAdapter` combining a Chainlink price with an LBTC/BTC rate oracle.
  - `CapTokenAdapter` pricing cUSD from the weighted value of its underlying assets and vault `totalSupplies`.
  - `StakedCapAdapter` multiplying cUSD's price by stcUSD `convertToAssets`.
  - `UniswapV3Adapter` using chained Uniswap V3 TWAP observations plus a base oracle.
  - `PriceOracle` primary/backup fallback with per-asset staleness.
  - `RateOracle` adapters (`VaultAdapter`, `AaveAdapter`, etc.) for interest-rate inputs (separate from price, but part of the oracle surface).
- `StakedCap` implements an ERC4626 with permissionless `notify()` and linear locked-profit vesting. `totalAssets()` is `storedTotal - lockedProfit()`, and `StakedCapAdapter` prices stcUSD off `convertToAssets`; this accounting is an obvious area to test carefully.
- Config files contain mainnet deployment addresses, giving the next session immediate read-only verification targets rather than starting from zero.

**Why not Medium-High / High yet:**
- No live verification has been done: we do not yet know which oracle data entries are active, which assets are listed, current staleness values, active exposures, or whether the config addresses are current production deployments.
- Several adapters are conventional or guarded:
  - `VaultAdapter` computes a utilization-based **rate**, not a price; do not confuse it with price manipulation.
  - `StakedCap.notify()` locks the new profit and unlocks it linearly, so a simple donation does not immediately raise `totalAssets()` unless `lockDuration` is zero or vesting semantics are exploited.
  - Uniswap V3 pricing uses `consult` TWAP observations, not `slot0`.
- The strongest paths are therefore configuration/identity issues or assumptions in the wrapper/NAV adapters, not yet a demonstrated exploit.

**What would raise confidence:** live verification of the configured oracle/adapters and listed assets showing a material price consumer where an adapter's manipulable input (e.g. ERC4626 share rate, a short-window TWAP, stale/misconfigured feed, or primary/backup mismatch) moves borrow/liquidation value profitably.  
**What would kill/downgrade it:** all listed assets priced by fresh standard Chainlink/RedStone feeds with correct staleness and no material exposure to custom adapters, or custom adapters have effective bounds/vesting that block profit.

## 2. Scope and source inventory

Local repo: `/tmp/opencode/repos/cap-contracts`

Key price/oracle files:

| File | Role |
|---|---|
| `contracts/oracle/Oracle.sol` | Unified UUPS `PriceOracle` + `RateOracle` |
| `contracts/oracle/PriceOracle.sol` | Stores per-asset `OracleData{adapter,payload}` and backup; `getPrice` uses primary, falls back if price==0 or stale; reverts `PriceError` if backup also invalid |
| `contracts/oracle/RateOracle.sol` | Stores market/utilization oracle data, benchmark/restaker rates; `_getRate` returns 0 on call failure |
| `contracts/oracle/libraries/ChainlinkAdapter.sol` | Returns Chainlink answer scaled to 8 decimals; passes through `latestRoundData` `updatedAt` |
| `contracts/oracle/libraries/LBTCAdapter.sol` | Chainlink LBTC price × `IStakedLBTCOracle.getRate()`; `lastUpdated` only reflects Chainlink feed |
| `contracts/oracle/libraries/CapTokenAdapter.sol` | cUSD price from weighted vault asset supplies × asset oracle prices ÷ cUSD supply; returns min underlying `lastUpdated` |
| `contracts/oracle/libraries/StakedCapAdapter.sol` | cUSD price × stcUSD `convertToAssets(10**capTokenDecimals)` |
| `contracts/oracle/libraries/UniswapV3Adapter.sol` | Chained Uniswap V3 TWAP `consult` + base oracle; uses `UniswapV3OracleLibrary` |
| `contracts/oracle/libraries/VaultAdapter.sol` | Rate oracle based on utilization index/slopes/limits; not a price oracle |
| `contracts/oracle/libraries/AaveAdapter.sol`, `MarketRateAdapter.sol` | Additional rate adapters |
| `contracts/oracle/libraries/FixedPriceOracle.sol`, `FalconXUSDCAdapter.sol`, `WstETHAdapter.sol`, `AaveAdapter.sol`, `CapTokenAdapter.sol` | Other adapters to inspect if configured live |

Token/accounting:

- `contracts/token/StakedCap.sol` — ERC4626 upgradeable token with `notify()`, `lockedProfit()`, `totalLocked()`, `lockDuration()`, `lastNotify()`, `totalAssets()`, `_deposit`, `_withdraw`.
- `contracts/deploy/service/ConfigureOracle.sol` — wiring of cToken price via `CapTokenAdapter` and stcToken price via `StakedCapAdapter`.

Config artifacts:

- `/tmp/opencode/repos/cap-contracts/config/cap-infra.json`
- `/tmp/opencode/repos/cap-contracts/config/cap-vaults-1.json`
- `/tmp/opencode/repos/cap-contracts/config/cap-eigen.json`
- `/tmp/opencode/repos/cap-contracts/config/cap-symbiotic.json`
- `/tmp/opencode/repos/cap-contracts/config/cap-mega.json`

## 3. Mainnet addresses from repository config (NOT live-verified)

From `config/cap-infra.json` (chain `1`):

- Oracle proxy: `0xcD7f45566bc0E7303fB92A93969BB4D3f6e662bb`
- VaultAdapter: `0xC6504C2c918c8C17eE2F1e01AEFa43b1f27849eC`
- FixedPriceOracle: `0xC96d5EC90B07fe2a96253990Dc7eF2df22FDe0b3`
- Adapter libraries:
  - ChainlinkAdapter: `0xc850409DC3587039e87930008217B6622CC3B2E2`
  - CapTokenAdapter: `0xAcc9ce4C15A0F6A2bec49C3F81261d60553D2Faf`
  - StakedCapAdapter: `0xdf48Eb321B38bc19E7F5b2CCA8242Cc6B9a6EcD0`
  - LBTCAdapter: `0x7aA9896a606314335A09fE66d069d11ab50D40DF`
  - AaveAdapter: `0xf4DE2D82904D528E8F0fE9c374218aE6B0A86d7e`

From `config/cap-vaults-1.json`:

- cUSD: `0xcCcc62962d17b8914c62D74FfB843d73B2a3cccC`
- stcUSD: `0x88887bE419578051FF9F4eb6C858A951921D8888`
- USDC asset listed for cUSD vault: `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48`
- Fee auction: `0xa1a20aBdc873CF291c22Ce3C8968EC06277324D0`
- Fee receiver: `0x0036c7b9b62c53F47c804a5643F0c09f864beF0b`

From `config/cap-infra.json` implementation entries (do **not** treat as proxies without checking): `oracle` impl `0xbFe4D64E61a3a02C4781a65FA343007de7ea9F14`, `stakedCap` impl `0x42c0e0ef7C2F35de073F4d6f9c0e4483429c3D31`, `vaultAdapter` impl `0xac9901D26c8B3f2381558BD30b3e2c7963bA471A`, `wrapper` `0x7925c2f66fd1Ae8663D56D70CDcc2508b1D25233`.

## 4. Oracle dependency map

| Consumer | Value moved | Price variable / call | Source | Transform | Pattern |
|---|---|---|---|---|---|
| Cap borrow/liquidation/valuation consumers | Collateral value, borrow capacity, liquidation | `Oracle.getPrice(asset)` | Per-asset `oracleData` primary → backup | Adapter call, staleness gate, fallback | P06/P07/P13 |
| `ChainlinkAdapter.price(source)` | Asset price | Chainlink `latestRoundData` | Push oracle | Negative→0; scale decimals to 8; returns feed `updatedAt` | P06/P07 |
| `LBTCAdapter.price(source, lbtcOracle)` | LBTC price | Chainlink price + `getRate()` | Push feed + ratio oracle | `price * ratio / 1e18`; freshness only from Chainlink `updatedAt` | P04/P06/P07 |
| `CapTokenAdapter.price(capToken)` | cUSD price | `IVault.assets`, `totalSupplies`, recursive `getPrice(asset)` | Underlying vault positions + asset oracles | Weighted average of underlying USD values divided by cUSD total supply; min `lastUpdated`; zero supply returns 1e8 | P04/P11/P13 |
| `StakedCapAdapter.price(stcToken)` | stcUSD price | base cUSD price + `convertToAssets` | `CapTokenAdapter` + `StakedCap.totalAssets()` | `cUSDPrice * convertToAssets(10**cUSDDec) / 10**cUSDDec` | P04/P06 |
| `UniswapV3Adapter.price(data)` | Token price via pool route | `consult(pool, twapPeriod)` ticks + base oracle | Uniswap V3 TWAP + base `getPrice` | Chained ticks → quote → `basePrice * 1e18 / amountOut`; `lastUpdated` inherited from base | P02/P03/P06/P07 |
| `RateOracle.marketRate/utilizationRate` | Interest-rate inputs | `VaultAdapter.rate`, `AaveAdapter.rate`, etc. | Vault utilization/slopes or Aave data provider | Utilization-based multiplier/slope; failure returns 0 | P11/P13 |

Important source observations already read:

- `PriceOracle.getPrice` runs primary adapter via `staticcall`; if `price == 0` or stale (`block.timestamp - lastUpdated > staleness[asset]`), it runs the backup adapter; if both fail it reverts. `staleness` is admin-configured per asset; a zero/misconfigured value can force fallback or revert.
- `StakedCap.notify()` requires `lastNotify + lockDuration <= block.timestamp`, sets `totalLocked = balance - storedTotal` and `storedTotal = balance`, then `lockedProfit()` decreases linearly. Immediately after `notify`, `totalAssets = storedTotal - totalLocked`, so an ordinary donation is not immediately reflected in `convertToAssets` unless `lockDuration == 0` or timing/accounting edge cases exist.
- `StakedCap._deposit`/`_withdraw` update `storedTotal` by assets; check interaction with `totalLocked` and locked-profit vesting across deposits/withdrawals.
- `CapTokenAdapter` uses `totalSupplies(asset)` from the cUSD vault, not raw token balances; this reduces donation sensitivity but depends on vault accounting and recursive asset prices.
- `UniswapV3OracleLibrary.consult` was not yet fully reviewed; verify how it handles missing observations/old observations and whether TWAP periods are bounded when oracle data is set.
- `VaultAdapter` is a **rate** adapter, not used for asset pricing; do not report it as a price oracle bug by itself.

## 5. Already checked / killed hypotheses

- **No live hypotheses have been killed yet.**
- Preliminary source reasoning:
  - A simple immediate donation to StakedCap is not expected to raise `totalAssets()` atomically because `notify()` locks the profit; this needs confirmation with live `lockDuration()` and vesting math before discarding.
  - `VaultAdapter` is not a price source.
  - `UniswapV3Adapter` uses TWAP observations, not direct `slot0` spot.

## 6. Open questions / unknowns

1. **Live deployment truth:** Do the config addresses match current Ethereum mainnet code? Verify `eth_getCode` and proxy implementations for `0xcD7f...`, cUSD, stcUSD, adapters, and libraries.
2. **Actual listed assets and oracle payloads:** Call `priceOracleData(asset)` and `priceBackupOracleData(asset)` for listed assets. Which assets use Chainlink, RedStone, LBTCAdapter, UniswapV3Adapter, FixedPriceOracle, or CapTokenAdapter? What is `staleness[asset]`?
3. **Which custom adapters are live?** The repo has many adapters, but configs may not wire all of them. Confirm adapter addresses and payloads on-chain.
4. **cUSD/stcUSD live price path:** Are cUSD and stcUSD priced via `CapTokenAdapter`/`StakedCapAdapter`? What is `lockDuration()`, `lastNotify()`, `totalLocked()`, `totalStored`/`totalAssets()`, `convertToAssets()`? Is `notify()` currently callable or recently called?
5. **Exposure:** Where does the ~$92.6M TVL sit (cUSD vault, stcUSD, lending markets)? Which assets are collateral/borrowable and with what LTV/caps? Are there active borrowers whose debt is priced by each adapter?
6. **LBTC ratio freshness:** If `LBTCAdapter` is live, does `IStakedLBTCOracle.getRate()` have independent staleness checks? `LBTCAdapter` returns only the Chainlink feed's `updatedAt`, so a stale ratio can pass the `PriceOracle` staleness check.
7. **Uniswap V3 TWAP correctness:** What `twapPeriods` and token routes are configured? Are pools deep enough, cardinality sufficient, and `consult` robust at the boundary of available history? Can the caller influence route/period payload? (Only admin sets `OracleData`, so look for misconfiguration rather than attacker-supplied payload.)
8. **CapTokenAdapter accounting:** Can an attacker manipulate `IVault.totalSupplies(asset)` or a recursive underlying asset's `getPrice`? Check whether `totalSupplies` can be changed by donation/direct transfer or permissionless vault actions.
9. **Oracle fallback:** Are primary and backup feeds the same adapter/feed (as `ConfigureOracle._initChainlinkPriceOracle` does for Chainlink assets)? If so, fallback adds no independence. Check whether backup is reachable and whether stale primary could silently switch to a worse feed.
10. **Rate paths:** Can `RateOracle` return 0 on failure or be manipulated via utilization to affect borrowing costs/accounting in a value-extracting way? Lower priority than price unless direct payout.

## 7. Attack hypotheses to test (ordered)

1. **Adapter/feed config mismatch (P07):** Verify each live asset's primary/backup oracle payload. Look for wrong feed address, token/quote direction, decimals, hardcoded price, missing rate, or too-short staleness causing fallback.
2. **StakedCap share-price accounting (P04/P07):** Test `StakedCap.totalAssets` / `convertToAssets` around `notify`, deposits, withdrawals, and reward injections. Check whether `lockedProfit` can be bypassed (e.g. `totalLocked` vs `storedTotal` on deposit/withdraw, `lockDuration == 0`, rounding, first-depositor inflation) and whether `StakedCapAdapter` amplifies it.
3. **CapTokenAdapter recursive valuation (P04/P11/P13):** Test whether cUSD price can be moved by manipulating `totalSupplies` or any underlying asset oracle; check if recursive call can hit the same/fallback oracle or stall.
4. **LBTC ratio staleness (P06/P07):** If live, test whether stale or manipulable `getRate()` can change LBTC price while `lastUpdated` remains fresh from Chainlink.
5. **Uniswap V3 TWAP route (P02/P03):** Check configured routes/TWAP periods for short windows, thin pools, low cardinality, or base-price dependency; compute cost to move TWAP to a target.
6. **RateCursor/interest manipulation (P11/P13):** Lower priority: assess whether `VaultAdapter` utilization/slope math can be manipulated to misprice interest, fees, or liquidations.

## 8. Next-session checklist

### Step A — verify addresses (read-only)
1. Check `eth_getCode` for all config addresses and compare proxy implementation slots if proxies.
2. Call on Oracle `0xcD7f...`: `priceOracleData(cUSD)`, `priceBackupOracleData(cUSD)`, `priceOracleData(stcUSD)`, `priceBackupOracleData(stcUSD)`, `staleness(asset)`; decode returned adapter/payload.
3. Read cUSD `assets()` / `totalSupplies(asset)` and stcUSD `asset()`, `totalAssets()`, `totalSupply()`, `lockDuration()`, `lastNotify()`, `totalLocked()`, `convertToAssets(1e18)`.
4. Enumerate listed assets via Lens/Lender/Vault getters or config (`cap-vaults-*.json`) and verify their price oracle config and staleness.
5. Read `VaultAdapter` live slopes/limits and `RateOracle` market/utilization configs.

### Step B — source review
1. Read `contracts/oracle/libraries/UniswapV3OracleLibrary.sol` fully (consult, observation cardinality, overflow, tick chaining).
2. Read `contracts/token/StakedCap.sol` and its storage utils, plus the deployed vault's vault asset accounting for `totalSupplies`.
3. Read `contracts/vault/Vault.sol` (or equivalent) to see whether `totalSupplies` is manipulable and how asset prices feed borrow/liquidation.
4. Read `Lender`/`Delegation` price consumers to identify maximum extractable value and caps.
5. Inspect `FixedPriceOracle`, `FalconXUSDCAdapter`, `WstETHAdapter`, and `CapTokenAdapter` for any hardcoded/clamped behavior.

### Step C — live state and economics
- Read live prices from `Oracle.getPrice` for every material collateral/borrow asset and compare to independent market prices.
- Quantify TVL/borrow exposure per adapter and test whether a move in the adapter input changes borrow capacity/liquidation payout.
- Include flash-loan fees, swap/TWAP cost, vesting/lock delays, caps, and gas in any economics model.
- If the path requires waiting through `lockDuration`, label it multi-block/capital-locked rather than atomic.

### Step D — PoC plan (Foundry unavailable now)
- Write an Ethereum fork test using the verified production addresses; assert net profit after manipulation/unwind and all costs.
- Until `forge`/`cast` are available and the test runs, mark any exploit as unverified.

## 9. Relevant local files and commands

- Repo: `/tmp/opencode/repos/cap-contracts`
- Oracle source: `contracts/oracle/` and `contracts/oracle/libraries/`
- StakedCap: `contracts/token/StakedCap.sol`
- Deployment wiring: `contracts/deploy/service/ConfigureOracle.sol`, `DeployInfra.sol`, `DeployVault.sol`
- Configs: `/tmp/opencode/repos/cap-contracts/config/cap-*.json`
- Helper: `/tmp/opencode/eth.py`; Ethereum chainId 1 via local eRPC if running.
- No live verification was performed in the discovery snapshot. Do not cite config addresses as live-confirmed without checking code/state.

## 10. Evidence rules reminder

- Discovery evidence only: current DefiLlama metadata, official docs, verified source, read-only live state.
- Do not use historical exploit pages/names/tx hashes or benchmark archives.
- No mainnet transactions; protocol source remains read-only.
- No finding without economics and a passing fork PoC.
