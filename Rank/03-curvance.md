# Rank 3 — Curvance

**Chain:** Monad (chainId 143)  
**DefiLlama TVL snapshot:** ~$124.1M  
**Audit-priority confidence:** **Medium**  
**Live snapshot:** block `133062455` (timestamp `1797957282`)  
**Status:** Discovery and live price-dependency mapping complete across all 31 markets and 29 assets. Core oracle adaptors and wrapped aggregators are source-verified. **No confirmed exploitable finding and no PoC yet.**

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
  - 3 static `StaticPriceAggregator`-style feeds (432 bytes): `sAUSD`, `muBOND`, `loAZND`.
  - 2 Redstone Classic proxies (2,226 bytes): `trUSD_FUNDAMENTAL`, `strUSD_FUNDAMENTAL`.
  - 2 custom 3,892-byte Maker-OSM/signed-poke-style feeds: `wsrUSD` and `aguaUSDCgc`.

**Why not Medium-High / High yet:**
- No candidate has been turned into a profitable, same-transaction attack with real pool depth, caps, and gas/premium costs.
- The two custom 3,892-byte feeds are the only top-level feeds not resolved to standard Chainlink/Redstone/wrapper code. Their source contracts (`scribe()`) are 8,685-byte allowlisted/signature-gated feed-manager contracts; an unauthenticated update or stale-state bypass has not been found, but their full write path and signature/update authorization still need to be completed.
- Donation-style attacks on reviewed cToken/vault accounting and `LendingOptimizer` paths were not found during review, but `vUSD`/`YZM` strategy contracts remain tiny unverified contracts (`strategy()` targets) and were not source-verified.
- Several composed-feed underlying OCR2 feeds were already ~21–24 hours stale at the snapshot against an `86,520s` (~24.03h) heartbeat. Near-heartbeat expiry is a monitoring target, not yet a finding.
- Market caps/LTVs and pause states limit some paths, and several large collateral assets (`wsrUSD`, `vUSD`, `savUSD`, `aguaUSDCgc`, `strUSD`) currently have zero debt in their own markets; extraction would require borrowing a different asset against them.

**What would raise confidence:** proving that the 3,892-byte `scribe`/source path can be poked or made stale permissionlessly, or that a `VaultAggregator`/`CombinedAggregator` primary or secondary input can be moved economically within its guard and that the resulting change supports profitable borrowing/liquidation.  
**What would kill/downgrade it:** all custom/scribe feeds resolve to authorized push updates with effective staleness and bounds, and vault share-price/strategy accounting has no permissionless revaluation path.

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
| `contracts/market/optimizer/LendingOptimizer.sol` | `hyAUSD` vault accounting, share price, caps, rebalance |
| `contracts/market/token/BaseCToken.sol` | cToken accounting, exchange rate, pause/cap behavior |
| `tests/oracles/OracleManager/integrations/` | Prior regression tests (pointer fail-stop, reciprocal quote cycle, reverting adaptor fallback, approval migration, Pendle loss-aware) |

Live snapshot artifacts under `/tmp/opencode/discovery/`:

- `curvance_live.json` — complete snapshot at block `133062455`: 31 market managers, 62 cTokens, 29 assets, adaptor configs, guards, raw calls.
- `summary.txt` — human-readable asset/adaptor/aggregator/vault/market dump through MM30.
- `deep_probe.json` — expanded probes for all top-level and second-level aggregators (proxy targets, descriptions, heartbeats, guards, rounds).
- `feed_fingerprints.json` — bytecode sizes and selectors for all feed/adaptor addresses.
- `feed3892_full.asm` — full disassembly of the 3,892-byte `wsrUSD` feed; structure also applies to `aguaUSDCgc`.
- `sourcify_status.txt` and `sourcify/` — Sourcify v2 results and verified sources.
- `sources/AccountableVault.sol`, `AccountableAsyncRedeemVault.sol`, `oppovault_agua/src__OpportunityOVault.sol` — verified vault sources.

