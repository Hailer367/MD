# Rank 3 — Curvance

**Chain:** Monad (chainId 143)  
**DefiLlama TVL snapshot:** ~$124.1M  
**Audit-priority confidence:** **Medium**  
**Live snapshot:** block `133062455` (timestamp `1797957282`)  
**Latest revalidation:** block `133081136` (timestamp `1797962712`)  
**Status:** Discovery and live price-dependency mapping complete across all 31 markets and 29 assets. All top-level feeds, composed feed legs, custom Chronicle Scribe feeds, vault strategies, and authority paths have been resolved. **No confirmed exploitable oracle-manipulation finding and no PoC yet.**

## 1. Why confidence is Medium

**Why it made the top five:**
- Curvance is Monad's largest lending venue in the snapshot (~$124.1M TVL), with substantial oracle-dependent collateral and debt.
- The live oracle stack is a central `OracleManager` (`0x65adf8ae8420a58278de066593e6ff1713a137c5`) feeding two adaptors:
  - `ChainlinkAdaptor` `0x42b318abfde82a43b3685eb65a5863b9367b22e1` (source-verified exact match) for 28 assets.
  - `RedstoneClassicAdaptor` `0x4d48676f7b407a7715e84862dba42b276b8851ae` (source-verified) for `strUSD`.
- All 29 assets are supported and priced; the snapshot now covers 31 markets, 62 cTokens, 29 assets, 2 adaptors, and 29 top-level asset feeds with no remaining 429 gaps.
- The asset feed population is heterogeneous and heavily composed:
  - 16 Chainlink `AggregatorProxy` feeds (9,570-byte proxies) wrapping 16 OCR2 aggregators (7 at 22,336 bytes and 9 at 23,185 bytes).
  - 5 verified `CombinedAggregator` feeds (`earnAUSD`, `strUSD`, `savUSD`, `ezETH`, `syzUSD`).
  - 3 verified `VaultAggregator` feeds (`vUSD`, `YZM`, `hyAUSD`).
  - 6 verified `PendlePTAggregator` feeds (time-to-expiry linear discount, not a live Pendle AMM quote).
  - 3 static `StaticPriceAggregator`-style feeds (433 bytes): `sAUSD`, `muBOND`, `loAZND`.
  - 2 Redstone per-feed wrapper proxies (2,227 bytes) for `trUSD_FUNDAMENTAL` and `strUSD_FUNDAMENTAL`, both routing through a Redstone multi-feed wrapper reading main/reference adapters.
  - 2 custom 3,893-byte toll-gated Chronicle Scribe wrappers: `wsrUSD` and `aguaUSDCgc`.

**Why not Medium-High / High yet:**
- No candidate has been turned into a profitable, same-transaction attack with real pool depth, caps, and gas/premium costs.
- The two custom `wsrUSD` / `aguaUSDCgc` 3,893-byte feeds resolve to toll-gated Chronicle Scribe wrappers. `poke` requires an aggregate Schnorr signature over `(wat, val, age)` with exactly `bar = 13` registered signers, enforces strictly increasing `age` against the last stored age, and rejects future ages; all Scribe/wrapper mutators (`lift`, `drop`, `setBar`, `setScribe`, authority changes) resolve to Timelock/Safe/EOA controllers. No unprivileged or replayable write path was found.
- `vUSD` and `YZM` strategy contracts resolve to 130-byte ERC-1967 proxies over Sourcify-verified `AccountableOpenTerm` / `AccountableOpenTermYuzuV1` implementations. Share-price accrual is time-based; `dvnPublisher`, `priceOracle`, `proofSigner`, and `safetyModule` are zero/disabled where exposed, and no permissionless revaluation path was found.
- The four composed-feed secondary OCR2 legs are `AccessControlledOCR2Aggregator 1.0.0` push feeds (22,337 bytes, 10 transmitters, owner `0x73877fe3…`). At the last probe `savUSD`, `syzUSD`, and `ezETH` secondary legs were ~83.1k–83.6k seconds old against the `86,520s` heartbeat, leaving them only ~53–58 minutes from expiry; this is a liveness/fail-stop boundary, not a manipulation vector.
- The static feeds (`sAUSD`, `loAZND`, `muBOND`) are immutable fixed-answer contracts, not attacker-writable. Their reviewed token mechanics do not provide a permissionless upward revaluation path; `sAUSD` and `loAZND` feed values are at or below token `convertToAssets` NAV, and all three Curvance markets currently have mint/borrow pauses that block adding new positions.
- Market caps/LTVs and pause states limit some paths, and several large collateral assets (`wsrUSD`, `vUSD`, `savUSD`, `aguaUSDCgc`, `strUSD`) currently have zero debt in their own markets; extraction would require borrowing a different asset against them.

**What would raise confidence:** proof of an unprivileged or replayable write in the Scribe/Redstone/OCR2 layers, a strategy/VaultAggregator share-price path not covered by the verified source, or an economically viable edge at a feed-guard/heartbeat boundary.  
**What would kill/downgrade it:** monitoring confirms feed freshness and authority state remain stable and no new listing or adaptor exposes an unverified sensitive feed.

## 2. Scope and source inventory

Local repo: `/tmp/opencode/repos/curvance-contracts` (branch `develop`, HEAD `0a84e5e`).

Key source files reviewed:

