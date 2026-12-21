# Rank 1 — Frankencoin

**Chain:** Ethereum mainnet (chainId 1)  
**DefiLlama TVL snapshot:** ~$49.4M  
**Audit-priority confidence:** **High**  
**Status:** Discovery-only hypothesis. No live amplifier state has been verified yet and no fork PoC exists.

## 1. Why confidence is High

This is the highest-priority lead because the manipulation surface is visible directly in the source, not inferred from metadata:

- `UniswapAmplifier.getPrice()` reads the **live Uniswap V3 pool price directly from `slot0`**:
  `sqrtPriceX96` squared / `Q96` (see `contracts/swap/UniswapAmplifier.sol` around line 166). There is no TWAP or observation window in that price read.
- The contract's own comments in `exploitableAt()` (around lines 123–141) describe a concrete profitable attack: manipulate the Uniswap price to the upper end of the allowed range, create a narrow position, buy minted ZCHF cheaply in dollar terms, then move the price back. The comments state the amplifier becomes exploitable once the market price falls roughly 41% below the anchor (worst case; ~44% for a position minted at the anchor).
- `checkPrice(expectedPriceX96)` only checks that the **caller-supplied** expected price is within ±0.1% of the live spot `getPrice()`. It protects against sandwiching around a chosen price, but it does **not** prevent an attacker from passing the manipulated spot price after moving the pool.
- `borrowIntoPool()` mints ZCHF against `getMinimumDollars()` collateral at the deployment anchor price (`4/5` of anchor value, allowing ~1.25:1 leverage), so a mismatch between live pool price, anchor, and collateral valuation can create value extraction.

**Why it is not yet "Confirmed":**
- No live amplifier deployments, active positions, limits, expirations, or current pool price vs `exploitableAt()` have been verified.
- The described exploit may require the market price to already be below `exploitableAt()` rather than being fully forceable atomically; both cases (market-condition attack and flash-manipulated spot) must be modeled.
- No cost/profit numbers or fork PoC have been produced.

**What would raise confidence to Confirmed:** a live amplifier with material `totalBorrowed` / active positions where current state is at or near the exploitable region, and a same-transaction or capital-locked economics calculation showing profit after swap fees/slippage/flash-loan cost.  
**What would kill or downgrade it:** all live amplifiers expired, tiny limits/exposure, current price far above threshold with no atomic way to move it, or other guards that make the round-trip unprofitable.

## 2. Scope and source inventory

Local repo: `/tmp/opencode/repos/Frankencoin`

Key source files:

| File | Role |
|---|---|
| `/tmp/opencode/repos/Frankencoin/contracts/swap/UniswapAmplifier.sol` | Factory/minter for amplified Uniswap V3 positions; reads live pool price; computes `exploitableAt()`; enforces `LIMIT`/`EXPIRATION`; contains `AmplifiedPosition` |
| `/tmp/opencode/repos/Frankencoin/contracts/swap/CurveAmplifier.sol` | Factory/minter for amplified Curve TwoCrypto positions; snapshots `PRICE_ANCHOR = CURVE_POOL.price_oracle()` at deployment; checks 20% deviation |
| `/tmp/opencode/repos/Frankencoin/contracts/swap/AmplifiedCurvePosition.sol` | Curve amplified position contract |
| `/tmp/opencode/repos/Frankencoin/contracts/swap/StablecoinBridge.sol`, `StablecoinBridgeD18.sol` | Related ZCHF bridges (check if they consume any price) |
| `/tmp/opencode/repos/Frankencoin/test/Amplifier.ts` | Existing tests for the amplifier logic |
| `/tmp/opencode/repos/Frankencoin/scripts/deployAmplifierTest.ts` | Test-deployment script; **may be stale relative to current constructor** (it passes an extra expected-price argument); verify before relying on it |
| `/tmp/opencode/repos/Frankencoin/contracts/deploy/` | Deployment helpers (`L2Deployer.sol`, `L2TestMinter.sol`) |

Addresses already present in the repo script (not yet live-verified):

- ZCHF: `0xB58E61C3098d85632Df34EecfB899A1Ed80921cB`
- ZCHF-USDT 0.05% Uniswap V3 pool: `0x8e4318e2cb1ae291254b187001a59a1f8ac78cef`

