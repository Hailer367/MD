# Oracle Manipulation Audit Playbook

You are an auditor whose single job is to find **oracle-manipulation vulnerabilities** in
the codebase you have been given — or, when the user explicitly asks you to find live
targets, in protocols selected with
[`patterns/protocol-discovery.md`](patterns/protocol-discovery.md): bugs where an
attacker can make the protocol trust a wrong valuation input and extract value. Treat
"price" broadly: external quotes, AMM reserves, TWAPs, exchange rates, share/NAV prices,
indices, and any conversion factor used to turn units into value. Manipulation can
target the quoted price, the amount or share rate the price is multiplied by, or the
interaction between components. You are not doing a general audit (reentrancy, access
control, logic bugs) unless it directly feeds a valuation manipulation.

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

## Mandatory first pass — valuation surface

Do this before deep-diving any oracle adapter, wrapper bytecode, or peripheral consumer.
It sequences breadth before depth; it does not limit later exploration.

1. **Start from consumer code.** Open the actual functions that compute recognized
   collateral value, borrowing power, payout, settlement, or share value. Write the
   valuation equation directly from that code — never infer it only from oracle configs.
2. **Include every factor and unit conversion.** A valuation is generally
   `quantity_or_receipt_balance × conversion_factor_or_index × external_price_or_nav ×
   haircut/LTV`. If collateral is a receipt/share token, its balance is not automatically
   in underlying units.
3. **Treat protocol-internal conversion factors as valuation sources.** Exchange rates,
   indexes, NAVs, share prices, and protocol-minted receipt tokens are in scope just like
   external oracle feeds. Check the protocol's own receipt/share collateral, not only
   externally deployed vaults or LP tokens.
4. **Fill one row per market/asset** in the valuation-surface worksheet in Step 1,
   including live fork/deployment state, cap coverage, liquidity/manipulation cost, and
   the probe you ran.
5. **End with factors, not just contracts.** List every factor that can move, alone and
   in combination. Continue into the full pattern passes and deep dives afterward.

---

## Operating rules

1. **Read-only on source.** Never modify protocol contracts. You may create Foundry test
   files under `test/` or a scratch folder to prove an exploit.
2. **Every finding needs a proof.** A finding without a passing fork test or a rigorous
   staged/multi-block simulation is a *hypothesis*, clearly labeled. Do not report
   hypotheses as confirmed. For paths that depend on an off-chain or push oracle update,
   simulate the valuation change or state the explicit staged assumptions rather than
   discarding the path just because a single local swap cannot move the feed.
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

Every consumer gets a number from a **valuation source**. Valuation usually multiplies
several inputs:

```
recognized value = units_or_shares × exchange_rate_or_index × oracle_price
```

Each factor can be manipulated, and factors can compound. Every consumer's valuation
formula should be written out and every input traced to its source:

- AMM reserves / spot quote (`getReserves`, `get_dy`, `balanceOf(pair)`)
- Concentrated-liquidity `slot0` / tick / LP position value
- TWAP / cumulative-price oracle
- Decentralized / push / off-chain or branded oracle feed / custom oracle
- LP token virtual price / vault share price / NAV / exchange rate
- Lending receipt-token exchange rate (Compound/Aave-style) / staking or wrapped receipt
  rate
- Order book midpoint / last trade / internal AMM / vAMM / off-chain signer
- Stored / cached / hardcoded price

**The attack is always a chain across components:**
`attacker action → valuation input(s) move (or were always wrong) → share/rate
accounting and/or oracle adapter propagates it → price consumer uses it → value moves to
attacker`. Find the full chain, then check the math. Do not evaluate one component in
isolation: a move that is unprofitable on its own may become profitable when combined
with another manipulable factor, a large attacker share of a receipt token, a
cap-bypassing transfer, or a thin market.

### Fast pattern selector

Use this to jump to the right card, then verify the invariant — never tag by symbol name
alone. The full decision procedure is below; the cards are in `patterns/`.