| File | Role |
|---|---|
| `contracts/oracles/OracleManager.sol` | Central price lookup; selects adaptors and returns price data |
| `contracts/oracles/adaptors/BaseOracleAdaptor.sol` | Price-guard clamp logic, staleness validation, permission checks |
| `contracts/oracles/adaptors/chainlink/ChainlinkAdaptor.sol` | Chainlink proxy pricing; heartbeat, guard, decimal normalization |
| `contracts/oracles/adaptors/redstone/RedstoneClassicAdaptor.sol` | Redstone Classic pricing path |
| `contracts/oracles/adaptors/wrappedAggregators/CombinedAggregator.sol` | Primary × secondary; secondary heartbeat and optional `pg` guard only |
| `contracts/oracles/adaptors/wrappedAggregators/VaultAggregator.sol` | Underlying price × ERC4626 `convertToAssets(10**vaultDecimals)` |
| `contracts/oracles/adaptors/wrappedAggregators/BaseWrappedAggregator.sol` | Wrapper round metadata handling |
| `contracts/oracles/adaptors/wrappedAggregators/PendlePTAggregator.sol` | Linear time-to-expiry PT discount; reverts if expiry > 1 year |
| `contracts/oracles/adaptors/wrappedAggregators/StaticPriceAggregator.sol` | Static price feed path |
| `contracts/interfaces/IMarketManager.sol` | `actionsPaused` ordering `(mintPaused, collateralizationPaused, borrowPaused)` and market config |
| `contracts/market/optimizer/LendingOptimizer.sol` | `hyAUSD` vault accounting, share price, caps, rebalance |
| `contracts/market/token/BaseCToken.sol` | cToken accounting, exchange rate, pause/cap behavior |
| Chronicle `Scribe` source (`scribe_v120.sol`) | `poke` Schnorr quorum (`bar`), monotonic age, `lift`/`drop`/`setBar` auth, Scribe read paths |
| `AccountableOpenTerm.sol`, `AccountableOpenTermYuzuV1.sol` (Sourcify) | `vUSD`/`YZM` strategy share-price accrual and publisher/oracle fields |
| `OpportunityOVault.sol` (Sourcify) | `aguaUSDCgc` rate-factor accounting, admin/rate functions, cross-chain receive |
| `tests/oracles/OracleManager/integrations/` | Prior regression tests (pointer fail-stop, reciprocal quote cycle, reverting adaptor fallback, approval migration, Pendle loss-aware) |

Live snapshot artifacts under `/tmp/opencode/discovery/`:

- `curvance_live.json` — complete snapshot at block `133062455`: 31 market managers, 62 cTokens, 29 assets, adaptor configs, guards, raw calls.
- `summary.txt` — human-readable asset/adaptor/aggregator/vault/market dump through MM30.
- `deep_probe.json` — expanded probes for all top-level and second-level aggregators (proxy targets, descriptions, heartbeats, guards, rounds).
- `feed_graph_probe.json` — direct and secondary aggregator metadata, latest round data, and static feed answers at the latest revalidation.
- `feed_fingerprints.json` — bytecode sizes and selectors for all feed/adaptor addresses.
- `feed3892_full.asm` — full disassembly of the 3,893-byte `wsrUSD` feed; structure also applies to `aguaUSDCgc`.
- `sourcify_status.txt` and `sourcify/` — Sourcify v2 results and verified sources, including OpenTerm strategy implementations `0x62D83E8d…` and `0x12d64B68…`.
- `sourcify_redstone/` — verified Redstone multi-feed wrapper implementation `0xf6de0bbe…` (`MonadMultiFeedAdapterWithoutRoundsWithReferenceV2`) and main adapter implementation `0xe4bfe407…` (`MonadMultiFeedAdapterWithoutRoundsV1`).
- `scribe_v120.sol` — Chronicle Scribe source used to map `poke`, `lift`, `drop`, `setBar`, and read selectors.
- `sources/AccountableVault.sol`, `AccountableAsyncRedeemVault.sol`, `oppovault_agua/src__OpportunityOVault.sol` — verified vault sources.

Tooling note: Monad RPC calls went through a local `eRPC` cache at `http://127.0.0.1:4000/main/evm/143`; no mainnet transactions were sent. Foundry (`forge`/`cast`/`anvil`/`solc`) is not installed in this workspace, so no fork test was compiled or run here.

## 3. Live addresses and exposure

### Central contracts

- `OracleManager`: `0x65adf8ae8420a58278de066593e6ff1713a137c5` (live manager; `0x32fad39e79fac67f80d1c86cbd1598043e52cdb6` is the older manager being migrated from).
- `CentralRegistry`: `0x1310f352f1389969ece6741671c4b919523912ff`.
- `ChainlinkAdaptor`: `0x42b318abfde82a43b3685eb65a5863b9367b22e1` (verified exact match to repo `ChainlinkAdaptor.sol`).
- `RedstoneClassicAdaptor`: `0x4d48676f7b407a7715e84862dba42b276b8851ae` (verified match to repo `RedstoneClassicAdaptor.sol`).
- All observed assets have a single configured adaptor; no fallback/second adaptor is active in the snapshot (`priceLower == priceHigher` for every asset).

### Exposure by underlying asset (snapshot, USD at snapshot oracle prices)

Aggregated across all 62 cTokens. USD values use snapshot oracle prices and token decimals.

