# Rank 3 — Curvance

**Chain:** Monad (chainId 143)  
**DefiLlama TVL snapshot:** ~$124.1M  
**Audit-priority confidence:** **Medium**  
**Status:** Discovery-only. Live markets/assets/feeds were snapshotted, and several wrapped-aggregator feeds were source-verified. No PoC and no confirmed finding.

## 1. Why confidence is Medium

**Why it made the top five:**
- Curvance is Monad's largest lending venue in the snapshot (~$124.1M TVL), so oracle mispricing has substantial value at stake.
- The live oracle stack uses a central `OracleManager` plus wrapped price aggregators. Several of those aggregators are verified source and introduce composition logic beyond a single Chainlink feed:
  - `VaultAggregator`: underlying oracle answer × ERC4626 `convertToAssets(10**vaultDecimals)`.
  - `CombinedAggregator`: primary price × secondary price, with the secondary leg optionally guarded (`pg`); the source itself warns that the primary leg cannot be guarded in isolation.
  - `PendlePTAggregator`: underlying price × a time-to-expiry linear discount, not a live Pendle market quote.
- Live exposure is concentrated in wrapped assets whose feed contracts are **not yet source-verified**:
  - `cAUSD`: ~32.65M cAUSD supply; ~34.08M underlying assets; ~32.33M debt; ~20.92M collateral.
  - `cvUSD`: ~24.75M supply/collateral.
  - `cwsrUSD`: ~19.03M supply/collateral.
  - `csavUSD`: ~10.10M supply/collateral (feed verified as `CombinedAggregator`).
  - `caguaUSDCgc`: ~8.79M supply/collateral.
  - `cearnAUSD`: ~1.23M supply/collateral (feed verified as `CombinedAggregator`).
- Verified `CombinedAggregator` docs explicitly note that a pegged primary (e.g. AUSD/USD) has no effective guard while the secondary guard must tolerate the wrapper's own exchange-rate moves. That is a concrete configuration/guard-inversion issue to check on live feeds.

**Why not Medium-High / High yet:**
- No concept of an attacker path has been verified live for the largest assets. Their feed implementations remain unverified, so we do not yet know which are Chainlink, Redstone, ERC4626 vault wrappers, combined feeds, or other custom contracts.
- Several obvious donation-style attacks on reviewed cTokens/ERC4626 vaults were already killed:
  - reviewed cToken/vault accounting uses cached exchange rates rather than raw `balanceOf`-derived share value;
  - hooks are permissioned;
  - `skim()` excludes donations.
  - This does **not** clear the unverified feed implementations or all vaults/strategies.
- The live snapshot is incomplete: markets 25–30 hit Monad rate limits (`HTTP 429`). Treat their exposure as unknown.

**What would raise confidence:** source verification of the `cAUSD`/`cvUSD`/`cwsrUSD`/`caguaUSDCgc` feeds showing a manipulable input or guard gap, combined with live borrow/collateral exposure and a cost-vs-extraction calculation.  
**What would kill/downgrade it:** those feeds resolve to ordinary fresh push feeds with correct asset/decimals/direction, or major assets are paused/immaterial for borrowing.

## 2. Scope and source inventory

Local repo: `/tmp/opencode/repos/curvance-contracts`

Key source files:

| File | Role |
|---|---|
| `contracts/oracles/adaptors/wrappedAggregators/VaultAggregator.sol` | Multiplies underlying aggregator answer by ERC4626 `convertToAssets`, validates vault `asset() == configured asset` |
| `contracts/oracles/adaptors/wrappedAggregators/CombinedAggregator.sol` | Multiplies primary and secondary aggregators; checks secondary heartbeat; optional secondary price guard |
| `contracts/oracles/adaptors/wrappedAggregators/BaseWrappedAggregator.sol` | Shared wrapper behavior: passes through round metadata, applies `getAdjustedAnswer` |
| `contracts/oracles/adaptors/wrappedAggregators/PendlePTAggregator.sol` | Prices PT using a linear time-to-expiry discount and reverts if expiry > 1 year |
| `contracts/oracles/adaptors/wrappedAggregators/PendlePTLossAwareAggregator.sol` | Loss-aware PT variant (check whether deployed for any PT) |
| `contracts/oracles/adaptors/wrappedAggregators/EarnAUSDAggregator.sol`, `SavingsDaiAggregator.sol`, `StakedFraxAggregator.sol`, `WstETHAggregator.sol` | Other wrapper types to check against unverified feed deployments |

Live/snapshot artifacts:

