# Oracle-Manipulation Discovery Report
**Snapshot:** 2026-12-22T18:14:08Z — current DefiLlama dataset (9,323 protocols; 1,236 with oracle metadata; 83 nonstandard price-consumer candidates after filtering) plus read-only live probes across Ethereum, Arbitrum, Base, Berachain, Mantle, X Layer, Gnosis, Polygon, BSC, and Tron.

**Status:** No High-confidence candidate and **no confirmed exploitable finding**. All candidates remain discovery-stage; confidence below means "worth a full audit," not "exploitable."

**Selected target for the next full audit:** **3F** (Medium confidence).

**Excluded as previously audited:** Frankencoin, 40 Acres, Curvance, Cap, Curve LlamaLend (+ V2), HyperLend.

**Constraints observed:** Read-only source review and on-chain calls only. No transactions sent, no protocol source modified. Foundry (`forge`/`cast`/`anvil`/`solc`) is not installed in this environment, so no fork PoC was compiled or run.

---

## Ranked candidates

| Rank | Candidate | TVL / chains | Confidence | Pattern | Key evidence / blocker |
|---|---|---|---|---|---|
| 1 | **3F** | $63.4m; Ethereum, Base | **Medium** | P06/P08/P04, cross P07 | Custom Morpho oracles: manual, stale `wmGLO` feed with no staleness check; dynamic CDO `virtualPrice` oracle and unverified `wFalconX` wrapper; wJAAA/wUSCC feeds and 1:1 wrappers resolved as checked. |
| 2 | **JustLend V1 / sTRX** | $2.55b + $2.77b; Tron | **Medium** | P08/P06 | Single poster EOA controls price updates with 10% `maxSwing` and 600-block periods. Live prices near market; requires poster-key compromise/admin failure, not an attacker-manipulable source. |
| 3 | **Dolomite** | $18.6m; 6 chains, 171 markets | **Low** | P02/P04/P07/P08/P13 | Many custom/manual oracle surfaces, but active-market prices are within ~1% of reference, closing markets are supply-capped at `maxWei=1`, TWAP oracles use `observe`, and ERC4626 donation is economically negative. |
| 4 | **BiFi** | $4.71m | **Low** | P06/P08 | `oracleProxy` and `bscChainlinkOracle` read feeds without staleness checks; owner can replace feeds. Live feed configuration and active-market exposure not fully verified; small TVL. |
| 5 | **Angle** | $1.45m | **Low** | P03/P06/P07 | Pendle PT oracle uses verified Pendle PY TWAP with a 15-minute minimum and economical lower bound; Chainlink oracle checks stale periods. No spot-manipulation path found; small TVL. |
| 6 | **Sky Lending** | $4.30b; Ethereum | **Low** | Metadata triage | Chronicle plus internal fixed-ratio/fee LitePSM. No accessible manipulable price→value path identified, but not code-verified in this pass. |
| 7 | **RealT RMM V2** | $28.9m; Gnosis | **Low** | P07/P13 | RTW/REUSD feeds are fixed `1e8` aggregators, updates role-gated, all borrowing-enabled bits are `0`; Reental transfers are whitelist-gated. |
| 8 | **Resupply** | $30.9m | **Low** | P04/P10 | 22 pairs, 21 use `BasicVaultOracle`, max LTV 95%. Donating to Curve `cvcrvUSD` can raise share price, but attacker loses at least ~5% of donated capital and cannot recover donation without shares; Fraxlend `ffrxUSD` accounting-based. |
| 9 | **RNT Lend** | $20.7m | **Low** | P07/P13 | 109 reserves; only USDT0/USDC borrowing-enabled and both LTV `0`; 108 RWA reserves at 75% LTV use static $100/~$107 feeds wrapping EUR/USD; token transfers whitelist-gated. |
| 10 | **Fira** | $36.5m | **Low** | P04/P06/P07 | Fixed markets matured as of 2026-12-22. Variable markets use `FiraSolvencyOracle` comparing `exchangeRate()` to `bcIndexStored()`/`firstBCIndex` and revert on zero index; no deployed `BCLpOracle` path. |