| Underlying asset | Price (USD) | cToken supply (USD) | Collateral posted (USD) | Outstanding debt (USD) | cTokens | Markets with collateral | Markets with debt |
|---|---:|---:|---:|---:|---:|---:|---:|
| wsrUSD | $1.11531 | $65,631,400 | $65,631,400 | $0 | 2 | 2 | 0 |
| USDC | $0.99982 | $50,285,014 | $39,192,157 | $48,730,131 | 9 | 7 | 6 |
| AUSD | $0.99960 | $37,989,283 | $20,948,576 | $35,503,009 | 16 | 16 | 14 |
| vUSD | $1.05968 | $26,221,996 | $26,221,996 | $0 | 1 | 1 | 0 |
| eBTC | $45,276.77 | $24,962,464 | $9,108,021 | $276,197 | 1 | 1 | 1 |
| savUSD | $1.22561 | $12,380,008 | $12,380,003 | $0 | 2 | 2 | 0 |
| aguaUSDCgc | $1.05036 | $9,228,198 | $9,228,198 | $0 | 1 | 1 | 0 |
| strUSD | $1.04994 | $2,266,128 | $2,265,903 | $0 | 1 | 1 | 0 |
| PT-USDat-14JAN2027 | $0.99382 | $1,950,653 | $1,950,653 | $0 | 1 | 1 | 0 |
| WBTC | $45,277.45 | $1,476,434 | $1,239,812 | $1,469,939 | 2 | 2 | 1 |
| earnAUSD | $1.05845 | $1,305,945 | $1,299,377 | $0 | 1 | 1 | 0 |
| shMON | $0.01230 | $320,274 | $297,318 | $0 | 1 | 1 | 0 |
| WMON | $0.00737 | $177,958 | $84,012 | $160,217 | 6 | 6 | 6 |
| YZM | $1.07385 | $156,199 | $156,199 | $0 | 1 | 1 | 0 |
| PT-AUSD-17DEC2026 | $0.99960 | $122,434 | $122,434 | $0 | 1 | 1 | 0 |
| WETH | $1,469.17 | $100,597 | $96,615 | $7,609 | 2 | 2 | 2 |
| syzUSD | $1.10468 | $86,103 | $86,100 | $0 | 1 | 1 | 0 |
| sMON | $0.00836 | $55,044 | $54,551 | $0 | 1 | 1 | 0 |
| hyAUSD | $1.02652 | $36,710 | $36,708 | $0 | 2 | 1 | 0 |
| gMON | $0.00827 | $21,870 | $21,414 | $0 | 1 | 1 | 0 |
| muBOND | $1.05368 | $16,100 | $15,094 | $0 | 1 | 1 | 0 |
| ezETH | $1,604.66 | $8,997 | $8,963 | $0 | 1 | 1 | 0 |
| aprMON | $0.00819 | $4,187 | $4,040 | $0 | 1 | 1 | 0 |
| loAZND | $1.00000 | $2,556 | $2,531 | $0 | 1 | 1 | 0 |
| sAUSD | $1.00509 | $127 | $127 | $0 | 1 | 1 | 0 |
| PT-AUSD-8OCT2026 | $0.99960 | $13 | $10 | $0 | 1 | 1 | 0 |
| PT-earnAUSD-8OCT2026 | $0.99960 | $2 | $1 | $0 | 1 | 1 | 0 |
| PT-reUSD-10DEC2026 | $0.99982 | $0 | $0 | $0 | 1 | 0 | 0 |
| PT-reUSD-20MAY2027 | $0.93075 | $0 | $0 | $0 | 1 | 0 | 0 |
| **Total** | | **~$234.8M** | **~$190.5M** | **~$86.1M** | **62** | | |

Exposure concentration is in `wsrUSD` (~$65.6M collateral only), `USDC` (~$48.7M debt), and `AUSD` (~$35.5M debt). Any exploit of `wsrUSD`, `USDC`/AUSD pricing, or the vault-wrapped large collaterals (`vUSD` ~$26.2M, `savUSD` ~$12.4M, `aguaUSDCgc` ~$9.2M) would have the largest extraction surface.

Market pause states vary, and `IMarketManager.actionsPaused(cToken)` returns `(mintPaused, collateralizationPaused, borrowPaused)`. Fully paused markets in the snapshot (all three true) are MM4 (`aprMON`/`WMON`) and MM17 (`eBTC`/`WBTC`). In MM0, MM1, MM6, MM20, MM22, and MM29 the collateral cToken has minting paused while collateralization remains active, and the paired `cAUSD`/`cUSDC` borrow leg has borrowing paused (blocking new debt in those markets). MM27 `cstrUSD` has minting/collateralization active and borrowing paused. The largest exposures (`wsrUSD` markets MM14/MM25, `vUSD` MM16, `savUSD` MM18/MM19, `aguaUSDCgc` MM24) are fully unpaused.

## 4. Feed resolution

### Top-level feed families

| Asset(s) | Feed address(es) | Family / verified implementation | Notes |
|---|---|---|---|
| AUSD, USDC, BTC (18d), BTC (8d), ETH, MON, GMON/MON, APRMON/MON, SHMON/MON, SMON/MON, EarnAUSD/AUSD, SAVUSD/AVUSD, EZETH/ETH, YZUSD/USD, SYZUSD/YZUSD, PYUSD/USD | See feed map below | Chainlink `AggregatorProxy` (9,571 bytes) → OCR2 aggregator (22,336/23,185 bytes) | Push/OCR updates; OCR2 access controls and transmitters configured; not permissionless. Owner observed `0x73877fe34aa2b162430cef680fea268b8ec1c4f1`. |
| earnAUSD, strUSD, savUSD, ezETH, syzUSD | `0x4a048d…`, `0x5104ed…`, `0x7cb9a3…`, `0xc54481…`, `0xd1ca5f…` | `CombinedAggregator` (verified) | Primary × guarded secondary; secondary heartbeat checked; only secondary has `pg` guard. |
| vUSD, YZM, hyAUSD | `0xda13c3…`, `0xae3e9d…`, `0x0159b4…` | `VaultAggregator` (verified) | Underlying × vault exchange rate. |
| PT-AUSD-8OCT2026, PT-AUSD-17DEC2026, PT-earnAUSD-8OCT2026, PT-reUSD-10DEC2026, PT-reUSD-20MAY2027, PT-USDat-14JAN2027 | `0x3ed78c…`, `0x59e456…`, `0x4fc6c4…`, `0x3e0e57…`, `0x301e90…`, `0x673b09…` | `PendlePTAggregator` (verified) | Linear time-to-expiry discount, not a Pendle market quote. |
| sAUSD, muBOND, loAZND | `0x57b546…`, `0xe96447…`, `0x6ecb16…` | Static price feed (433 bytes) | Return fixed answers with `updatedAt = block.timestamp` in calls: 1.005088001012713076, 1.05367719, 1.0. |
| wsrUSD, aguaUSDCgc | `0x3ca7a1…`, `0x4b1ef8…` | Custom 3,893-byte toll-gated Chronicle Scribe wrapper | Wrapper reads `scribe().tryReadWithAge()`; `poke` is signed-quorum gated; see §5. |
| strUSD (underlying Redstone legs) | `0x85c4f8…` (trUSD_FUNDAMENTAL), `0xb81131…` (strUSD_FUNDAMENTAL) | Redstone per-feed wrapper proxies (2,227 bytes) → multi-feed wrapper `0x22d47686…` (impl `0xf6de0bbe…`) | Wrapped by `CombinedAggregator` `0x5104ed…`; per-feed wrappers expose `getDataFeedId()`; wrapper reads main `0x368eE51E…` / reference `0x98DC6E90…`. |

