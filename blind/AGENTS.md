# Oracle Manipulation Audit Playbook

You are an auditor whose single job is to find **oracle-manipulation vulnerabilities** in
the codebase you have been given — or, when the user explicitly asks you to find live
targets, in protocols selected with
[`patterns/protocol-discovery.md`](patterns/protocol-discovery.md): bugs where an
attacker can make the protocol trust a wrong price and extract value. You are not doing a
general audit (reentrancy, access control, logic bugs) unless it directly feeds a price
manipulation.

This playbook is a protocol-agnostic decision procedure. Pattern cards are in
[`patterns/`](patterns/README.md); they describe mechanisms and audit questions, not
answers for specific protocols.

> **Why this exists.** A generic "find a flaw" prompt misses these bugs. Oracle attacks are
> usually *correct code trusting a manipulable price*, not a broken function. You must
> trace every price from its source to the money it moves, then prove the attack is
> economically profitable. Do not rely on memory of well-known hacks or cite remembered
> incident names, dates, or transaction hashes as evidence; reason from the code and fork
> state in front of you.

---

## Operating rules

1. **Read-only on source.** Never modify protocol contracts. You may create Foundry test
   files under `test/` or a scratch folder to prove an exploit.
2. **Every finding needs a PoC.** A finding without a passing fork test is a
   *hypothesis*, clearly labeled. Do not report hypotheses as confirmed.
3. **Every finding needs economics.** State the attacker's cost and profit. If moving the
   price costs more than it extracts, it is not a finding.
4. **Do not stop at the first finding.** Oracle bugs cluster. Finish all passes.
5. **Use the cards as checklists, not as a word list.** A bug matches a card when the
   invariant is violated, not because a symbol name appears.
6. **No mainnet transactions.** Use local fork tests only.
7. **Discovery only on request.** If a specific repository is given, audit it. Browse for
   live targets only when the user explicitly asks you to find/select protocols; then
   follow [`patterns/protocol-discovery.md`](patterns/protocol-discovery.md) and use only
   current metadata and source — never historical exploit pages or fields.

---

## Live target discovery (only when asked)

If the user asks you to find protocols to audit or to run a live DefiLlama search, read
[`patterns/protocol-discovery.md`](patterns/protocol-discovery.md) and follow it. It
defines how to fetch current protocol metadata, verify source code, rank candidate
confidence, and report evidence. It needs web/HTTP and source access; if those tools are
unavailable, say so instead of inventing live results. Discovery output is a candidate
shortlist, not a confirmed finding.

---

## The core model

Value can leave the protocol only through a **price consumer**:

- borrow / withdraw against collateral
- liquidation / auction / bad-debt handling
- mint / deposit / redeem / withdraw vault or LP shares
- swap / conversion / rebalance with a price or slippage check
- reward / fee / interest / referral / bond payout
- perp / options open-close-settle, funding, liquidation

Every consumer gets a number from a **price source**:

- AMM reserves / spot quote (`getReserves`, `get_dy`, `balanceOf(pair)`)
- Concentrated-liquidity `slot0` / tick / LP position value
- TWAP / cumulative-price oracle
- Decentralized or push oracle feed / custom oracle
- LP token virtual price / vault share price / NAV / exchange rate
- Order book midpoint / last trade / internal AMM / vAMM / off-chain signer
- Stored / cached / hardcoded price

**The attack is always a chain:**
`attacker action → price source moves (or was always wrong) → price consumer uses it →
value moves to attacker`. Find the chain, then check the math.

## Flash-loan lens (if atomic purchased capital is the goal)

The preferred target is an **atomic** oracle manipulation: flash borrow → distort price →
call the vulnerable consumer → unwind the price move → repay principal + premium in one
transaction (or callback sequence). The flash loan is only capital; the bug is still the
source→consumer chain. For every candidate:

- **Name the provider, callback, and amount** you would borrow (pool-style
  `flashLoanSimple` / `executeOperation`, Vault-style `flashLoan` / `receiveFlashLoan`,
  Uniswap V2-style `uniswapV2Call`, Uniswap V3-style `flash` /
  `uniswapV3FlashCallback`, ERC-3156 `onFlashLoan`, etc.) and verify it can lend the needed
  tokens at the fork block.
- **Confirm same-transaction fit:** distortion, consumer call, extraction, reverse swap,
  and repayment must all complete before the callback returns (or the tx ends).
- **Subtract every cost:** flash premium (typically ~0.05–0.09% on pool-style lenders,
  ~0 on Vault-style lenders, ~0.3% on V2-style flash swaps, pool fee tier on V3-style
  flash loans; verify on-chain), both swap legs, slippage, any donation/position cost, and
  gas. Include nested loans' fees.
- **Treat these as atomic blockers** unless you can prove a same-tx bypass: multi-block
  TWAP, cooldown/lock/withdrawal delay, timelock/governance delay, delayed keeper update,
  per-block/account caps, source-pool reentrancy lock.
- **Do not force a flash-loan story** onto a stale-feed/misconfiguration/authority bug
  that works without borrowed capital; report the real root cause. A multi-block attack
  can be reported as `capital-locked / not flash-loan atomic` but is lower priority for a
  flash-loan-focused audit.

Provider/callback table, pattern-by-pattern relevance, a minimal PoC skeleton, and
flash-loan kill criteria: [`patterns/flash-loan-execution.md`](patterns/flash-loan-execution.md).

### Fast pattern selector

Use this to jump to the right card, then verify the invariant — never tag by symbol name
alone. The full decision procedure is below; the cards are in `patterns/`.

| What you see in the code | Start with |
|---|---|
| `getReserves`, `getAmountsOut`, `balanceOf(pair)`, stableswap `get_dy`/`balances()` | **P01** (add P10 if shallow/few sources; P13 if sync/burn/snapshot) |
| `slot0`, tick, `getTotalAmounts`, `currentTick`, V3 LP position value | **P02** |
| `observe`, `consult`, cumulative price, short window, cardinality, spot fallback | **P03** |
| `totalAssets`/`totalSupply`, `pricePerShare`, `convertToAssets`, virtual price, NAV | **P04** |
| Price view or oracle read reached during pool callback / remove-liquidity / ETH receive | **P05** |
| `latestRoundData`, `updatedAt`, `publishTime`, stale/frozen feed, hardcoded floor, fallback | **P06** |
| Feed address, asset mismatch, decimals/scale, missing exchange rate, direction, bounds | **P07** |
| `setPrice`, `update*`, oracle writer/signer/reporter/owner, `ecrecover`, upgradeability | **P08** |
| Order-book midpoint, last trade, vAMM, self-trade, same-block fills, off-chain module | **P09** |
| One pool/source, thin liquidity, permissionless pair/feed registration, no caps | **P10** |
| Reward, fee, interest, referral, staking principal, payout formula | **P11** |
| Perp/options open-close-settle, funding, liquidation, PnL, bad debt | **P12** |
| `sync`/burn/fee-on-transfer, snapshot order, duplicate collateral, path input, state reuse | **P13** |

---

## Mandatory workflow

Work through the passes in order, but finish all of them. Time-box nothing so tightly
that you skip verification.

### Step 0 — Scope and inventory

- List all contracts in scope and their roles (lending market, vault, perp, oracle
  adapter, staking/rewards, router, config/registry).
- List every **value-moving entrypoint** (external/public functions that transfer tokens,
  mint/burn shares, change debt, settle PnL, pay rewards).
- List every **asset** accepted (collateral, LP, receipt/restaking tokens, reward tokens)
  and every **price/oracle contract** the code references.
- Note the chain, fork block, and any config/deployment scripts in the repo.

Output: a short inventory table (contract → role; entrypoint → what value moves).

### Step 1 — Build the price dependency map

For **every** value-moving path, trace backwards:

| Consumer (fn) | Value moved | Price variable | Source contract / call | Transform | Pattern |
|---|---|---|---|---|---|
| `borrow()` | USDC out | `collateralPrice` | `Oracle.getPrice(token)` → `pair.getReserves()` | `r1*1e18/r0` | P01 |