**Screened, not ranked:** Liquid Collective, MetalX Lending, Brickken, Folks Finance Lending, xALGO, Kava Lend, Lido Lend. These had no accessible manipulable price→value path in available source/live data; several are non-EVM or metadata-only.

---

## Medium-confidence rationale

### 1. 3F — selected target

3F operates six live Morpho markets with custom collateral/oracle integrations:

| Market | Collateral | LLTV | Oracle price | Live borrow |
|---|---|---:|---:|---:|
| Ethereum wJAAA/USDC | wJAAA | 98% | 1.061752 | ~573.7k USDC |
| Ethereum wUSCC/USDC | wUSCC | 98% | 1.1844756 | ~15.0k USDC |
| Ethereum wFalconX/USDC | wFalconX | 91.5% | 1.129585 | ~34.38m USDC |
| Ethereum wmGLO/USDC | wmGLO | 91.5% | 1.01720039 | ~6.18m USDC |
| Base wFalconX/USDC | wFalconX | 91.5% | 1.011241 | ~9.9k USDC |
| Base wmGLO/USDC | wmGLO | 91.5% | 1.01720039 | ~247 USDC |

Relevant Morpho oracles:

- wJAAA oracle: `0x2e4eb0647fd1f9029499d41153a7cccb1ab5d886`
- wUSCC oracle: `0x68066d2891254f1f3285cac0bb16b65b28ee3cab`
- Ethereum wFalconX oracle: `0x52ea2c12734b5bb61e1edf52bb0f01d9206493fc`
- Ethereum wmGLO oracle: `0xc00c46f6f6abd02940eb92b7b8f094aa7bd0cfcb`
- Base wFalconX oracle: `0xd3efd95dfec364e954435ac6e71d831407eb242b`
- Base wmGLO oracle: `0xf746009d23dca165ca5ce92092b090799ff054a5`

Resolved code evidence:

- **wJAAA feed** `0x5a4beeb8854442d69267c9a0a3a17be60fdded04` returns `latestRoundData() = (1, 1061752000000000000, 0, 1797950375, 1)` and is a verified `ChronicleVAO_Centrifuge_JAAA_ChainlinkAdapter` reading a UScribe router. The wJAAA wrapper implementation `0x949a1d8bb6d79af138ccf9836af9f846180a7f9a` is verified `WrappedAsset`, a 1:1 wrapper.
- **wUSCC feed** `0xaffd8f5578e8590665de561bde9e7badb99300d9` has description `"USCC NAV"`, decimals `6`, answer `11844756`, and is an `EACAggregatorProxy` over `0x5c00518d3d423ec59d553af123be8a63b11078cf`, verified `AccessControlledOCR2Aggregator`. The wUSCC wrapper implementation `0x9cbf36b98676567577f59531ff3f9f7151fe5e10` is verified `SuperstateRestrictedWrappedAsset`, also a 1:1 wrapper with allowlist enforcement.
- **wFalconX** uses `TranchesChainlinkOracle` returning `IdleCDOEpochVariant.virtualPrice`, with the CDO currently paused. The CDO implementation is `0xbebfc61f871555f846d1f9adeffb9f9d80d13422`; the strategy implementation `0x40eeaff2421ceef815e654fdcfd0a274137cde1e` hardcodes `price() = 1e6`; raw underlying donations are skimmed and strategy-token transfers are CDO-only. However, the Ethereum wrapper `0x4614F7A56A3Eb83b2Ff9fA4B4b9575B28Fb68644` has unverified implementation `0xC59c1aA780b604199f075B08b56D2aF4f903497d`, so its 1:1 behavior and any exchange-rate surface remain unknown. Its `underlying()` resolves to the AA tranche token.
- **wmGLO** uses verified `MGloCustomAggregatorFeed`: role-gated manual `setRoundData` with a 1-hour minimum update delay. Neither the feed nor `MorphoChainlinkOracleV2` enforces a staleness check. The latest round `updatedAt` is `1795614119` (about 27 days stale at snapshot), with answer `1.01720039`, matching current DefiLlama mGLO/wmGLO value and only ~0.58% above the older Midas round `1.01137228`. At 91.5% LLTV, overvaluation would need to exceed ~9.29% to borrow more than collateral value.