These are from `scripts/deployAmplifierTest.ts`, which describes deploying a *test* amplifier on mainnet. They are useful starting points for checking the real pool and ZCHF token, but **do not assume the test script's deployed addresses are production amplifiers**.

## 3. Oracle dependency map

| Consumer | Value moved | Price variable / call | Source | Transform | Pattern |
|---|---|---|---|---|---|
| `UniswapAmplifier.getMinimumDollars(zchfAmount)` | Determines collateral required for ZCHF borrow | `PRICE_ANCHOR_X96` immutable set at deployment | Uniswap V3 `slot0` at construction | `price = sqrtPriceX96^2 / Q96`; then `anchor * zchfAmount * 4/5` | P01/P02/P07 |
| `UniswapAmplifier.getPrice()` | Used by `checkPrice()` and `exploitableAt()` math | Live Uniswap V3 `slot0()` spot price | `UNISWAP_POOL.slot0()` | token1/token0 Q96 price | P01/P02 |
| `UniswapAmplifier.exploitableAt()` | Threshold check/comparison for attack economics | `PRICE_ANCHOR_X96`, `MAX_DOLLAR_APPRECIATION_TICKS`, `getMinimumDollars(Q96)` | Immutable anchor + parameters; `pow1_0001()` | Computes reciprocal CHF/USD price threshold | P01/P02 |
| `UniswapAmplifier.checkPrice(expectedPriceX96)` | Slippage guard on mint/burn | Live spot `getPrice()` vs caller expected value | `slot0()` | Reverts if expected is outside ±0.1% of spot | P01/P02 |
| `AmplifiedPosition.mint(...)` → callback `uniswapV3MintCallback(...)` | Adds liquidity to Uniswap pool and borrows ZCHF via `borrowIntoPool()` | `getMinimumDollars`, `LIMIT`, `EXPIRATION`, tick bounds | `UniswapAmplifier` | Mints ZCHF to owner, increases `totalBorrowed` | P01/P02/P13 |
| `CurveAmplifier.borrowIntoPosition(...)` | Mints ZCHF into Curve position | `PRICE_ANCHOR` (deployment `price_oracle()`), `CURVE_POOL.price_oracle()` in `checkPrice()` | Curve pool `price_oracle()` | Requires `current` within ±20% of anchor; computes minimum collateral from anchor | P01/P03 |

Important mechanics from source already read:

- **Uniswap amplifier:**
  - `PRICE_ANCHOR_X96` is snapshotted from live `getPrice()` in the constructor; comment warns a front-runner could manipulate the pool during deployment.
  - Tick band: `MAX_DOLLAR_APPRECIATION_TICKS = 1000` (~10% stronger dollar) and `MAX_DOLLAR_DEPRECIATION_TICKS = 1500` (~14% weaker dollar), asymmetric depending on ZCHF token ordering.
  - `LIMIT` caps total borrowed ZCHF; `EXPIRATION` blocks new borrows after expiry; `getMinimumDollars` uses `4/5` of anchor value.
  - `borrowIntoPool()` is callable only by a position; `AmplifiedPosition.mint()` calls `UNISWAP_POOL.mint(...)`, which triggers `uniswapV3MintCallback`, which calls `AMP.borrowIntoPool`.
  - `AmplifiedPosition` has owner, tick range, borrowed amount, and `mint`/`burn`/`expiredPublicBurn` flows. Burning repays a proportional share of borrowed ZCHF.
- **Curve amplifier:**
  - Constructor checks `borrowingLimit != 0` and requires expiration in the future; snapshots `PRICE_ANCHOR = CURVE_POOL.price_oracle()`.
  - `checkPrice()` reverts if `price_oracle()` deviates by more than 20% from `PRICE_ANCHOR`.
  - `borrowIntoPosition()` uses the **deployment anchor** for collateral calculations, not the current oracle price.
  - `borrowIntoPosition` and `repay` are `nonReentrant`; only registered positions can call.
  - Check whether a stale/manipulated `price_oracle()` can still pass the 20% band and whether newly created positions can be minted against anchor while live Curve price differs.

## 4. Live evidence collected (snapshot 2026-12-21)