Tooling note: Monad RPC calls went through a local `eRPC` cache at `http://127.0.0.1:4000/main/evm/143`; no mainnet transactions were sent.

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

Market pause states vary. Fully paused markets in the snapshot include MM4 (`aprMON`/`WMON`) and MM17 (`eBTC`/`WBTC`). Several markets have only the collateral cToken paused (e.g. MM0, MM1, MM6, MM20, MM22, MM29). The largest exposures (`wsrUSD` markets MM14/MM25, `vUSD` MM16, `savUSD` MM18/MM19, `aguaUSDCgc` MM24) are unpaused.

## 4. Feed resolution

### Top-level feed families

| Asset(s) | Feed address(es) | Family / verified implementation | Notes |
|---|---|---|---|
| AUSD, USDC, BTC (18d), BTC (8d), ETH, MON, GMON/MON, APRMON/MON, SHMON/MON, SMON/MON, EarnAUSD/AUSD, SAVUSD/AVUSD, EZETH/ETH, YZUSD/USD, SYZUSD/YZUSD, PYUSD/USD | See feed map below | Chainlink `AggregatorProxy` (9,570 bytes) → OCR2 aggregator (22,336/23,185 bytes) | Push/OCR updates; OCR2 access controls and transmitters configured; not permissionless. Owner observed `0x73877fe34aa2b162430cef680fea268b8ec1c4f1`. |
| earnAUSD, strUSD, savUSD, ezETH, syzUSD | `0x4a048d…`, `0x5104ed…`, `0x7cb9a3…`, `0xc54481…`, `0xd1ca5f…` | `CombinedAggregator` (verified) | Primary × guarded secondary; secondary heartbeat checked; only secondary has `pg` guard. |
| vUSD, YZM, hyAUSD | `0xda13c3…`, `0xae3e9d…`, `0x0159b4…` | `VaultAggregator` (verified) | Underlying × vault exchange rate. |
| PT-AUSD-8OCT2026, PT-AUSD-17DEC2026, PT-earnAUSD-8OCT2026, PT-reUSD-10DEC2026, PT-reUSD-20MAY2027, PT-USDat-14JAN2027 | `0x3ed78c…`, `0x59e456…`, `0x4fc6c4…`, `0x3e0e57…`, `0x301e90…`, `0x673b09…` | `PendlePTAggregator` (verified) | Linear time-to-expiry discount, not a Pendle market quote. |
| sAUSD, muBOND, loAZND | `0x57b546…`, `0xe96447…`, `0x6ecb16…` | Static price feed (432 bytes) | Return fixed answers with `updatedAt = block.timestamp` in calls: 1.005088001012713076, 1.05367719, 1.0. |
| wsrUSD, aguaUSDCgc | `0x3ca7a1…`, `0x4b1ef8…` | Custom 3,892-byte OSM/signed-poke-style feed | `scribe()`/slot-5 source; see §5. |
| strUSD (underlying Redstone legs) | `0x85c4f8…` (trUSD_FUNDAMENTAL), `0xb81131…` (strUSD_FUNDAMENTAL) | Redstone Classic proxies (2,226 bytes) | Wrapped by `CombinedAggregator` `0x5104ed…`; description `RedStone Price Feed for …`. |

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
| wsrUSD | `0x3ca7a151f4b8ca71cca9b2a13e6d2c1e268d5299` | Custom 3,892-byte OSM-style feed |
| aguaUSDCgc | `0x4b1ef8cbbf9845fedb1ecc168b9ac6d475d679e4` | Custom 3,892-byte OSM-style feed |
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