**Why it is the best target:** it combines custom NAV/oracle adapters, a live stale manual feed, high-LTV Morpho markets (98% for wJAAA/wUSCC; 91.5% for wFalconX/wmGLO), and one unverified wrapper implementation. No attacker-controlled manipulation path is confirmed: the wJAAA/wUSCC wrappers are verified 1:1 and the current wmGLO price is accurate. This is a genuine full-audit candidate rather than a proven exploit.

### 2. JustLend V1 / sTRX

- The price oracle is poster-relayed. The poster is EOA `TBPtNVdgkB8QPRHAJeZok6D9pqsFdALv9w` (`0x410fa2f9124133d18da685b3d707098d9dada813e3`), with owner/operator permissions, an ~86,510 TRX balance, and a recent operation timestamp (`1797968901000`).
- `PriceOracle.setPrice` is restricted to `poster`, enforces a 10% `maxSwing`, and uses 600-block periods.
- Live prices were close to market: stablecoins around $1.0066, BTC around $45,452, `jsTRX` around $0.371.
- **Why Medium:** very large TVL and a single privileged EOA create a significant key-compromise/admin-risk blast radius, but there is no attacker-manipulable price source absent compromise.

---

## Additional evidence on lower-ranked candidates

### Dolomite

- 171 markets enumerated: Ethereum 23, Arbitrum 78, Base 1, Berachain 48, Mantle 16, X Layer 5.
- Active market prices were cross-checked against current DefiLlama prices. Largest observed discrepancies were roughly 1% (e.g., Berachain `rUSD` oracle `0.99978` vs ~`0.98957`, with an 8.7% margin premium), below effective LTV/margin constraints.
- Closing markets return `maxWei = (true, 1)` via `getMarketMaxWei`, while existing supply is above 1 wei. Verified `OperationImpl._verifyFinalState` enforces `totalSupplyWei <= maxWei`, so no new supply is possible even for closing markets. Examples: `dfsGLP`, `mGLP`, `dplvGLP`, `djUSDC`, `MIM`, `dYT-GLP-28MAR2024`.
- `TestPriceOracleForAdmin` is owner/admin-controlled, but its affected markets are closing/capped.
- `PancakeV3PriceOracleWithModifiers`, `RamsesCLPriceOracle`, and `TWAPPriceOracleV2` use `observe()`/`consult()` TWAP logic rather than `slot0` spot reads.
- ERC4626 donation on `stcUSD` is economically negative: existing supply ~43.3m and totalAssets ~47.48m, so the attacker cannot recover enough donation through collateral borrowing.
- Unverified chain-specific oracles remain: Berachain oracle `0x622c8d85f0197efd2e4730ad5d78cf39c715b49d`, custom `0x9786…` pol-rUSD oracle, and X Layer oracle `0xb5995593302979dd399f902f37063ac1805139fe`.

### BiFi

- `contracts/oracle/oracleProxy.sol` maps token IDs to Chainlink-style feeds with optional price conversion, has no staleness check, and allows the owner to replace feeds via `setOracleFeed`.
- `bscChainlinkOracle.sol` reads `latestRoundData()` directly without freshness validation.
- `tokenManager.sol` consumes `oracleProxy.getTokenPrice(handlerID)` for collateral valuation.
- No attacker-manipulable market source was identified; the concern is owner/feed configuration and missing staleness checks. Live feed wiring was not exhaustively verified.

### Angle

- `BaseOraclePTPendle` uses `PendlePYOracleLib` TWAP with `twapDuration >= 15 minutes`, takes the minimum of the TWAP price and an economical PT lower-bound price, and caps `_detectHackRatio()` at `BASE_18`.
- `OracleChainlinkMulti` uses multiple Chainlink feeds with stale-period checks.
- No obvious manipulable spot-price path found; small TVL.

### Resupply

- 22 pairs; 21 use `BasicVaultOracle` `0xa346…`; one zero-oracle dust pair; all max LTV `95000` (95%).
- Curve `cvcrvUSD` share price can be increased by direct donation, but at 95% max LTV the attacker loses at least ~5% of donated capital and cannot recover the donation without owning shares.
- Fraxlend `ffrxUSD` `totalAssets` is accounting-based.