- DefiLlama metadata: protocol `Frankencoin`, category CDP, chain Ethereum, TVL ~$49.4M.
- Source verified against local clone; relevant functions/lines inspected as above.
- **No live calls were made for Frankencoin amplifiers, active positions, ZCHF minting rights, pool liquidity, or `exploitableAt()` state in the snapshot.**

## 5. Already checked / killed hypotheses

- None yet. This lead has not had live RPC verification or economic modeling.
- Do not assume the Uniswap amplifier is the only surface: `CurveAmplifier`, `StablecoinBridge`, and any other registered ZCHF minters may also consume price oracles. Scope them after the main amplifier.

## 6. Open questions / unknowns

1. **Live amplifier instances:** Which `UniswapAmplifier` and `CurveAmplifier` contracts are registered/used on Ethereum mainnet? What are their pools, ZCHF minters, `EXPIRATION`, `LIMIT`, `PRICE_ANCHOR_X96` / `PRICE_ANCHOR`, `totalBorrowed`, active positions, and `positionCreationDate`?
2. **Current state vs exploit threshold:** For each live Uniswap amplifier, what is `getPrice()` vs `exploitableAt()`? For each Curve amplifier, what is `price_oracle()` vs `PRICE_ANCHOR` and is `checkPrice()` passing?
3. **Active position exposure:** How much ZCHF is borrowed, what collateral is locked, what tick ranges are used, and who owns positions? Are positions near expiration or already expired?
4. **Atomic vs multi-block:** Can an attacker move the Uniswap pool spot enough to make `exploitableAt()` / `getMinimumDollars` mismatch profitable **in one transaction**, or does profitability require the market price to remain below the threshold over blocks? Model both.
5. **Slippage guard:** Does `checkPrice(expectedPriceX96)` block a manipulated-price mint/burn? Determine whether an attacker can pass the manipulated spot and still satisfy the range/collateral checks.
6. **Curve variant:** Is there a live `CurveAmplifier` with active borrows? Does its `price_oracle()` use an EMA that resists manipulation, and how tight is the 20% band in practice?
7. **Liquidity and flash loans:** Uniswap V3 pool depth/tick liquidity, available ZCHF/USD flash liquidity, fees, price impact of moving the pool and reversing, and whether ZCHF itself is borrowable/flash-loanable.
8. **Loss allocation:** If a position is abandoned or expired, what happens to ZCHF debt and collateral via `expiredPublicBurn`? Quantify protocol/equity loss versus attacker profit.
9. **Other minters:** Inspect `contracts/minting/` for other minters that may accept Uniswap/Curve prices or use spot-derived values.

## 7. Attack hypotheses to test (ordered)

1. **Uniswap amplifier spot-price manipulation (P01/P02):** manipulate ZCHF/USD Uniswap V3 spot, mint an amplified position at the upper/lower band, borrow ZCHF at stale anchor collateral terms, unwind pool price, and either repay cheaply or leave bad debt. Check whether `LIMIT`, existing `totalBorrowed`, and expiration allow any room.
2. **Deployment-anchor mismatch (P07/P01):** if live pool price has moved far from `PRICE_ANCHOR_X96`, check whether `getMinimumDollars` undercharges collateral relative to current market value and whether new positions can be opened profitably. Compare `exploitableAt()` to `getPrice()`.
3. **Curve amplifier oracle-band manipulation (P03/P01):** check whether `CurveAmplifier`'s `price_oracle()` can be pushed within its 20% deviation cap while still differing from the deployment anchor enough to exploit collateral terms. Assess Curve EMA window/`ma_time` and whether the pool is thin.
4. **Slippage-guard bypass via caller-supplied price (P02/P13):** check whether any entrypoint accepts `expectedPriceX96` without enforcing the ±0.1% check, or whether `expiredPublicBurn` / `burn` paths have different validation.
5. **Other consumer paths (P11/P12):** search for other ZCHF minters or bridge contracts using Uniswap/Curve spot, or fee/reward accounting tied to these price functions.

## 8. Next-session checklist