- **EarnAUSD** `0x4a048d…`: primary `0xed2158…` (AUSD/USD), secondary `0x666086…` (EarnAUSD/AUSD exchange rate, 9,570-byte proxy → OCR2 `0x433ebd10…`, answer ~1.058874). `secondaryHeartbeat = 86520`, `pg = [0, 0, 0, 0]` (no secondary price guard; only adaptor-level dynamic guard applies). Adaptor guard: `basePrice = 1.025668089…e18`, `minPrice = 0.985445811…e18`, `ips = 2,701,674,277/s`, `timestampStart = 1781546790`; current output ~1.05845 is inside the time-grown guard.
- **savUSD** `0x7cb9a3…`: primary `0x6789f8…` (USDC/USD), secondary `0x9f6ba2…` (SAVUSD/AVUSD, proxy → OCR2 `0x8abac2dd…`, answer ~1.2258296, updatedAt ~1797879333). `secondaryHeartbeat = 86520`; secondary `pg` is dynamic (`basePrice = 1.226239457…e18`, `minPrice = 1.111355391…e18`, `ips = 2,378,234,399/s`). Adaptor guard disabled (`[0,0,0,0]`).
- **ezETH** `0xc54481…`: primary `0xce6538…` (ETH/USD), secondary `0xda0da3…` (EZETH/ETH, proxy → OCR2 `0x76ba16ac…`, answer ~1.09222185, updatedAt ~1797879214). `secondaryHeartbeat = 86520`; secondary `pg` dynamic (`basePrice = 1.123640597…e18`, `minPrice = 1.026169813…e18`, `ips = 634,195,840/s`). Adaptor guard disabled.
- **syzUSD** `0xd1ca5f…`: primary `0xa0e2be…` (YZUSD/USD, proxy → OCR2 `0xd65fff29…`, answer 1.0), secondary `0x1bd7e3…` (SYZUSD/YZUSD, proxy → OCR2 `0x595c9d7c…`, answer ~1.1046797, updatedAt ~1797879568). `secondaryHeartbeat = 86520`; secondary `pg` dynamic (`basePrice = 1.104371110…e18`, `minPrice = 1.021767926…e18`, `ips = 2,378,234,399/s`). Adaptor guard disabled.
- **strUSD** `0x5104ed…`: primary `0x85c4f8…` (trUSD_FUNDAMENTAL, Redstone, answer 1.0e8), secondary `0xb81131…` (strUSD_FUNDAMENTAL, Redstone, answer 1.0499368e8, updatedAt 1797939582). `secondaryHeartbeat = 86520`; secondary `pg = [1790830618, 3170979198, 106000000, 100000000]` in 8-decimal scale (base 1.06, min 1.0). Adaptor guard disabled. Redstone feed update authority/trusted signers still to verify.
- **PT feeds**: all verified `PendlePTAggregator`s; each holds an underlying aggregator and a linear time-to-expiry discount. PT-USDat-14JAN2027 uses `PYUSD/USD` at `0xb368d0…` (proxy → OCR2 `0x63840517…`, 8 decimals, answer 0.99993406). The PT discount path uses no Pendle market liquidity quote, but no exploitable divergence has been demonstrated yet.

## 5. Custom `wsrUSD` / `aguaUSDCgc` 3,892-byte feeds (active lead)

- `wsrUSD` feed `0x3ca7a151f4b8ca71cca9b2a13e6d2c1e268d5299`:
  - `latestRoundData` returns `roundId = 1`, `startedAt = 0`, `answeredInRound = 1`, `updatedAt = 1797956919`, answer `1.115311637515940520e18` at snapshot (store timestamp is real and close to block timestamp, not fabricated at read).
  - Implements Maker OSM-like read API (`name()` = `WSRUSD/USDC`, `wat()`, `decimals() = 18`, `latestAnswer`, `latestRound`, plus selector `0xfebb0f7e`/`0x9954b0dc`-style `bar`/`tolled` helpers).
  - Reads are `tolled[msg.sender]`-gated. At snapshot, `tolled(address(0)) = 1`, `tolled(feed) = 1`, and the configured `ChainlinkAdaptor` `0x42b3…` was able to read successfully; arbitrary third-party callers revert with `NotTolled(address)` (`0xd957b595`).
  - Storage slot 5 / `scribe()` = `0x7f48247949578a3e6eddf1159fde93ced4d5f7b3` (8,685-byte source contract). Its `bar() = 13`, `feeds()` returns a 24-address feed list, and it exposes selectors later mapped to `lift`, `drop`, `poke`, `setScribe`, `tryRead`, `latestRoundData`, `authed`, `tolled`, `isAcceptableSchnorrSignatureNow(bytes32,...)`, and `constructPokeMessage(...)`-style helpers. Internal feed function at pc `0xe36` STATICCALLs this source with selector `0xceed3ef2` and expects `(1, answer, updatedAt)`; selector `0xceed3ef2` remains unresolved in public signature databases.