### RNT Lend

- 109 reserves; only USDT0/USDC are borrowing-enabled, and both have LTV `0`.
- 108 Reental RWA reserves have LTV `7500` (75%). 53 use static `$100` feeds; 54 use ~`$107` feeds wrapping EUR/USD `EACAggregatorProxy`.
- Reental token transfers are whitelist-gated via `0x9904ea50…`. Most oracle/feed beacon implementations are unverified on Sourcify.

### RealT RMM V2

- Pool proxy `0xFb9b496519fCa8473fba1af0850B6B8F476BFdB3` → `PoolV2` impl `0xD9Cf63C4120dC195e2Eb9B7133F31c80807D6833`; oracle `0xb4AE809Ad7CEB7e5B579dEdD0De7c213aD5AB516`.
- RTW/REUSD feeds are fixed `1e8` aggregators, RTW `0xd3DFf217818b4F33eB38a243158FBeD2BBB029D3`, aRTW `0xf3220cd8f66aeb86fc2a82502977eab4bfd2f647`.
- Reserves: WXDAI LTV `7500`/LT `8000`; USDC `8000`/`8500`; RTW `6000`/`7000`; REUSD `0`/`0`. All borrowing-enabled bits are `0`.

### Fira

- Deployment docs and verified Sourcify sources confirm variable markets use `FiraSolvencyOracle`, comparing `FW.exchangeRate()` against `CT.bcIndexStored()` (or `firstBCIndex` post-expiry), reverting with `FWFullWipeout` when `fwIndex` is zero and supply exists.
- Deployed variable/fixed markets do not use `BCLpOracle`.
- Fixed markets matured as of 2026-12-22.

---

## Key unknowns / blockers

- **Foundry unavailable:** `forge`, `cast`, `anvil`, and `solc` are not installed; no PoC was compiled or run. Every item remains unverified by fork test.
- **Unverified contracts:** 3F wFalconX wrapper implementation `0xC59c1aA780b604199f075B08b56D2aF4f903497d`; Dolomite Berachain oracle `0x622c8d85f0197efd2e4730ad5d78cf39c715b49d`, custom `0x9786…` pol-rUSD oracle, and X Layer oracle `0xb5995593302979dd399f902f37063ac1805139fe`; several RNT implementation/beacon contracts.
- **Incomplete live configuration:** 3F wmGLO role holder, wUSCC OCR2 access-controller ownership/signers, and full wFalconX CDO epoch behavior; Angle/BiFi live feed wiring; JustLend active-market collateral factors.
- **Metadata-only candidates:** Sky Lending, Liquid Collective, MetalX, Brickken, Folks Finance, xALGO, Kava Lend were not fully code-verified.
- Public RPCs rate-limit batched calls and occasionally returned transient errors on Berachain; some Dolomite source checks are incomplete.

---

## Next-session full audit plan — 3F

1. Enumerate `MGloCustomAggregatorFeed` role holders and update cadence on Ethereum and Base. Test whether a frozen/stale wmGLO feed combined with a wmGLO NAV decline or depeg can cross the 91.5% LLTV boundary.
2. Verify the unverified wFalconX wrapper implementation and whether wrapper accounting or CDO epoch mechanics allow cheap minting, donation, exchange-rate manipulation, or withdrawal after the CDO is unpaused.
3. Inspect wUSCC OCR2 access control and NAV update signers, plus wJAAA Chronicle UScribe router/toll configuration, for feed-staleness or unauthorized-update paths at 98% LLTV.
4. Check wrapper allowlist/transfer restrictions and liquidation behavior across wJAAA, wUSCC, wFalconX, and wmGLO markets.
5. If Foundry becomes available, fork Ethereum and Base at current blocks and simulate:
   - stale/manual feed deviation on wmGLO,
   - wUSCC/wJAAA NAV feed freshness and signer/access-control changes,
   - wFalconX wrapper mint/burn and CDO epoch transitions,
   - Morpho borrow/liquidation sequences with explicit attacker cost/profit accounting.

**Important:** The discovery ranking above is not a confirmed vulnerability finding. A confirmed finding requires a passing Foundry fork PoC and explicit attacker economics.