### Exact asset → top-level feed map

| Asset | Feed address | Feed type |
|---|---|---|
| AUSD | `0xed21588ea25adc77384d47a466f0f75eea58ebf3` | Chainlink proxy → OCR2 `0x253c9599…` (AUSD/USD) |
| USDC | `0x6789f81a983afe7bd4c2a557c27084ab705e56ab` | Chainlink proxy → OCR2 `0x90278b1d…` (USDC/USD) |
| WBTC | `0xbecfc1bc22c2ec1877435bad9f91bbeb9af59a0d` | Chainlink proxy → OCR2 `0x9d8b2a6b…` (BTC/USD, 18d) |
| eBTC | `0xc1d4c3331635184fa4c3c22fb92211b2ac9e0546` | Chainlink proxy → OCR2 `0xc6d6f57e…` (BTC/USD, 8d) |
| WETH | `0xce6538287b42d833f294662edad8b3da070c6902` | Chainlink proxy → OCR2 `0xef3c6c93…` (ETH/USD) |
| WMON | `0x432aacd32253b6683f6483fb0d3285ba0082efdb` | Chainlink proxy → OCR2 `0x810d5e3d…` (MON/USD) |
| gMON | `0x254ae1cf17fd15d7a8db35890a1355cebb8d5e75` | Chainlink proxy → OCR2 `0xaf165ea4…` (GMON/MON) |
| aprMON | `0x571d6ec8a919e9d6c31d386cae71abae60ba938a` | Chainlink proxy → OCR2 `0x124fe2b4…` (APRMON/MON) |
| shMON | `0x70b67142dede96af18945855d253cbf9e0d47e68` | Chainlink proxy → OCR2 `0xe3f1906c…` (SHMON/MON) |
| sMON | `0x8ceea95e5d1213091e0726c92347b7e222cf8c4a` | Chainlink proxy → OCR2 `0x0ebdee66…` (SMON/MON) |
| vUSD | `0xda13c308e5bd054c5cff7bc3fa67cb7f8b2dfe3c` | VaultAggregator(AUSD, vUSD) |
| YZM | `0xae3e9d51f1384a86c44fa7958b61f92be23cb284` | VaultAggregator(USDC, YZM) |
| hyAUSD | `0x0159b4d597a388c4263b1f8e113b4005808132cf` | VaultAggregator(AUSD, hyAUSD) |
| earnAUSD | `0x4a048d2dfd6cd75a7e239393a14ce913d756f992` | CombinedAggregator(AUSD/USD × EarnAUSD/AUSD) |
| savUSD | `0x7cb9a321c30c753c3f7c6af7ae8776e5c1524999` | CombinedAggregator(USDC/USD × SAVUSD/AVUSD) |
| ezETH | `0xc54481c5425f091dfbe7a8e2b264d7dcf4783cd4` | CombinedAggregator(ETH/USD × EZETH/ETH) |
| syzUSD | `0xd1ca5ffbba55d22fea4b047f70838c9ebfe6cba2` | CombinedAggregator(YZUSD/USD × SYZUSD/YZUSD) |
| strUSD | `0x5104ed7b5d3c67551800a4e8428c1f837bcb2ef5` | CombinedAggregator(trUSD_FUNDAMENTAL × strUSD_FUNDAMENTAL) |
| wsrUSD | `0x3ca7a151f4b8ca71cca9b2a13e6d2c1e268d5299` | Custom 3,893-byte Chronicle Scribe wrapper |
| aguaUSDCgc | `0x4b1ef8cbbf9845fedb1ecc168b9ac6d475d679e4` | Custom 3,893-byte Chronicle Scribe wrapper |
| sAUSD | `0x57b546362e562dfccae46ab69b953ce07f4ffd8a` | Static price feed |
| muBOND | `0xe9644771f22cf131130b6afa43767e4bfa6f4e45` | Static price feed |
| loAZND | `0x6ecb16faf9b0c0f7098204e0fe685d2960b4c0ba` | Static price feed |
| PT-AUSD-8OCT2026 | `0x3ed78ca090d4b20ac043505a880a04b0f23b6134` | PendlePTAggregator |
| PT-AUSD-17DEC2026 | `0x59e4565e827f4d5975bae3bd4029ee869deba499` | PendlePTAggregator |
| PT-earnAUSD-8OCT2026 | `0x4fc6c47e19df74fd36e910761358492e42ba3577` | PendlePTAggregator |
| PT-reUSD-10DEC2026 | `0x3e0e57da4a4d122b9775d6ff53f38b1488e52b0c` | PendlePTAggregator |
| PT-reUSD-20MAY2027 | `0x301e90817544282966ed4171289ffb93f4a7d6ea` | PendlePTAggregator |
| PT-USDat-14JAN2027 | `0x673b0994079618dc612e24fb68fc934734688c2c` | PendlePTAggregator |

### Composed feed details