- `/tmp/opencode/discovery/curvance_live.json` — markets, cTokens, assets, exchange rates, paused flags, debt/collateral, adaptor list.
- `/tmp/opencode/discovery/curvance_configs.json` — per-asset configured feed, feed decimals, heartbeat.
- `/tmp/opencode/discovery/curvance_live.txt` — human-readable market dump including the 429 gaps.
- `/tmp/opencode/discovery/sourcify/feed_*.json` — verified feed sources listed below.

## 3. Live addresses and feed map

### Central contracts (from live snapshot)

- OracleManager: `0x65adf8ae8420a58278de066593e6ff1713a137c5`
- Single adaptor referenced by all observed assets: `0x42b318abfde82a43b3685eb65a5863b9367b22e1` (identity/source not yet verified).
- 31 markets (`mm 0..30`) observed; markets 25–30 did not complete due to HTTP 429.

### Material assets

Addresses and identities below use the snapshot keys. `curvance_live.json` symbol labels are cached/snapshot labels and should be re-confirmed with on-chain `symbol()`/`asset()` before relying on names; treat addresses as authoritative.

| Asset | Address | Snapshot supply | Configured feed | Feed verification |
|---|---|---:|---|---|
| cAUSD | `0x00000000efe302beaa2b3e6e1b18d08d69a9012a` | 32.65M | `0xed21588ea25adc77384d47a466f0f75eea58ebf3` | **Unverified** |
| cvUSD | `0x8d3f9f9eb2f5e8b48efbb4074440d1e2a34bc365` | 24.75M | `0xda13c308e5bd054c5cff7bc3fa67cb7f8b2dfe3c` | **Unverified** |
| cwsrUSD | `0x4809010926aec940b550d34a46a52739f996d75d` | 19.03M | `0x3ca7a151f4b8ca71cca9b2a13e6d2c1e268d5299` | **Unverified** |
| csavUSD | `0x9648db94f1e6b19e7d755585542981f97dc806c6` | 10.10M | `0x7cb9a321c30c753c3f7c6af7ae8776e5c1524999` | Verified `CombinedAggregator` |
| caguaUSDCgc | `0x2abc42250154752273a4560e875c858623f83ecc` | 8.79M | `0x4b1ef8cbbf9845fedb1ecc168b9ac6d475d679e4` | **Unverified** |
| cearnAUSD | `0x103222f020e98bba0ad9809a011fdf8e6f067496` | 1.23M | `0x4a048d2dfd6cd75a7e239393a14ce913d756f992` | Verified `CombinedAggregator` |
| cYZM | `0x3a2c4aaae6776dc1c31316de559598f2f952e2cb` | 0.145M | `0xae3e9d51f1384a86c44fa7958b61f92be23cb284` | Verified `VaultAggregator` |
| chyAUSD | `0xad663ac84052b52be4ed1b27ba416505e84a00bf` | 0.036M | `0x0159b4d597a388c4263b1f8e113b4005808132cf` | Verified `VaultAggregator` |

### Other verified feeds

| Asset/feed | Address | Type |
|---|---|---|
| csavUSD feed | `0x7cb9a321c30c753c3f7c6af7ae8776e5c1524999` | `CombinedAggregator` |
| cearnAUSD feed | `0x4a048d2dfd6cd75a7e239393a14ce913d756f992` | `CombinedAggregator` |
| cezETH feed | `0xc54481c5425f091dfbe7a8e2b264d7dcf4783cd4` | `CombinedAggregator` |
| cYZM feed | `0xae3e9d51f1384a86c44fa7958b61f92be23cb284` | `VaultAggregator` |
| chyAUSD feed | `0x0159b4d597a388c4263b1f8e113b4005808132cf` | `VaultAggregator` |
| cPT-AUSD-8OCT2026 feed | `0x3ed78ca090d4b20ac043505a880a04b0f23b6134` | `PendlePTAggregator` |
| cPT-earnAUSD-8OCT2026 feed | `0x4fc6c47e19df74fd36e910761358492e42ba3577` | `PendlePTAggregator` |

### Other material assets whose feeds remain unverified