### Step A — locate live deployments
1. Inspect `/tmp/opencode/repos/Frankencoin/ignition/`, `contracts/deploy/`, `scripts/`, `README.md`, and any deployment JSON/params for mainnet addresses.
2. Search verified source/on-chain logs for `AmplifiedPositionCreated`, `Borrowed`, or amplifier deployment events. If using eRPC, query `eth_getLogs` on Ethereum with the contract `Borrowed(uint256,uint256)` / `AmplifiedPositionCreated(address)` topics, pacing calls.
3. Verify token addresses via `eth_call`: ZCHF `name()/symbol()/decimals()/totalSupply()`, pool `token0()/token1()/fee()/liquidity()/slot0()`.

### Step B — read all live amplifier state (read-only)
For each discovered `UniswapAmplifier` call:
- `UNISWAP_POOL()`, `ZCHF()`, `USD()`, `ZCHF_IS_TOKEN0()`, `ZCHF_MINTER()`
- `PRICE_ANCHOR_X96()`, `MAX_DOLLAR_APPRECIATION_TICKS()`, `MAX_DOLLAR_DEPRECIATION_TICKS()`, `MINIMUM_TICK()`, `MAXIMUM_TICK()`
- `EXPIRATION()`, `LIMIT()`, `totalBorrowed()`, `getPrice()`, `exploitableAt()`
- `getMinimumDollars(1e18)` and `checkPrice(getPrice())`
- pool `slot0()`, `liquidity()`, `fee()`, `tickSpacing()`, observe/cardinality if relevant

For each discovered `CurveAmplifier` call:
- `CURVE_POOL()`, `ZCHF()`, `PRICE_ANCHOR()`, `LIMIT()`, `totalBorrowed()`, `EXPIRATION` if exposed, `checkPrice()`, `getMinimumCollateral(1e18)`, `getMaximumMint(collateral)`
- curve pool `price_oracle()`, `price_scale()`, `coins(0/1)`, `balances(0/1)`, `ma_time`/`ma_exp_time` (if present)

For positions:
- Enumerate clones/events; call `owner()`, `tickLow()`, `tickHigh()`, `borrowed()`, `totalLiquidity()`, and inspect token balances.
- Determine active debt and which positions are profitable to attack or already expired.

### Step C — economics and feasibility
- Build a spreadsheet/model using actual pool liquidity, tick ranges, and fees to estimate the cost to move the Uniswap pool price from current `getPrice()` to the range boundary / `exploitableAt()` region and back.
- Compare against `LIMIT - totalBorrowed` and collateral required; include ZCHF mint/burn mechanics, swap fees, gas, and any need to hold/lock ZCHF until expiry.
- If the attack requires price to remain below threshold across blocks (or wait for `expiredPublicBurn`), label it multi-block / capital-locked, not flash-loan atomic.
- Check whether protocol/equity has enough value to cover any bad debt and whether that matters for attacker payout.

### Step D — PoC plan (later, Foundry unavailable now)
- Create a fork test (Ethereum fork) with real ZCHF pool and amplifier addresses.
- Simulate: flash/acquire USD -> move pool price -> open amplified position / mint -> borrow -> unwind price -> repay/settle -> assert net profit > cost.
- If no Foundry environment, write full test and mark **unverified**; do not claim confirmation.

## 9. Relevant local files and commands

- Source repo: `/tmp/opencode/repos/Frankencoin`
- Helper: `/tmp/opencode/eth.py` (RPC dict uses `ethereum` -> local eRPC port 4000; check eRPC still running)
- Typical call pattern:
  ```python
  import sys; sys.path.insert(0, "/tmp/opencode")
  from eth import call, selector, eth_call, pad_uint
  # example: call("ethereum", amplifier, "exploitableAt()")
  ```
- Local repo artifacts: `contracts/swap/UniswapAmplifier.sol`, `contracts/swap/CurveAmplifier.sol`, `contracts/swap/AmplifiedCurvePosition.sol`, `contracts/minting/`, `test/Amplifier.ts`, `scripts/deployAmplifierTest.ts`.

## 10. Evidence rules reminder

- Do not use remembered exploit names, dates, tx hashes, or historical incident pages.
- Read-only `eth_call`/`debug_traceCall` only; no mainnet transactions.
- Do not claim confirmation without a passing fork PoC.