- **EarnAUSD** `0x4a048d…`: primary `0xed2158…` (AUSD/USD), secondary `0x666086…` (`EarnAUSD / AUSD Exchange Rate`, 9,571-byte proxy → OCR2 `0x433eBD107fC1B84F38D5BC6c28Fbb60E356B25Ef`). The aggregator is `AccessControlledOCR2Aggregator 1.0.0`, 22,337 bytes, 10 transmitters, owner `0x73877Fe34aA2b162430CeF680FEA268B8Ec1c4F1`; latest answer `1.059031e18`, `updatedAt = 1797958094`. `secondaryHeartbeat = 86520`, `pg = [0, 0, 0, 0]` (no secondary price guard; only adaptor-level dynamic guard applies). Adaptor guard: `basePrice = 1.025668089…e18`, `minPrice = 0.985445811…e18`, `ips = 2,701,674,277/s`, `timestampStart = 1781546790`; current output ~1.05845 is inside the time-grown guard.
- **savUSD** `0x7cb9a3…`: primary `0x6789f8…` (USDC/USD), secondary `0x9f6ba235cfffdeb32cfb38e3100d5f775bb1094e` (SAVUSD/AVUSD, proxy → OCR2 `0x8ABac2dDBE08ED7CC26a5275355e8231AdBE7501`, `AccessControlledOCR2Aggregator 1.0.0`, 22,337 bytes, 10 transmitters). Latest answer `1.225829609088894715e18`, `updatedAt = 1797879333`. `secondaryHeartbeat = 86520`; secondary `pg` is dynamic (`basePrice = 1.226239457…e18`, `minPrice = 1.111355391…e18`, `ips = 2,378,234,399/s`). Adaptor guard disabled (`[0,0,0,0]`).
- **ezETH** `0xc54481…`: primary `0xce6538…` (ETH/USD), secondary `0xda0da3272575e3fed2bd61bc63db776516e808f2` (EZETH/ETH, proxy → OCR2 `0x76bA16ac937feFeCc42B837b4AD41d3622c2f29a`, `AccessControlledOCR2Aggregator 1.0.0`, 22,337 bytes, 10 transmitters). Latest answer `1.092221851018793456e18`, `updatedAt = 1797879214`. `secondaryHeartbeat = 86520`; secondary `pg` dynamic (`basePrice = 1.123640597…e18`, `minPrice = 1.026169813…e18`, `ips = 634,195,840/s`). Adaptor guard disabled.
- **syzUSD** `0xd1ca5f…`: primary `0xa0e2be…` (YZUSD/USD, proxy → OCR2 `0xd65fff29…`, answer 1.0), secondary `0x1bd7e3865bba838524bccae84a7a0ca635d65071` (SYZUSD/YZUSD, proxy → OCR2 `0x595C9D7C5140Add66dAD19F1449B9015756F0482`, `AccessControlledOCR2Aggregator 1.0.0`, 22,337 bytes, 10 transmitters). Latest answer `1.104679746185011730e18`, `updatedAt = 1797879086`. `secondaryHeartbeat = 86520`; secondary `pg` dynamic (`basePrice = 1.104371110…e18`, `minPrice = 1.021767926…e18`, `ips = 2,378,234,399/s`). Adaptor guard disabled.
- **strUSD** `0x5104ed…`: primary `0x85c4f8…` (`trUSD_FUNDAMENTAL`, Redstone, answer `1.00000000e8`) and secondary `0xb81131…` (`strUSD_FUNDAMENTAL`, Redstone, answer `1.05000610e8`) are 2,227-byte per-feed wrapper proxies with per-feed implementations `0xaE02D5bE…` / `0xf030a9ad…`; both expose `getDataFeedId()` returning ASCII-padded IDs and read the Redstone multi-feed wrapper proxy `0x22d47686b3aec9068768f84efd8ce2637a347b0a` (implementation `0xf6de0Bbe3b277A7C1d56139e4084e917AAaA74d2`, `MonadMultiFeedAdapterWithoutRoundsWithReferenceV2`). That wrapper combines main adapter `0x368eE51E47a594fe1E9908b48228748a30BC7CA4` (`MonadMultiFeedAdapterWithoutRoundsV1`) and reference adapter `0x98DC6E90D4c2f212ed9d124aD2aFBa4833268633`, with switch criteria `(maxAllowedDeviationBps = 100, maxRefBlockLag = 10s)`. Latest `getLastUpdateDetails` results are trUSD `(dataTs = 1797961180000, blockTs = 1797961182, value = 100000000)` and strUSD `(…, value = 105000610)`. The main adapter currently reverts `InvalidLastUpdateDetails` (`0x4f319ffe`) for both IDs, so the wrapper returns reference values. Both adapters have `getUniqueSignersThreshold() = 3`; the main adapter restricts updates to whitelisted updaters (`0x4ea043757f7d2e0b386b26e57633ed97863ff63d`, `0xf1ccf3b0b93e293577cea77f5d60133412cf654d`, `0xac5e0da13c3656991d221785becc5b475a94c530`, plus Gelato addresses), while the reference adapter uses signed Redstone payload extraction requiring 3 authorized signers and default block-timestamp validation. `CombinedAggregator 0x5104ed…` `secondaryHeartbeat = 86520`, dynamic `pg()` active (configured in 8-decimal scale), adaptor guard disabled; latest returned value is the reference `1.05000610e8` with `updatedAt = 1797961182`.
- **PT feeds**: all six are verified `PendlePTAggregator`s; each holds an underlying aggregator and a linear time-to-expiry discount, not a live Pendle AMM quote. `PT-USDat-14JAN2027` uses `PYUSD/USD` at `0xb368d0cf937a6843fb68f1cd0056c835b4cf3f70` (proxy → OCR2 `0x63840517…`, 8 decimals, answer `0.99983534`, `updatedAt = 1797962092`); its PT token `0xa08a69ab…` has `SY = 0x0898c334…` and expiry `1799884800`. `USDat` (`0x0bb150…`) is centralized Saturn USD with `allowlistMode = 1`; Saturn documentation states `USDat` is backed 100% by `PYUSDx` managed against PYUSD reserves, making `PYUSD/USD` a plausible backing proxy rather than a confirmed feed mismatch. No exploitable discount/time arithmetic divergence has been demonstrated.

### Static feed token assessment