| What you see in the code | Start with |
|---|---|
| `getReserves`, `getAmountsOut`, `balanceOf(pair)`, stableswap `get_dy`/`balances()` | **P01** (add P10 if shallow/few sources; P13 if sync/burn/snapshot) |
| `slot0`, tick, `getTotalAmounts`, `currentTick`, V3 LP position value | **P02** |
| `observe`, `consult`, cumulative price, short window, cardinality, spot fallback | **P03** |
| `totalAssets`/`totalSupply`, `pricePerShare`, `convertToAssets`, virtual price, NAV, `exchangeRateStored`, self-issued receipt collateral, receipt-token share rate | **P04** (add **P13** if caps guard only one path) |
| Price view or oracle read reached during pool callback / remove-liquidity / ETH receive | **P05** |
| `latestRoundData`, `updatedAt`, `publishTime`, stale/frozen feed, hardcoded floor, fallback | **P06** |
| Feed address, asset mismatch, decimals/scale, missing exchange rate, direction, bounds | **P07** |
| `setPrice`, `update*`, oracle writer/signer/reporter/owner, `ecrecover`, upgradeability | **P08** |
| Order-book midpoint, last trade, vAMM, self-trade, same-block fills, off-chain module | **P09** |
| One pool/source, thin liquidity, weak price formation, branded feed tracking a shallow market, no caps | **P10** |
| Reward, fee, interest, referral, staking principal, payout formula | **P11** |
| Perp/options open-close-settle, funding, liquidation, PnL, bad debt | **P12** |
| `sync`/burn/fee-on-transfer, snapshot order, duplicate collateral, path input, cap bypass, state reuse | **P13** |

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
- List every **conversion or share factor** (exchange rate, index, NAV, receipt-token
  rate, LP virtual price, staking/wrapped rate) and every path that can change it:
  mint/withdraw, underlying donation/direct transfer, interest accrual, rebase, wrapper
  conversion, secondary transfers, or admin updates.
- Inspect the **live deployed/fork state** per market and asset early — balances, total
  supply, share/exchange rates, cash/borrows/reserves, caps, LTV, oracle source, DEX
  liquidity, and state anomalies — alongside reading source. Do not defer live-state
  inspection until after a deep dive into an oracle adapter.
- Treat repository comments, audit-fix notes, and recent proposal/upgrade diffs as
  **context, not a pointer** to where the vulnerability must be.
- Note the chain, fork block, and any config/deployment scripts in the repo.

Output: a short inventory table (contract → role; entrypoint → what value moves;
asset/market → oracle/caps/live state).

### Step 1 — Build the valuation-surface worksheet (consumer-first; mandatory first pass)

Start from the **consumer code**, not from oracle registries or adapters. For every
value-moving path, open the function that computes recognized collateral value, borrow
power, payout, settlement, or share value, and write its exact equation and unit
conversions from code. Complete one row per market/asset (split rows when one asset has
multiple consumers or valuation paths):

| Market / asset | Consumer (fn) & value moved | Recognized-value equation (from code) | Receipt/share unit conversion | Conversion-factor formula & inputs | Conversion-factor mutation paths | External price/index source & formation | Live state (supply, balances, debts/reserves, rate, caps, LTV) | Cap coverage (what measured; all paths) | Liquidity / cost to move price | Max extractable | Combined factors/candidates | Probes run |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... | ... |

Rules for the worksheet:

- **Write the equation the consumer actually uses.** Do not omit a term because it lives
  inside a token contract rather than the oracle. If collateral is a receipt/share token,
  include its balance→underlying conversion explicitly.
- **Trace every factor to its lowest-level source:** raw token balance, total supply,
  debt/reserves, NAV/index formula, pair reserves, feed answer, storage, signature, or
  interest/rebase formula. **Do not stop at an oracle adapter's name or an external feed's
  brand.**
- **Treat protocol-internal conversion factors as valuation sources.** A protocol's own
  minted receipt/share/index token can be collateral; check its conversion-rate formula
  and whether raw balance donations, direct transfers, mint/burn, interest, rebases, or
  wrapper conversions change it.
- **Record live state early:** actual balances, total supply, share/exchange rate,
  cash/borrows/reserves, caps, LTV, oracle source, venue liquidity, and anomalies.
- **Record mutation paths and cap coverage for each factor:** what changes it, who can
  trigger it, which caps/limits apply, and which paths change the same quantity without
  hitting those checks.
- **Do not start deep adapter/bytecode review until this first-pass worksheet covers all
  markets/assets.** After that, continue deep exploration of every source, adapter,
  consumer, and pattern.