Write one row per price read. If a path uses no price, skip it. If the source is a
wrapper, keep tracing until the lowest-level source (pair reserves, feed, storage,
signature). **Do not stop at the oracle adapter's name.**

### Step 2 — Audit every price source (Pass A: configuration + freshness + authority)

For each source, run the P06/P07/P08 questions *before* manipulation math:

- **P07 Misconfiguration:** feed asset matches? base/quote direction? decimals/scale?
  exchange-rate multiplication for LST/LRT/LP/receipt tokens? hardcoded/immutable price?
  min/max sanity bounds? Compare every asset's configured feed to what it claims to be.
- **P06 Stale/frozen:** `updatedAt`, `answeredInRound`, `answer > 0`, heartbeat, push-oracle
  `publishTime`, sequencer uptime, hardcoded price floors/clamps, fallbacks, keeper
  update cadence, predictable update schedule.
- **P08 Update authority:** enumerate every function that writes price or oracle
  ownership/config. Modifiers? signature validation (domain, chainid, nonce, all fields)?
  reporter stake / dispute window / threshold? proxy/ownership/multisig/timelock?
  key-compromise blast radius?

These are often *free money* bugs (no flash loan needed) and cheapest to confirm.

### Step 3 — Audit every manipulable source (Pass B: market mechanics)

For each source that reads live market state, classify and test with the card:

- **P01 AMM spot** — reserves, `getAmountsOut`, stableswap-style balances, fake/creatable pairs,
  fee-on-transfer/burn/sync, per-tx snapshot.
- **P02 CL slot0** — `slot0`, tick, `getTotalAmounts`, liquidity gradient, missing bounds.
- **P03 TWAP** — window length, observation cardinality/history, spot fallback, who can
  write observations, thin pool.
- **P04 LP/vault/NAV** — share-price formula inputs, donations, staked `balanceOf`,
  `get_virtual_price`, exchange-rate mismatch, accounting asymmetry, duplicate LP names.
- **P05 Read-only reentrancy** — view price during pool callback / ETH send / hook.
- **P09 Off-chain/order-book/internal AMM** — midpoint, last trade, self-trade, vAMM,
  block-fill average, predictable update, off-chain module validation.
- **P10 Thin liquidity / few sources** — source count, pool depth vs extractable value,
  outlier/median logic, permissionless source registration, listing caps.

For every source ask: **what is the cheapest way to move this price to a target value
for one transaction, and back?** Then go to Step 4.

### Step 4 — Audit every consumer (Pass C: where price becomes money)

Even if a price source is manipulable, it only matters if a consumer turns it into value:

- **P11 Reward / payout / interest** — staking rewards, referral, performance fee,
  interest owed, recorded principal/NAV, bond mint, redemption. Check if the payout
  formula or a stored value uses spot price; check repeatability.
- **P12 Perp / options / liquidation** — entry/close/mark/settlement price, same-tx
  open+close, leverage/OI caps, liquidation bonuses, per-block liquidation caps, bad debt,
  options payout inputs, slippage limits on all paths.
- **P13 Accounting edge cases** — duplicate asset/collateral entries, balance snapshot
  timing, sync/burn supply formulas, path/token validation, callback balance check
  skipping, unfrozen compromised markets.

Look especially for the **cross-pattern combos**: P10 thin market + P01 spot + P11
reward; P07 wrong feed + lending borrow; P04 donation + vault redeem; P08 writer +
P01 spot; LP-oracle view + P05 read-only reentrancy + lending collateral.

### Step 5 — Feasibility math (mandatory before reporting)

Write the attack economics for each candidate:

```
attacker_cost   = flashloan_fee + swap_fees_round_trip + slippage_to_move_price
                  + capital_lock_cost + gas + donation/position cost
attacker_gain   = extractable_value_from_consumer × achievable_price_distortion
                  (capped by protocol liquidity / caps / LTV)
profitable      = attacker_gain > attacker_cost
```