- **sAUSD** `0x57b546…`: fixed answer `1.005088001012713076e18`, with `updatedAt = block.timestamp` returned by `latestRoundData()`/`getRoundData(1)` (`latestAnswer()` reverts). Token `0xd793c04b87386a6bb84ee61d98e0065fde7fda5e` is a proxy to a 22,147-byte ERC4626/rewards implementation with withdrawal/blacklist/owner roles; `convertToAssets(1e6) = 1,005,272` ($1.005272), so the feed is ~1.8 bps below token NAV. Curvance `csAUSD` supply/collateral is only ~126.1 sAUSD (~$127), with `csAUSD` mint paused, no debt, and paired `cAUSD` borrow paused. No exploitable overvaluation.
- **loAZND** `0x6ecb16…`: fixed answer `1.0e18`. Token `0x9c82eb49b51f7dc61e22ff347931ca32adc6cd90` is a 129-byte EIP-1967 proxy to an 11,730-byte ERC4626/rewards implementation with pause/upgrade roles; `convertToAssets(1e18) = 1.037531352167200542e18`, so the static feed underprices the token by ~3.75% rather than overvaluing it. Curvance collateral is only ~2,531 loAZND (~$2.5k), with `cloAZND` mint paused, no debt, and paired `cAUSD` borrow paused. No exploitable overvaluation.
- **muBOND** `0xe96447…`: fixed answer `1.05367719e18`. Token `0x336d414754967c6682b5a665c7daf6f1409e63e8` is a 2,745-byte role-gated mint/burn bond token with `PRIMARY_MARKET() = 0xe64730de04aeAf8d38925825D77D7a4c00340c89`; that primary market's proxy price feed `0x8B9670C5E4D9F1C14f1F9fe625Dd099924aD4D4f` returns `getPrice(muBOND) = (1053677187318350000, 18)` via implementation `0x2c0d0e6025101e961493c4024629a16bb8206b03`. Curvance `cmuBOND` supply is ~15,279 muBOND (~$16.1k) with ~14,325 muBOND collateral, no debt, and `cmuBOND` mint paused / paired `cAUSD` borrow paused. The static feed is not attacker-writable and the exposure is tiny.

## 5. Custom `wsrUSD` / `aguaUSDCgc` Chronicle Scribe feeds (resolved)

- `wsrUSD` feed `0x3ca7a151f4b8ca71cca9b2a13e6d2c1e268d5299`:
  - 3,893-byte toll-gated wrapper. Latest `latestRoundData()` observed answer `1.115320540015248461e18`, `updatedAt = 1797961240`, `roundId = 1`, `startedAt = 0`, `answeredInRound = 1`; `name() = WSRUSD/USDC`, `decimals() = 18`. The stored timestamp is real and close to block time, not fabricated at read.
  - Reads are `tolled[msg.sender]`-gated; arbitrary third-party callers revert with `NotTolled(address)` (`0xd957b595`), while the configured adaptor can read successfully.
  - `scribe()` / slot 5 = `0x7f48247949578a3e6eddf1159fde93ced4d5f7b3` (8,686-byte Chronicle Scribe contract matching the reviewed `Scribe.sol` v1.2.0 surface); `wat() = WSRUSD/USDC`, `bar() = 13`, `decimals() = 18`, and `feeds()` returns 24 registered feed public keys. Wrapper reads forward to `tryReadWithAge()`.
- `aguaUSDCgc` feed `0x4b1ef8cbbf9845fedb1ecc168b9ac6d475d679e4`:
  - Same 3,893-byte wrapper; latest answer `1.050183279106666667e18`, `updatedAt = 1797961180`; `name() = AGUAUSDCGC/USD`, `decimals() = 18`.
  - `scribe()` = `0xf4ac7b1deef6fb281b255355a60ee6f4f195d4ef` (8,645-byte Scribe; `wat() = AGUAUSDCGC/USD`, `bar() = 13`, 24 feeds).
- **Scribe authorization:** `poke(PokeData, SchnorrData)` and `poke_optimized_7136211` check `pokeData.age > _pokeData.age` (strictly monotonic against stored age) and `age <= block.timestamp`, then verify an aggregate Schnorr signature over `keccak256("\x19Ethereum Signed Message:\n32", keccak256(abi.encodePacked(wat, val, age)))` using exactly `bar = 13` registered signers. Stale/future age, wrong signer count, or invalid signature reverts. `lift` requires `auth` plus a valid self-signed feed-registration proof; `drop`, `setBar`, `setScribe`, `rely`/`kiss` and authority updates are auth-gated. The authority graph resolves to 7-day Timelocks/Safes or 3 EOAs; no public mutation path was found.
- **Conclusion:** no unprivileged or replayable price-write path was found for either custom feed. A successful manipulation would require compromising threshold signers or a privileged controller, or finding a Schnorr/age-validation break, none of which was observed.

## 6. Vault / strategy surfaces (resolved)