- `aguaUSDCgc` feed `0x4b1ef8cbbf9845fedb1ecc168b9ac6d475d679e4`:
  - Same 3,892-byte implementation; `latestRoundData` returns answer `1.050360033948333333e18` with `updatedAt = 1797956860`; name `AGUAUSDCGC/USD`; `wat = 0x0212b12e…`.
  - `scribe()` / slot 5 = `0xf4ac7b1deef6fb281b255355a60ee6f4f195d4ef` (same 8,685-byte source layout with 24 feeds and `bar() = 13`).
- **Key open question:** determine whether `poke`/update or `lift`/`drop`/feed-registration can be triggered without authorization (or with replayable Schnorr signatures / stale source data), and whether the source pulls a manipulable vault/rate value. The threshold/signer set, allowed callers, and current value derivation still need to be mapped.

## 6. Vault / strategy surfaces still open

- **vUSD** `0x8d3f9f9e…`: source-verified `AccountableAsyncRedeemVault`; asset = AUSD; `strategy()` = `0x8dce15fc6a98484c995fc702cbfbda14a30454af` (129-byte unverified contract); `sharePrice()` ~1.060105493e36 precision/`convertToAssets(1e6)` ~1,060,105. `VaultAggregator` `0xda13c3…` calls `convertToAssets(1e6)` and multiplies by AUSD price.
- **YZM** `0x3a2c4aae…`: source-verified `AccountableAsyncRedeemVault`; asset = USDC; `strategy()` = `0xcb9c1fbf1b8fcd71a70a1a6551dcaaf9f7029c19` (129-byte unverified contract); `sharePrice()` ~1.074048e36 / `convertToAssets(1e6)` ~1,074,048. `VaultAggregator` `0xae3e9d…` multiplies USDC price by this rate.
- **hyAUSD** `0xad663ac84052b52be4ed1b27ba416505e84a00bf`: source-verified exact `LendingOptimizer`; asset = AUSD; `totalAssets = 6,156,630,940,194`, `totalSupply = 5,995,209,856,058`, `convertToAssets(1e6)` ~1,026,925. `VaultAggregator` `0x0159b4…` multiplies AUSD price by this rate. `LendingOptimizer` accounting uses cached exchange rate/high-watermark; `skim()` exists, but donation path was not found in reviewed source.
- **aguaUSDCgc** `0x2abc4225…`: source-verified `OpportunityOVault` (51 verified functions) with `cumulativeRateFactor`, `currentRate`, `apy`, `setRate` (role-gated), `requestRedemption`, `deposit`, `convertToAssets`; its asset is USDC, but the oracle path is the custom 3,892-byte feed, not `VaultAggregator`. Verify whether `setRate`/rate-factor updates are role-only and whether `currentRate` can be moved by deposits/redemptions.
- **AUSD** `0x00000000efe302beaa2b3e6e1b18d08d69a9012a`: source-verified `AgoraDollarErc1967Proxy`; underlying AUSD/USD OCR2 feed is `0x253c9599…`.
- **wsrUSD** `0x4809010926aec940b550d34a46a52739f996d75d`: source-verified `WsrusdOft` (LayerZero OFT wrapper); feed is the custom 3,892-byte OSM path above, not a verified ERC4626 VaultAggregator.
- **strUSD** `0x683fb58ee77172626d5b49087ddac71ef7825d20`: source-verified `StakedTrUSDL2`; feed is Redstone CombinedAggregator above.

## 7. Already checked / killed hypotheses

