# Oracle-Manipulation Discovery Report
**Snapshot:** 2026-12-22T18:14:08Z — current DefiLlama dataset (9,323 protocols; 1,236 with oracle metadata; 83 nonstandard price-consumer candidates after filtering) plus read-only live probes across the relevant chains.

**Status:** No High-confidence candidate and **no confirmed exploitable finding**. Both remaining candidates are discovery-stage; confidence below means "worth a full audit," not "exploitable."

**Selected target for the next full audit:** **3F** (Medium confidence).

**Excluded as previously audited:** Frankencoin, 40 Acres, Curvance, Cap, Curve LlamaLend (+ V2), HyperLend.

**Note:** Low-confidence candidates were screened out and are intentionally omitted from this Rank brief.

**Constraints observed:** Read-only source review and on-chain calls only. No transactions sent, no protocol source modified. Foundry (`forge`/`cast`/`anvil`/`solc`) is not installed in this environment, so no fork PoC was compiled or run.

---

## Ranked candidates

| Rank | Candidate | TVL / chains | Confidence | Pattern | Key evidence / blocker |
|---|---|---|---|---|---|
| 1 | **3F** | $63.4m; Ethereum, Base | **Medium** | P06/P08/P04, cross P07 | Custom Morpho oracles: manual, stale `wmGLO` feed with no staleness check; dynamic CDO `virtualPrice` oracle and unverified `wFalconX` wrapper; wJAAA/wUSCC feeds and 1:1 wrappers resolved as checked. |
| 2 | **JustLend V1 / sTRX** | $2.55b + $2.77b; Tron | **Medium** | P08/P06 | Single poster EOA controls price updates with 10% `maxSwing` and 600-block periods. Live prices near market; requires poster-key compromise/admin failure, not an attacker-manipulable source. |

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

## Key unknowns / blockers

- **Foundry unavailable:** `forge`, `cast`, `anvil`, and `solc` are not installed; no PoC was compiled or run. Every item remains unverified by fork test.
- **3F unknowns:** wmGLO role holder and update cadence; wUSCC OCR2 access-controller ownership/signers; full wFalconX CDO epoch behavior and the unverified wrapper implementation `0xC59c1aA780b604199f075B08b56D2aF4f903497d`.
- **JustLend unknowns:** full active-market collateral factors and governance/multisig arrangements around the poster role.
- Public RPCs rate-limit batched calls and occasionally return transient errors.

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