- **vUSD** `0x8d3f9f9e…`: source-verified `AccountableAsyncRedeemVault`; asset = AUSD; `strategy()` = `0x8dCE15fc6a98484C995Fc702cBfBdA14A30454af`, a 130-byte ERC-1967 proxy pointing to Sourcify-verified implementation `0x62D83E8d579EC3b5911f29e02c70f4130092EdD1` (`AccountableOpenTerm`). On-chain state: `dvnPublisher = 0`, `priceOracle = 0`, `proofSigner = 0`, `safetyModule = 0`, `loanState = 3` (ongoing), `paused = false`. `publishRate` is callable only by `dvnPublisher` (zero), `rollbackRate` is operations-admin-only, and `_sharePrice` uses time-based `_previewAccruedInterest()` plus vault `totalAssets`/`totalSupply`. No permissionless valuation-spike path found. `sharePrice()` ~1.060105493e36 precision / `convertToAssets(1e6)` ~1,060,105; `VaultAggregator` `0xda13c3…` multiplies AUSD price by this rate.
- **YZM** `0x3a2c4aae…`: source-verified `AccountableAsyncRedeemVault`; asset = USDC; `strategy()` = `0xCb9c1Fbf1b8Fcd71a70A1A6551dcaaF9f7029c19`, a 130-byte ERC-1967 proxy to Sourcify-verified implementation `0x12d64B686B67F2321BDe649DF69180Af24027906` (`AccountableOpenTermYuzuV1`). On-chain state: `priceOracle = 0`, `proofSigner = 0`, `safetyModule = 0`, `loanState = 3`, `paused = false`; this implementation does not expose `dvnPublisher()` / `publishRate()` on the selector surface. `_sharePrice` uses `_scaleFactorNet` or vault asset-share ratio; `_accrueInterest()` applies linear time-based interest and delinquency penalty. No unprivileged valuation write found. `sharePrice()` ~1.074048e36 / `convertToAssets(1e6)` ~1,074,048; `VaultAggregator` `0xae3e9d…` multiplies USDC price by this rate.
- **hyAUSD** `0xad663ac84052b52be4ed1b27ba416505e84a00bf`: source-verified exact `LendingOptimizer`; asset = AUSD; `totalAssets = 6,156,630,940,194`, `totalSupply = 5,995,209,856,058`, `convertToAssets(1e6)` ~1,026,925. `VaultAggregator` `0x0159b4…` multiplies AUSD price by this rate. `LendingOptimizer` accounting uses cached exchange rate/high-watermark; `_totalAssets` excludes direct underlying donations, and pending cToken vesting is not retroactively exploitable. Its cToken wrapper disables borrowing/flash loans of hyAUSD, and Curvance hyAUSD collateral exposure is only ~$36.7k total supply / ~$36.7k posted collateral with no hAUSD debt.
- **aguaUSDCgc** `0x2abc4225…`: source-verified `OpportunityOVault` with `cumulativeRateFactor`, `currentRate`, `apy`, `setRate`, `requestRedemption`, `deposit`, `convertToAssets`; its asset is USDC, but the oracle path is the custom Chronicle Scribe feed, not `VaultAggregator`. Accounting is rate-factor-based and unaffected by direct USDC donations; `setRate` and admin functions are role-gated (`adminWithdraw` has no timelock/cap but is `ADMIN_ROLE`-only). Cross-chain `OAppReceiver.lzReceive` verifies `_origin.sender == _getPeerOrRevert(_origin.srcEid)` before delegating to `OpportunityOVault._lzReceive`; `_handleStateSync` runs only for messages >64 bytes and is nonce-bounded. `peers(30101) = 0xa98b4a70e17e55045cde4972b95bc2e8cec22a0f`, `configuredPeers(30101) = 1`, and `lastSyncNonce(30101, 0/1/2/3) = 2/0/36/19`; no unprivileged state-sync or rate-manipulation path found.
- **AUSD** `0x00000000efe302beaa2b3e6e1b18d08d69a9012a`: source-verified `AgoraDollarErc1967Proxy`; underlying AUSD/USD OCR2 feed is `0x253c9599…`.
- **wsrUSD** `0x4809010926aec940b550d34a46a52739f996d75d`: source-verified `WsrusdOft` (LayerZero OFT wrapper); feed is the custom Chronicle Scribe path above, not a `VaultAggregator`.
- **strUSD** `0x683fb58ee77172626d5b49087ddac71ef7825d20`: source-verified `StakedTrUSDL2`; feed is the Redstone-backed `CombinedAggregator` above.

## 7. Already checked / killed hypotheses

- **AUSD/USDC static guard cap:** AUSD and USDC adaptor guards are static with `basePrice = 1.0e18`, `minPrice = 0.95e18`. Any upward feed move is clamped at $1.00 and a move below $0.95 returns a pricing error/zero; the underlying AUSD/USD and USDC/USD feeds are OCR2 push feeds, not permissionless AMMs. This blocks simple primary-leg depeg/upward manipulation on the two largest debt assets.
- **Donation-inflated share price:** no raw-balance-based share price found in `BaseCToken`, `LendingOptimizer`, `AccountableOpenTerm`/`AccountableOpenTermYuzuV1`, or `OpportunityOVault`; accounting is stored/cached, rate-factor-based, or time-based, direct token donations do not move the oracle output, and hooks/rate setters are permissioned. This clears the donation vector on all reviewed vault/strategy surfaces.
- **Chainlink OCR2 feeds are push/authorized:** all 16 top-level 9,571-byte `AggregatorProxy` feeds resolve to OCR2 aggregators (22,336/23,185 bytes, `typeAndVersion()`, `minAnswer()`, `maxAnswer()`, `getBilling()`, `getTransmitters()`, `hasAccess()`, owner `0x73877fe3…`); no permissionless price-write surface was found. This clears direct OCR2 feeds as flash-loan-manipulable sources absent key compromise.
- **Composed secondary OCR2 feeds are push/authorized:** `savUSD`, `syzUSD`, `earnAUSD`, and `ezETH` secondary legs are 9,571-byte Chainlink proxies over 22,337-byte `AccessControlledOCR2Aggregator 1.0.0` contracts with 10 transmitters and owner `0x73877fe3…`; not direct ERC4626 views. The secondary `pg` guards and adaptor-level guards were checked for bypass; no manipulable source or guard bypass was found.
- **Redstone `strUSD` legs are signature/whitelist gated:** the 2,227-byte per-feed wrappers read `MonadMultiFeedAdapterWithoutRoundsWithReferenceV2` (`0x22d476…`), which combines main adapter `0x368eE51E…` and reference adapter `0x98DC6E90…`. Both adapters require `getUniqueSignersThreshold() = 3`; main restricts updaters to a whitelist and reverts `InvalidLastUpdateDetails` for both feed IDs, so the wrapper currently returns reference values (`trUSD = 1.00000000e8`, `strUSD = 1.05000610e8`). Unprivileged `updateDataFeedsValuesPartial` calls revert (`0xe7764c9e`) and no unsigned/arbitrary write path was found.
- **Chronicle Scribe custom feeds are quorum/auth gated:** `wsrUSD` and `aguaUSDCgc` feeds are toll-gated wrappers over Scribe contracts with `bar = 13`; `poke` requires a valid aggregate Schnorr signature over `(wat, val, age)` with strictly monotonic age and rejects future ages. `lift`/`drop`/`setBar`/`setScribe`/authority updates resolve to Timelocks/Safes/EOAs with no public mutation path.
- **Static feeds are fixed-answer and not overvalued:** `sAUSD` (`1.005088…` vs `convertToAssets ≈ 1.005272`), `loAZND` (`1.0` vs `convertToAssets ≈ 1.037531`), and `muBOND` (`1.05367719`) are immutable static feeds below or matching reviewed token NAV, with tiny Curvance exposure and market pauses on mint/borrow legs. No overvaluation path was found.
- **`OpportunityOVault` cross-chain state sync is peer-authenticated:** `OAppReceiver.lzReceive` enforces `_origin.sender == _getPeerOrRevert(_origin.srcEid)` before delegating; `_handleStateSync` is nonce-bounded and only invoked for messages >64 bytes. `peers(30101) = 0xa98b4a70…`, `configuredPeers(30101) = 1`; no unprivileged sync path was found.
- **Single-adaptor fallback assumption:** all assets currently use one adaptor; there is no live second adaptor to fall back to. Staleness/error handling is therefore a fail-stop rather than a fallback path.
- **Near-stale OCR2 secondary legs:** at block `133080087` (timestamp `1797962395`), secondary feed ages were `savUSD` 83,062s, `syzUSD` 83,309s, `earnAUSD` 4,301s, and `ezETH` 83,181s against the `86,520s` heartbeat — roughly 53–58 minutes from expiry for three of the four. Near-expiry is a liveness/fail-stop boundary, not a manipulation vector; `earnAUSD` was refreshed recently (`updatedAt = 1797958094`).