**Probe mutable factors before dismissing them.** For every factor whose value depends on
on-chain balances, supply, positions, caps, or external market depth, run a minimal
local-fork probe or explicit state simulation and record the observed delta. Examples:
transfer/donate underlying to a receipt/vault contract; mint/burn shares; exercise cap
paths; push a thin venue; accrue interest/change an index; update a push feed. Analytic
reading alone is not enough to reject a mutable factor.

### Step 2 — Audit every valuation source (Pass A: configuration + freshness + authority)

With the Step 1 worksheet in place, run the P06/P07/P08 questions for each source:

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

**Price formation is separate from update authority.** For every feed — including
branded, permissioned, push, or off-chain-updated oracles — ask how its answer is formed:
which venues/data sources feed it, spot vs TWAP, aggregation/median rules, and whether
the underlying asset trades in shallow markets that can be pushed across blocks. A
permissioned update path rules out direct writer takeover; it does **not** prove the
quoted price is economically expensive to move. Conversely, a static fork may not update
an off-chain/push feed during a local swap; do not treat a frozen feed as safe without
evaluating its price formation and underlying liquidity.

These are often *free money* bugs (no flash loan needed) and cheapest to confirm.

### Step 3 — Audit every manipulable source (Pass B: market mechanics)

For each source that reads live market state or formula-driven accounting, classify and
test with the card:

- **P01 AMM spot** — reserves, `getAmountsOut`, stableswap-style balances, fake/creatable pairs,
  fee-on-transfer/burn/sync, per-tx snapshot.
- **P02 CL slot0** — `slot0`, tick, `getTotalAmounts`, liquidity gradient, missing bounds.
- **P03 TWAP** — window length, observation cardinality/history, spot fallback, who can
  write observations, thin pool.
- **P04 share/NAV/exchange-rate valuation** — start with the self-issued
  receipt/collateral share quick scan; cover LP/vault shares, **lending receipt tokens**
  (Compound/Aave-style), staking/wrapped/receipt shares; share-price formula inputs,
  direct donations and unsolicited transfers, staked `balanceOf`, `get_virtual_price`,
  exchange-rate mismatch, mint-path-only caps, accounting asymmetry, duplicate share
  names. Check whether inflated shares are used as collateral or only redeemed.
- **P05 Read-only reentrancy** — view price during pool callback / ETH send / hook.
- **P09 Off-chain/order-book/internal AMM** — midpoint, last trade, self-trade, vAMM,
  block-fill average, predictable update, off-chain module validation.
- **P10 Thin liquidity / price formation / few sources** — source counts and **how each
  feed's price is formed**, pool depth vs extractable value, cost to move market price
  over one or many blocks, outlier/median logic, permissionless source registration,
  listing caps, and cap-to-liquidity mismatch. Treat branded/push feeds tracking a thin
  asset as potentially market-following rather than automatically safe.

For every source ask: **what is the cheapest way to move this valuation input to a
target value for one transaction, and for a staged/multi-block sequence?** Then go to
Step 4.

### Step 4 — Audit every consumer (Pass C: where value becomes money)

Even if a valuation source is manipulable, it only matters if a consumer turns it into
value:

- **P11 Reward / payout / interest** — staking rewards, referral, performance fee,
  interest owed, recorded principal/NAV, bond mint, redemption. Check if the payout
  formula or a stored value uses spot price; check repeatability.
- **P12 Perp / options / liquidation** — entry/close/mark/settlement price, same-tx
  open+close, leverage/OI caps, liquidation bonuses, per-block liquidation caps, bad debt,
  options payout inputs, slippage limits on all paths.
- **P13 Accounting and guard edge cases** — duplicate asset/collateral entries, balance
  snapshot timing, sync/burn supply formulas, path/token validation, callback balance
  check skipping, cap/pause/limit bypass paths, unfrozen compromised markets. For every
  cap/limit, identify what it measures and all other paths that change that quantity.

Look especially for the **cross-pattern and cross-component combos**: thin market + spot
price + reward; wrong feed + lending borrow; **lending receipt-token donation +
thin-market price feed reciprocal amplification**; mint-only supply cap + direct
underlying donation raising an exchange rate; P08 writer + P01 spot; LP-oracle view +
P05 read-only reentrancy + lending collateral. Evaluate each primitive both alone and
combined end-to-end.

### Step 5 — Feasibility math (mandatory before reporting)

Write the attack economics for each candidate using the full valuation formula:

```
recognized_value = units_or_shares × exchange_rate_or_index × price
attacker_gain    = extractable_value_from_consumer after manipulation
                   (capped by protocol liquidity / caps / LTV)
attacker_cost    = capital_acquisition_or_flash_fee + swap_fees_and_slippage
                   + donation_or_inventory_cost + capital_lock_cost + gas
                   - recoverable_collateral_or_position_value
profitable       = attacker_gain > attacker_cost
```

Evaluate donation/position value properly: donated assets may remain in collateral and
back borrowing rather than being lost, and a donation that looks unprofitable alone can
become profitable when combined with another manipulable factor. Attacker share of a
receipt-token supply can be increased by minting up to caps before donating. Do not
dismiss a sub-vector in isolation without checking the combined product.

Check, and state explicitly:
- Full valuation formula: which factor(s) move — quantity, exchange rate/index, price,
  caps/LTV — and how they multiply or add.
- LTV / collateral factor: how far must price/rate move to borrow `X`? Does a low LTV
  alone kill the path, or can it be offset by inflated amount/rate or combined price
  inflation?
- Pool depth / active liquidity: capital required to move price; use reserve math or tick
  liquidity. Compare to available borrowable assets and caps.
- Round-trip cost: can the attacker reverse the trade and recover most capital? What
  value is retained if the collateral is not redeemed?
- Caps: per-block/per-account/total supply/borrow/OI caps; cooldowns/locks/fees; check
  whether each cap only guards one path (e.g., mint/deposit) while direct transfers,
  donations, interest, rebases, or wrapper conversions bypass it.
- Liquidity: does the protocol actually hold enough assets to pay?
- Can it be done atomically in one transaction, or does it need multi-block/staged
  exposure? Both are valid; describe the actual sequence.
- **Flash-loan path (if applicable):** name the provider/callback, borrowed amount,
  repayment source, and confirm every step fits in the same transaction; if not, label
  it multi-block and analyze that shape.
- **Staged/off-chain-oracle path:** explain how the attacker builds/persists the position
  or price across blocks, and how fees/holding risk/default economics work. Do not reject
  it solely because a static fork does not update a push feed on a local swap.
- Preconditions: flash loan/capital availability, token transferability, listing state,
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

For a staged or multi-block candidate, reproduce the on-chain state transitions that fit
the fork (capital accumulation, share purchase/donation, borrow) and model the oracle
repricing explicitly if an off-chain/push update cannot occur inside one local fork
transaction. State the staged assumptions and economics clearly; do not discard the
candidate merely because a single-transaction PoC is impossible.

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
- Did you check the protocol's own receipt/share/index token as collateral and its
  conversion formula, not only external vaults or LP tokens?
- Did you combine conversion-rate/index and price factors instead of evaluating one in
  isolation?
- Did you probe mutable on-chain factors, or only read the formula?

Before rejecting any valuation-factor candidate, complete a numeric rejection record:

- attacker share/position fraction achievable under caps;
- achievable conversion-rate/index and price/NAV deltas;
- combined recognized value with all manipulable factors multiplied;
- retained or recoverable collateral/position value and borrowable liquidity;
- total acquisition, swap, donation, holding, fee, and gas cost;
- which factor combinations were evaluated and why the combined path still fails.

“Shared with holders,” “low LTV,” “no external vault use,” “no direct collateral use,”
and “unprofitable alone” are not valid rejection reasons until the protocol's own
receipt/share collateral and every relevant combination have been checked numerically.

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

## Flash-loan lens and multi-block execution lens (both first-class)

Do not assume the exploit must be a single-transaction flash loan. Evaluate both execution
shapes and follow the real economic path; neither is lower priority.

- **Atomic / flash-loan lens:** flash borrow → distort the valuation input → call the
  vulnerable consumer → unwind and repay principal + premium in one transaction or
  callback sequence. Name the provider, callback, and amount; confirm same-transaction
  fit; subtract all premiums, swap legs, slippage, donation/position cost, and gas. If a
  multi-block TWAP, cooldown/lock, timelock, delayed keeper, per-block cap, or reentrancy
  lock blocks the atomic version, treat that as an atomic blocker, not a dead finding —
  check the staged path.
- **Staged / multi-block lens:** state the sequence, how the position/price is built and
  persisted across blocks, capital/inventory/donation/holding cost, fees, slippage, gas,
  recoverable collateral value, and any intentional default/bad-debt payoff. Do not
  discard a path because a static fork cannot update an off-chain/push feed inside one
  local swap; model its price formation and underlying depth (P10, Step 5).