- `cUSDC` `0x754704bc059f8c67012fed69bc8a327a5aafb603` → feed `0x6789f81a983afe7bd4c2a557c27084ab705e56ab` (7.12M supply; used as collateral/borrow across markets).
- `cWETH` `0xee8c0e9f1bffb4eb878d8f15f368a02a35481242` → feed `0xce6538287b42d833f294662edad8b3da070c6902`.
- `cWBTC` `0x0555e30da8f98308edb960aa94c0db47230d2b9c` → feed `0xbecfc1bc22c2ec1877435bad9f91bbeb9af59a0d`.
- `cWMON` `0x3bd359c1119da7da1d913d1c4d2b7c461115433a` → feed `0x432aacd32253b6683f6483fb0d3285ba0082efdb`.
- `ceBTC` `0xd691b0afed67f96cec28ab6308cbe5b2c103b7e9` → feed `0xc1d4c3331635184fa4c3c22fb92211b2ac9e0546`.
- `csyzUSD` `0x484be0540ad49f351eaa04eeb35df0f937d4e73f` → feed `0xd1ca5ffbba55d22fea4b047f70838c9ebfe6cba2`.
- `csAUSD` `0xd793c04b87386a6bb84ee61d98e0065fde7fda5e` → feed `0x57b546362e562dfccae46ab69b953ce07f4ffd8a`.
- `cmuBOND`, `cloAZND`, `csMON`, `caprMON`, `cgMON`, `cshMON` are configured with feeds or zero address; check whether zero-feed assets are usable as collateral.

## 4. Oracle dependency map

| Consumer | Value moved | Price variable / call | Source | Transform | Pattern |
|---|---|---|---|---|---|
| Curvance market borrow/liquidate | Borrow capacity, liquidation health | Asset source price via `OracleManager` / adaptor | Configured feed per asset | Underlying price adjusted by wrapper/exchange rate | P04/P06/P07/P10/P12 |
| `VaultAggregator.latestRoundData` | Wrapped asset price | `IERC4626(vault).convertToAssets(10**vaultDecimals)` | Vault share rate | `underlyingAnswer * exchangeRate / assetDecimalPrecision` | P04 |
| `CombinedAggregator.latestRoundData` | Wrapped asset price | `_assetAggregator` primary answer × secondary aggregator answer | Two push feeds | Product; secondary heartbeat checked; optional `pg` only on secondary | P03/P06/P07/P13 |
| `PendlePTAggregator.latestRoundData` | PT price | Linear time-to-expiry discount | Fixed constructor discount + expiry | `answer * (WAD - timeToExpiry * discountPerYear / year)`; 1:1 after expiry | P04/P07 |
| `ChainlinkAdaptor` / `RedstoneClassicAdaptor` | Asset price | Aggregator `latestRoundData` | Chainlink/Redstone push feed | Staleness/heartbeat checks per adaptor | P06/P07 |

## 5. Already checked / killed hypotheses

- **Donation-inflated ERC4626 exchange rate on reviewed cToken/vault contracts:** killed for the contracts reviewed. Their accounting uses cached exchange rates / stored totals rather than raw token-balance donation effects, hooks are permissioned, and `skim()` excludes donations.
- **Single feed assumption:** rejected. Verified feeds include `VaultAggregator`, `CombinedAggregator`, and `PendlePTAggregator`, so composition and guard behavior matter.
- What remains open: unverified feeds (especially cAUSD/cvUSD/cwsrUSD/caguaUSDCgc), the central adaptor `0x42b3...`, and markets 25–30.

## 6. Open questions / unknowns

1. **Unverified feed implementations:** What contracts back `0xed2158...` (cAUSD), `0xda13c3...` (cvUSD), `0x3ca7a1...` (cwsrUSD), `0x4b1ef8...` (caguaUSDCgc), and the other unverified feeds? Are they Chainlink/Redstone feeds, ERC4626 wrappers, combined feeds, or custom NAV contracts?
2. **Primary-leg guard hole:** For each verified `CombinedAggregator`, what are `underlyingAggregator()` and `secondaryAggregator()`, what is `pg` (price guard), and does the unguarded primary leg correspond to a manipulable AMM/NAV feed?
3. **Exchange-rate source:** For each `VaultAggregator`, what is `vault()`, `asset()`, and how is `convertToAssets` computed? Are there any donation/strategy revaluation paths not covered by the earlier review?
4. **Pendle PT pricing:** Are `PendlePTAggregator` or `PendlePTLossAwareAggregator` instances deployed? What are `PT()`, `asset()`, expiry, `_discountOneYear`? Does the linear discount diverge from market price enough to create borrow/liquidation discrepancies?
5. **OracleManager/adaptor behavior:** What is adaptor `0x42b3...`? Does it validate staleness, negative answers, decimals, round completeness, and price bounds? How are multiple adaptors selected? Are fallback feeds configured?
6. **Incomplete market snapshot:** Markets 25–30 and some cToken reads failed with HTTP 429. Need paced, sequential calls to complete their assets/debt/collateral and paused status.
7. **Live exposure by feed:** Which markets use cAUSD/cvUSD/cwsrUSD/caguaUSDCgc as collateral vs borrowable assets, with what collateral factors/LTVs and caps? A feed bug only matters if the asset is collateral or otherwise valued.
8. **Paused state:** Some cTokens show mixed paused flags (`[true, false, true]`). Confirm whether the relevant actions (deposit/borrow/redeem/transfer/seize) are open for the target asset/market.