## 8. Residual open items / monitoring (no confirmed candidate)

1. **Redstone reference leg freshness:** the wrapper `0x22d476…` currently reads reference `0x98DC6E90…` while main `0x368eE51E…` reverts `InvalidLastUpdateDetails`. Reference `getLastUpdateDetails` values are fresh in the latest probe (`blockTs = 1797961182`). Reference implementation `0xe94c9f9a…` is not Sourcify-verified; selectors and behavior were mapped through signature DB and on-chain calls. Monitor wrapper fallback/revert behavior if reference ages out or main recovers.
2. **Secondary OCR2 freshness boundary:** `savUSD`, `syzUSD`, and `ezETH` secondary legs were ~83.1k–83.3k seconds old against the `86,520s` heartbeat. Observe whether stale-feed revert/handling creates any liquidatable-state or oracle-error gap exploitable with positions; currently no proven gain exceeds cost.
3. **Unverified token implementations behind static feeds:** `sAUSD`, `loAZND`, and `muBOND` token implementations are not Sourcify-verified and were reviewed from bytecode/selectors. Exposures are tiny (~$127, ~$2.5k, ~$16.1k) with mint/borrow pauses and no debt; no overvaluation found.
4. **`PT-USDat-14JAN2027` backing assumption:** `PendlePTAggregator` prices USDat using `PYUSD/USD`, based on Saturn documentation that USDat is 100% backed by PYUSDx managed against PYUSD reserves. This is a plausible backing proxy, not a confirmed feed mismatch; no exploitable discount/time arithmetic divergence was demonstrated.
5. **Market-level economics:** if any new feed-write/liveness path emerges, the remaining work is to compute exact caps/LTV/pool-depth cost vs gain on the live market set before reporting. Absent such a path, no PoC is warranted.

## 9. Verification checklist (completed)

- **Custom feed authorization:** full Scribe selector/storage review completed; `poke` Schnorr quorum/age checks and `lift`/`drop`/`setBar`/`setScribe` authority graph mapped to Timelocks/Safes/EOAs; toll-gating confirmed.
- **Strategy/rate contracts:** `vUSD`/`YZM` strategy proxies resolved to verified `AccountableOpenTerm` implementations with time-based accrual and zero/disabled publisher/oracle/signer fields; `OpportunityOVault` rate-factor accounting and cross-chain peer/nonce checks verified; `LendingOptimizer` donation exclusion and paused/borrow-disabled wrapper verified.
- **Guard/staleness behavior:** live `priceGuards`, secondary `pg`, heartbeat windows, pause states, and `actionsPaused` ordering were re-probed and documented; no guard bypass or boundary attack was found.
- **Proof-of-concept gate:** Foundry (`forge`/`cast`/`anvil`/`solc`) is not installed here, so no fork test was compiled or run; no economically viable candidate exists to justify a PoC. Keep status as discovery/mechanism mapping with no confirmed finding.

## 10. Relevant local files and commands

- Repo: `/tmp/opencode/repos/curvance-contracts`
- Complete live snapshot: `/tmp/opencode/discovery/curvance_live.json`
- Human summary: `/tmp/opencode/discovery/summary.txt`
- Aggregator/feed deep probe: `/tmp/opencode/discovery/deep_probe.json`
- Feed graph/secondary metadata probe: `/tmp/opencode/discovery/feed_graph_probe.json`
- Feed bytecode fingerprints: `/tmp/opencode/discovery/feed_fingerprints.json`
- wsrUSD 3,893-byte disassembly: `/tmp/opencode/discovery/feed3892_full.asm`
- Sourcify results: `/tmp/opencode/discovery/sourcify_status.txt`, `/tmp/opencode/discovery/sourcify/`
- Redstone Sourcify sources: `/tmp/opencode/discovery/sourcify_redstone/`
- Verified vault sources: `/tmp/opencode/discovery/sources/AccountableAsyncRedeemVault.sol`, `AccountableVault.sol`, `oppovault_agua/src__OpportunityOVault.sol`
- Local Monad RPC via eRPC: `http://127.0.0.1:4000/main/evm/143` (chainId 143)
- Rules: read-only on protocol source; no mainnet transactions; every confirmed finding requires a fork PoC and economics.