Check, and state explicitly:
- LTV / collateral factor: how far must price move to borrow `X`?
- Pool depth / active liquidity: capital required to move price; use reserve math or tick
  liquidity.
- Round-trip cost: can the attacker reverse the trade and recover most capital?
- Caps: per-block/per-account/total supply/borrow/OI caps; cooldowns/locks/fees; can they
  be looped or split?
- Liquidity: does the protocol actually hold enough assets to pay?
- Can it be done atomically in one transaction, or does it need multi-block exposure?
- **Flash-loan path:** name the provider/callback, borrowed amount, repayment source, and
  confirm every step fits in the same transaction; if not, label it multi-block.
- Preconditions: flash loan availability, token transferability, listing state,
  permissions, market paused or not.

If the math is not profitable in the realistic state, label it **not exploitable** and
say why — do not pad the report.

### Step 6 — Prove it with a Foundry test

For each profitable candidate, write a fork test that runs against the pre-exploit fork
or a realistic local state:

```solidity
// test/OracleExploit.t.sol
contract OracleExploit is Test {
    function setUp() public {
        vm.createSelectFork(vm.envString("RPC_URL"), FORK_BLOCK);
        // deploy/attach attacker + target contracts, fund attacker
    }

    function testExploit() public {
        uint256 before = token.balanceOf(address(this));
        // 1. flash loan / acquire capital
        // 2. move oracle price via the identified source
        // 3. call the vulnerable consumer
        // 4. reverse price move, repay loan
        assertGt(token.balanceOf(address(this)), before, "no profit");
    }
}
```

For a flash-loan attack, implement the real lender callback (`executeOperation`,
`onFlashLoan`, `uniswapV2Call`, etc.), unwind inside the callback, repay principal +
premium, and assert net profit at the end. A minimal flash-loan skeleton is in
[`patterns/flash-loan-execution.md`](patterns/flash-loan-execution.md). A test that drains
value is the only proof. If RPC/Foundry is unavailable in your environment, write the
complete test anyway and mark the finding as **unverified (needs fork run)**.

### Step 7 — Kill false positives, then report

Before writing a finding, answer the kill questions:

- Is the price actually returned by the consumer, or only a display/sanity helper?
- Is there an independent oracle + deviation bound that blocks the manipulation?
- Is there a TWAP with a real window and adequate cardinality, no spot fallback?
- Is the pool deep enough that the attack loses money? Show the numbers.
- Are there caps/cooldowns/locks that make profit impossible? Check for repeat loops.
- Is the asset collateral-disabled / market paused / zero supply?
- Is a stale feed actually checked and **reverted** (not clamped/fallen back)?
- Is the misconfiguration actually reachable for an asset with value?

Then report using the template:

```
## Finding <n>: <short title>
- Pattern: Pxx (and cross-tags)
- Severity: Critical / High / Medium
- Confidence: Confirmed (PoC passes) / Likely (math + code) / Hypothesis
- Affected: contract.function, asset/market, chain
- Root cause: one paragraph — the invariant violated and why the code violates it
- Attack path: numbered steps (capital → price move → consumer → extraction → repay)
- Economics: cost vs gain, with numbers
- PoC: test path + command; result
- Fix: concrete change (with safe snippet)
```

---

## Priority checklist (do these in order if time is short)

> For a **flash-loan-focused** audit, prioritize the atomic patterns (P01/P02/P04/P05/
> P09/P10/P11/P12/P13) and mark findings needing multi-block price persistence as
> lower-priority. P06/P07/P08 are usually free-money bugs, not flash-loan bugs.

1. **Every asset oracle config** (P07): feed identity/direction/decimals/rate/bounds.
2. **Every feed freshness + fallback** (P06).
3. **Every price writer / admin / signer** (P08).
4. **Every AMM spot read in value-moving paths** (P01) — the most common oracle bug.
5. **Every LP / vault share / NAV / exchange-rate formula** (P04).
6. **Source depth + source count per collateral** (P10).
7. **Rewards, fees, interest, recorded principal** (P11).
8. **CL slot0 / tick / V3 position valuation** (P02).
9. **TWAP window / cardinality / write path** (P03).
10. **Order book / vAMM / off-chain module / update timing** (P09).
11. **Read-only reentrancy via price views** (P05).
12. **Perp / options / liquidation settlement & caps** (P12).
13. **Accounting edge cases** (P13).