## 7. Attack hypotheses to test (ordered)

1. **Unverified material feed misconfiguration (P07):** Decode/verify the cAUSD/cvUSD/cwsrUSD/caguaUSDCgc feed contracts. Check decimals, asset identity, direction, underlying/secondary aggregator, heartbeat, and whether the feed reads a manipulable value.
2. **CombinedAggregator primary-leg manipulation (P03/P13):** For verified combined feeds, identify whether primary is an unguarded feed or a manipulable pair/NAV. Attempt to move primary price within the secondary guard and observe resulting price.
3. **VaultAggregator exchange-rate manipulation (P04):** For each verified vault wrapper, inspect the vault's `convertToAssets` implementation and strategies. Look for donation, reward-streaming, or NAV-reporting paths not covered by cached cToken accounting. Test deposit/withdraw around a manipulated rate.
4. **Pendle PT discount/expiry mismatch (P04/P07):** Compare oracle price with market PT price across expiry/underlying depeg scenarios. Check whether an attacker can exploit fixed discount assumptions before expiry.
5. **OracleManager fallback/staleness (P06/P13):** Check whether stale or zero answers fall back to a backup feed and whether any fallback is manipulable or shares the same source.
6. **Oracle read during vault callbacks (P05):** If any underlying cToken/vault has callbacks or hooks that can reenter and change `convertToAssets` while Curvance reads it, test read-only reentrancy.

## 8. Next-session checklist

### Step A — verify central oracle/adaptor (read-only)
1. Call `OracleManager` `0x65adf8ae8420a58278de066593e6ff1713a137c5` to enumerate supported assets/markets and getters; inspect its verified source if available.
2. Verify adaptor `0x42b318abfde82a43b3685eb65a5863b9367b22e1`: fetch code/metadata, identify functions (`latestRoundData`, `price`, heartbeat checks, feed registry).
3. Pull `priceOracleData`-equivalent configs for each material asset and record feed address, decimals, heartbeat, staleness.

### Step B — resolve material feeds
For each unverified feed, fetch code (Monad RPC is rate-limit prone: use eRPC `http://127.0.0.1:4000/main/evm/143`, pace calls, avoid retry storms):
- cAUSD `0xed2158...`, cvUSD `0xda13c3...`, cwsrUSD `0x3ca7a1...`, caguaUSDCgc `0x4b1ef8...`
- cUSDC `0x6789f8...`, cWETH `0xce6538...`, cWBTC `0xbecfc1...`, cWMON `0x432aac...`, ceBTC `0xc1d4c3...`
For each, call `latestRoundData()`, `decimals()`, and if verified try `underlyingAggregator()`, `secondaryAggregator()`, `vault()`, `asset()`, `PT()`, `pg()`.

### Step C — finish market snapshot
- Re-read markets 25–30 (`0x27a4fc...`, `0x0247ea...`, `0x3b0853...`, `0x7c6b99...`, `0x8a8602...`, `0xe07d82...` as recorded in `curvance_live.txt`) one at a time.
- For each material asset, identify serving markets (collateral/borrow side), LTV/collateral config, caps, and paused flags.

### Step D — source review and economics
- Read `VaultAggregator`, `CombinedAggregator`, `PendlePTAggregator`, and any feed implementation discovered.
- Model cost to move the relevant input (donation amount, pool manipulation, push-feed compromise is not an oracle-manipulation bug unless permissionless) vs extractable borrow/liquidation value.
- Check caps and available liquidity before claiming a finding.

## 9. Relevant local files and commands

- Repo: `/tmp/opencode/repos/curvance-contracts`
- Live snapshot: `/tmp/opencode/discovery/curvance_live.json`, `curvance_live.txt`, `curvance_configs.json`
- Verified feed sources: `/tmp/opencode/discovery/sourcify/feed_*.json`
- Helper: `/tmp/opencode/eth.py`; Monad chainId 143 via local eRPC if running.
- Do not modify protocol source. Do not run mainnet transactions. Do not use historical exploit/benchmark archives.