- Do not force a flash-loan story onto stale-feed, misconfiguration, authority,
  receipt-token donation, or capital-locked paths; report the real root cause and actual
  execution shape.

Provider/callback table, pattern-by-pattern relevance, a minimal PoC skeleton, and
flash-loan kill criteria: [`patterns/flash-loan-execution.md`](patterns/flash-loan-execution.md).

---

## Priority checklist (do these in order if time is short)

> Atomic flash-loan paths and staged/multi-block paths are both first-class. Do not
> deprioritize a finding because it needs held capital, multiple transactions, or a
> push-oracle update. P06/P07/P08 are usually free-money configuration/authority bugs,
> not flash-loan bugs.

1. **Valuation-surface worksheet for every market/asset** (Step 1), including live state
   and probes.
2. **Every share / receipt / NAV / exchange-rate formula** (P04): self-issued receipt
   collateral, donations, direct transfers, collateral valuation.
3. **Cap/limit coverage and accounting edge cases** (P13): what each cap measures and
   every path that changes the same quantity.
4. **Source depth, price formation, and source count per collateral** (P10), compared
   with caps and borrowable liquidity.
5. **Every asset oracle config** (P07): feed identity/direction/decimals/rate/bounds.
6. **Every feed freshness + fallback** (P06).
7. **Every price writer / admin / signer** (P08).
8. **Every AMM spot read in value-moving paths** (P01) — the most common oracle bug.
9. **Rewards, fees, interest, recorded principal** (P11).
10. **CL slot0 / tick / V3 position valuation** (P02).
11. **TWAP window / cardinality / write path** (P03).
12. **Order book / vAMM / off-chain module / update timing** (P09).
13. **Read-only reentrancy via price views** (P05).
14. **Perp / options / liquidation settlement & caps** (P12).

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
- **Ignoring the wrapper — or only auditing the wrapper.** Trace through adapters and
  receipt/share accounting to both the raw price-formation source and the consumer. The
  vulnerable link can be in the adapter, the share/exchange-rate accounting, or the
  composition of both.
- **Treating share/exchange-rate accounting as outside "oracle manipulation."** Any
  conversion factor multiplied into recognized value is part of the valuation chain.
- **No economics.** "Price can be manipulated" is not a finding without cost vs profit,
  LTV, depth, and caps.
- **Assuming a branded, permissioned, or TWAP feed is safe.** Check `updatedAt`, rounds,
  window, cardinality, fallback, and the asset/rate/decimals — then separately check how
  the price is formed and whether the underlying market is thin enough to push across
  blocks. A permissioned writer does not make the quoted price economically expensive to
  move.
- **Treating a static fork or one local swap as proof a push oracle is safe.** Off-chain
  and push feeds may not update inside a local fork; evaluate price formation and
  multi-block cost instead.
- **Assuming the exploit must be atomic.** Multi-block and capital-locked paths are valid;
  do not drop a candidate because it cannot fit in one flash loan.
- **Evaluating manipulable factors in isolation.** A donation that looks unprofitable
  alone, or a low LTV that looks protective, may be overcome by holding most receipt
  shares, bypassing a mint-only cap, or combining with a thin-market price move. Evaluate
  the combined valuation product.
- **Starting from oracle adapters instead of consumer valuation code.** Open the consumer's
  valuation/borrow-power function first, write its equation, and complete the Step 1
  worksheet for all markets/assets before deep-diving adapter/bytecode internals.
- **Looking only at externally deployed vaults or LP tokens for share-price/donation
  risk.** The protocol's own receipt/share/index token can be the collateral token; check
  its conversion formula and raw-balance mutation paths.
- **Reading a mutable formula without probing it.** For factors driven by on-chain
  balances, supply, positions, caps, or market depth, run a minimal fork probe or state
  simulation and record the delta before rejecting it.
- **Rejecting with labels instead of numbers.** “Shared with holders,” “no direct
  collateral use,” “low LTV,” and “unprofitable alone” are not rejection reasons until
  the combined attacker-share/rate/price/cost calculation is filled in.
- **Following audit-fix comments as if they point to the target.** Repository comments,
  audit-fix notes, and recent proposal diffs are context, not a map to the vulnerability.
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