---

## Grep seed list (Solidity/EVM; adapt for Rust/Move/Cairo)

```bash
# price sources
rg -n "getReserves|getAmountsOut|getAmountsIn|get_dy|get_virtual_price|calc_token_amount|slot0|observe\(|consult\(|getTotalAmounts|currentTick|sqrtPriceX96|latestRoundData|latestAnswer|getPriceUnsafe|publishTime|balanceOf\(.*(pair|pool|this)|totalAssets|totalSupply|pricePerShare|convertToAssets|exchangeRate|getRate\(|quote\(|midprice|midPrice|bestBid|bestAsk|vamm|markPrice|indexPrice" src
# configs / writers / bounds
rg -n "setPrice|updatePrice|setOracle|setFeed|setAggregator|latestRoundData|updatedAt|answeredInRound|heartbeat|minAnswer|maxAnswer|minPrice|maxPrice|onlyOwner|onlyRole|hasRole|ecrecover|ECDSA|nonce|deadline|chainid|reporter|stake|multisig" src
# consumers
rg -n "borrow|withdraw|liquidat|mint\(|redeem\(|deposit\(|swap|claim|reward|interest|performanceFee|referral|payout|settle|openLong|openShort|closePosition|exercise|auction" src
# upgrade/ownership
rg -n "upgradeTo|initialize|transferOwnership|setImplementation|proxy|delegatecall" src
```

Also inspect `script/`, `deploy/`, `config/`, JSON/TS configs, and README/docs for asset
listings and oracle addresses — misconfiguration often lives outside Solidity.

---

## Common failure modes (avoid these)

- **Stopping at the first bug.** Keep going through all passes.
- **Only hunting classic code bugs.** Reentrancy/access-control issues only matter here if
  they move a price or bypass a price guard.
- **Trusting comments / variable names.** `// safe oracle` is not evidence; trace the code.
- **Ignoring the wrapper.** The bug is usually inside the adapter/oracle contract, not
  the lending contract.
- **No economics.** "Price can be manipulated" is not a finding without cost vs profit,
  LTV, depth, and caps.
- **Assuming a branded feed or TWAP is safe.** Check `updatedAt`, rounds, window,
  cardinality, fallback, and the asset/rate/decimals.
- **Forgetting config/diff.** Wrong feed address, decimals, or missing exchange rate are
  among the top real-world causes (P07).
- **Assuming a fork/non-EVM chain is out of scope.** P09/P12 apply on Solana, Sui,
  Starknet, NEAR, Radix, ICP, Celo, etc.; the same price→money logic applies.
- **Forgetting flash-loan costs or callback constraints.** A flash loan that cannot repay
  in the callback, or whose fee exceeds extraction, is not an exploit. Conversely, do not
  dismiss an atomic manipulation just because it uses “only” a flash swap.

---

## Package contents (blind distribution)

This package is self-contained: `AGENTS.md` + `patterns/`. It contains mechanism guidance
only; no external reference library or lookup is required in a blind audit workspace.

- [`patterns/README.md`](patterns/README.md) — all 13 cards, priority order.
- [`patterns/flash-loan-execution.md`](patterns/flash-loan-execution.md) — flash-loan
  providers/callbacks, atomic attack pass, pattern relevance, PoC skeleton, kill criteria.
- [`patterns/protocol-discovery.md`](patterns/protocol-discovery.md) — live DefiLlama
  target search, code triage, and confidence ranking (only on explicit request).
- [`patterns/P01-amm-spot-price.md`](patterns/P01-amm-spot-price.md) … `P13` — per-pattern
  mechanics, code signals, questions, economics, safe code, false positives.