- **AUSD/USDC static guard cap:** AUSD and USDC adaptor guards are static with `basePrice = 1.0e18`, `minPrice = 0.95e18`. Any upward feed move is clamped at $1.00 and a move below $0.95 returns a pricing error/zero; the underlying AUSD/USD and USDC/USD feeds are OCR2 push feeds, not permissionless AMMs. This reduces simple primary-leg depeg/upward manipulation on the two largest debt assets.
- **Donation-inflated ERC4626 share price on reviewed cTokens/vaults:** no raw-balance-based share price found in `BaseCToken` / `LendingOptimizer`; accounting uses cached exchange rates / stored totals; hooks are permissioned; `skim()` excludes donations. Still open for unverified 129-byte strategy contracts and `OpportunityOVault` rate logic.
- **Known Chainlink OCR2 feeds are push/authorized:** all 16 top-level 9,570-byte proxies resolve to OCR2 aggregator code (22,336/23,185 bytes, `typeAndVersion()`, `minAnswer()`, `maxAnswer()`, `getBilling()`, `getTransmitters()`, `hasAccess()`, owner `0x73877fe3…`); no permissionless price-write surface was evident. This clears the direct OCR2 feeds as flash-loan-manipulable sources absent key compromise.
- **Single-adaptor fallback assumption:** all assets currently use one adaptor; there is no live second adaptor to fall back to. Staleness/error handling is therefore a fail-stop rather than a fallback path.
- **Near-stale OCR2 legs:** at snapshot, `EarnAUSD/AUSD` (`updatedAt 1797871692`), `SAVUSD/AVUSD` (`1797879333`), `EZETH/ETH` (`1797879214`), `SYZUSD/YZUSD` (`1797879568`), and `YZUSD/USD` (`1797879568`) were ~21.6–23.8h old vs `86520s` heartbeat. This is not itself an exploit; watch for stale/error transitions and whether CombinedAggregator/adaptor behavior at the boundary can be abused.

## 8. Open leads (ordered by audit value)

1. **Custom `wsrUSD` / `aguaUSDCgc` 3,892-byte OSM feeds (P08/P06/P04):** resolve the 24-feed list and `0xceed3ef2` source function; determine signer/threshold, allowed `poke`/`lift`/`drop` callers, whether `setScribe`/`setBar`/feed registration requires governance/timelock, and whether reads can be made stale or replayed. Highest priority because `wsrUSD` alone is ~$65.6M collateral and both feeds guard large positions.
2. **`wsrUSD` source/rate derivation (P04/P07):** identify what economic value the 24-feed median/scribe reads for `WSRUSD/USDC`; verify it cannot be manipulated by wsrUSD transfers/deposits or OFT cross-chain state, and verify decimals/direction (`USDC` vs `USD`) match the asset.
3. **`vUSD` / `YZM` 129-byte strategy contracts (P04/P05):** identify implementation/ABI and check `sharePrice`/`accruedAssets` update paths, reentrancy at read time, and whether anyone can force a strategy valuation spike before a borrow/liquidation. These vaults represent ~$26.2M + ~$0.16M collateral.
4. **`savUSD` / `ezETH` / `syzUSD` / `strUSD` CombinedAggregator secondary legs (P04/P07):** verify the proxy → OCR2 secondary feeds are canonical, check decimals and `pg` edge cases (`ips` growth, static vs dynamic, min/base price validation), and confirm the guard cannot be bypassed by moving the primary leg while the secondary remains in bounds.
5. **`aguaUSDCgc` Oracle/OpportunityOVault rate path (P04/P08):** verify `setRate`/role permissions and whether `currentRate` or `cumulativeRateFactor` can be affected by `deposit`/`requestRedemption`/cross-chain OFT messages; compare feed answer with `convertToAssets`.
6. **`hyAUSD` LendingOptimizer `rebalance`/`skim`/exchange-rate interactions (P04/P13):** check whether market approvals, reallocation, or high-watermark fee updates can move `convertToAssets` within the VaultAggregator guard and create borrow capacity.
7. **Pendle PT discount vs live market price (P04/P07):** check all six PT feeds for expiry/time arithmetic and whether an attacker can exploit discount/expiry mismatch or a PT depeg; current PT exposures are small (~$2.1M total, mostly PT-USDat).
8. **Market-level guard/cap/LTV check (P12/P11):** for every feed candidate, evaluate whether collateral factors, collateral caps, debt caps, and paused flags bound extraction below attack cost. Compute final cost/gain with Monad liquidity and flash-loan fees.

## 9. Next-session checklist

### Step A — finish custom feed authorization map
- Read full disassembly of the 8,685-byte source contracts `0x7f4824…` and `0xf4ac7b…` (both share the 24-feed/bar=13 layout), enumerate selectors and storage slots (`wards`/`authed`/`tolled`/`bud`/`bar`/`feeds`/`scribe`), identify selector `0xceed3ef2`, and test eth_calls from non-allowlisted senders to each mutation function.
- Inspect `watch`/`wat`/feed list contents: identify which of the 24 feeds supply `WSRUSD/USDC` and `AGUAUSDCGC/USD`, their source types, update cadence, and whether any is manipulable or stale.
- Check whether `poke` has an unauthenticated path or whether signatures are bound to chainid/nonce/feed/round and threshold.

### Step B — strategy/rate contracts
- Resolve `strategy()` targets `0x8dce15fc…` and `0xcb9c1fbf…` (129 bytes; likely proxy/minimal runtime) via `eth_getCode` / storage / implementation slots, and check `sharePrice`/`accruedAssets` call permissioning and update mechanics.
- Inspect `OpportunityOVault` (`0x2abc42…`) role holders for `ADMIN_ROLE`, `setRate`, `cap`, and cross-chain `lzReceive`/OFT accounting; verify `cumulativeRateFactor` changes only via authorized role or organic yield.
- Check `LendingOptimizer` `hyAUSD` `exchangeRate`, `exchangeRateHighWatermark`, `accrueIfNeeded`, `rebalance`, and `skim` for manipulation paths.

### Step C — live guard/staleness + exposure simulation
- Re-probe `priceGuards` and `CombinedAggregator.pg` at current block and compute exact guarded min/max at `block.timestamp`; check whether any guard is currently near binding or whether `ips`/`basePrice` can be outrun by a rate spike.
- Monitor feed `updatedAt` vs heartbeat boundaries (`86520s` for 24h-class feeds, `3720s` for 1h-class feeds) and check OracleManager/adaptor behavior when a feed is stale or reverts (hadError, zero answer, market pause).
- Build final economics per candidate using actual Monad pool depth, available borrow liquidity by market, collateral/debt caps, LTV/liquidation thresholds, and flash-loan costs.

### Step D — proof-of-concept
- If any candidate is economically profitable, write a Foundry fork test against a pinned Monad block under `test/` (no protocol source changes) implementing the full atomic or multi-block sequence, flash loan repayment, and net-profit assertion.
- Until a passing PoC exists, keep the audit status as discovery/mechanism mapping with no confirmed finding.

## 10. Relevant local files and commands

- Repo: `/tmp/opencode/repos/curvance-contracts`
- Complete live snapshot: `/tmp/opencode/discovery/curvance_live.json`
- Human summary: `/tmp/opencode/discovery/summary.txt`
- Aggregator/feed deep probe: `/tmp/opencode/discovery/deep_probe.json`
- Feed bytecode fingerprints: `/tmp/opencode/discovery/feed_fingerprints.json`
- wsrUSD 3,892-byte disassembly: `/tmp/opencode/discovery/feed3892_full.asm`
- Sourcify results: `/tmp/opencode/discovery/sourcify_status.txt`, `/tmp/opencode/discovery/sourcify/`
- Verified vault sources: `/tmp/opencode/discovery/sources/AccountableAsyncRedeemVault.sol`, `AccountableVault.sol`, `oppovault_agua/src__OpportunityOVault.sol`
- Local Monad RPC via eRPC: `http://127.0.0.1:4000/main/evm/143` (chainId 143)
- Rules: read-only on protocol source; no mainnet transactions; every confirmed finding requires a fork PoC and economics.
