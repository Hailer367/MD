# P13 — Price-Consumer Accounting Edge Case

**Core invariant:** Even with a "reasonable" price, value extraction can come from the
accounting around the price: stale snapshots, balance/reserve sync ordering, duplicate
identifiers, burn/supply formulas, cap/limit checks that miss paths, unbounded loops of
operations, or missing state invalidation. Some exploits classified as "oracle
manipulation" are really accounting bugs that distort the valuation input; run this card
alongside P01–P12, not only after them.

**One-line test:** For each pricing path, check: is the balance/supply snapshot taken at
the correct moment? Are reserves synced in the right order? Can the same identifier map to
two assets/pools? Are burns/donations/fee-on-transfer reflected correctly? Does each cap
measure the quantity it claims and cover every path that changes it? Can an operation be
repeated without a state barrier?

**Priority:** Cross-cutting checklist — accounting edge cases are easy to miss and can
make an otherwise reasonable price formula exploitable; check them during the main
market/asset pass as well as at the end.

**Flash-loan lens:** A flash loan can fund sync/burn/duplicate-entry loops atomically; check repeatability, snapshot ordering, and whether the manipulation can be done without borrowed capital (many P13 bugs are free-money logic bugs).

---

## Mechanism / variants

| Variant | Signal |
|---|---|
| **Inconsistent add/remove liquidity math** | `addLiquidity` uses a constant-product/other formula, while `removeLiquidity` uses raw pool balance (or vice versa) |
| **Duplicate LP symbol/name** | protocol identifies an LP token by name/symbol; two pools can share the same name or symbol |
| **Burn-on-transfer / skim reserve change** | token burns on transfer or `skim()` changes pair balances; protocol prices off reserves |
| **Supply-changing price formula** | `price = reserve / totalSupply`; attacker burns or mints supply to move the price |
| **Cap/limit only guards one path** | supply cap checked only in `mint`/`deposit`; direct transfers, donations, interest accrual, rebases, wrapper conversions, or secondary transfers change the quantity without the check |
| **Receipt-token exchange-rate / donation inflation** | share rate uses raw `balanceOf(this)` including unsolicited transfers; donation raises collateral value without minting and bypasses a mint-only supply cap |
| **Wrong cap unit / stale exposure** | cap measures shares or deposited principal instead of total underlying exposure; check uses cached totals that omit borrows, interest, or donations |
| **Inconsistent share/underlying snapshot** | collateral uses stored exchange rate while mint/redeem uses accrued `exchangeRateCurrent`; donation/interest timing mismatch |
| **Repeated collateral entries** | array of collateral assets allows duplicates → same token counted twice |
| **Sync before processing transfer** | token `sync()` called before balance update; attacker manipulates reserves |
| **Reserve balance calculation flaw** | DEX uses cached vs actual balance incorrectly |
| **No freeze / state carryover** | a later exploit reuses stolen collateral because the protocol didn't freeze the market or revoke permissions |
| **Callback disables balance checks** | swap path skips invariant check after callback or arbitrary token |
| **Unvalidated route/path + fake token** | user-supplied path or fake token `transferFrom` bypasses price check |
| **Unclear / multi-factor mechanism** | root cause not obvious from one formula; trace balance and price flows manually |

Other related accounting traps worth checking:
- Fee-on-transfer / rebasing tokens and `balanceOf` accounting.
- First-depositor share inflation (see P04).
- Rounding/dust inflation, decimals truncation.
- Duplicate entries in asset lists / route arrays / signature signers.
- Uninitialized state, `selfdestruct` force-send ETH, ERC777 hooks.

## Where to look

```
sync(               skim(               balanceOf(pair)
getReserves(        totalSupply(        burn(
_collateral         assets[]            tokens[]
path[]              swapPath            poolId / symbol / name
addLiquidity(       removeLiquidity(    calcTokenAmount
price               valueOf             convert(
supplyCap           borrowCap           cap / limit
exchangeRateStored  exchangeRateCurrent getCash(
underlying.balanceOf(address(this))
```

Look for loops/arrays of user-controlled pointers or asset identifiers, balance
comparisons after external calls, and any accounting that assumes "one identifier = one
asset".

## Audit questions

1. **Balance snapshot timing:** is the price/balance read before or after state updates
   and external calls? Can an attacker reorder (`sync` before/after transfer)?
2. **Identifier uniqueness:** are assets/pools keyed by address, or by symbol/name/
   arbitrary id that can collide or repeat?
3. **Array duplicates:** can the same asset appear twice in collateral/route/source
   arrays? Does the code dedupe or forbid duplicates?
4. **Supply manipulation:** does price depend on `totalSupply`; can attacker burn/mint
   supply cheaply to move it?
5. **Fee-on-transfer / burn tokens:** does the protocol measure received amounts vs
   nominal amounts? Does the token alter pool reserves mid-operation?
6. **Callback / arbitrary call:** does the code skip post-callback invariant checks or
   allow caller-supplied tokens/paths verified only by address existence?
7. **Repeatability / state barriers:** can an attack be looped without cooldown? Was state
   properly invalidated/frozen after an incident or on market isolation?
8. **Initialization / upgrade state:** uninitialized implementation, default values, or
   config left from a previous market.
9. **Caps and limits (mandatory):** For every cap/pause/limit, write down (a) the quantity
   and unit it measures (shares, underlying, notional, per-account, per-block), (b) every
   entrypoint that enforces it, and (c) every other path that changes that quantity.
   Check direct transfers, unsolicited transfers/donations, interest accrual, rebasing,
   wrapper conversions, secondary-market share transfers, and admin config updates. Can a
   mint-only supply cap be bypassed by direct transfer/donation? Does the cap bound total
   exposure or only newly minted shares? Can it be split across accounts/blocks?
10. **Receipt-token exchange-rate / donation:** Does the exchange rate use raw
    `underlying.balanceOf(this)` including unsolicited transfers? Does a donation raise
    collateral value without minting and bypass the supply cap? Does collateral valuation
    use `shares × exchangeRate × price`, and can the exchange rate and price both be
    pushed? Is stored vs current exchange rate handled consistently?
11. **Cap-to-exposure mismatch:** Is the cap sized in shares while exposure/value grows via
    underlying appreciation, donation, or price moves? Does a pause freeze all
    value-moving paths, or only one?
12. **Multi-step / state reuse:** Can an operation that changes a capped quantity be
    sequenced across transactions/blocks to evade checks, or can stale cached state be
    reused across operations?

## Feasibility checklist

- Most of these are atomic and repeatable; profit is often computed from a simple
  balance/accounting delta. Check whether a flash loan provides any needed capital.
- For cap-bypass and donation/exchange-rate variants, also evaluate staged/multi-block
  accumulation: can the attacker acquire most receipt shares first, donate to raise the
  rate, retain the donated value as collateral, or combine it with thin-market price
  amplification (P04 + P10)? A collateral factor below `1` alone does not kill it.
- For duplicate-array bugs, check whether the inflated entry passes the same checks as the
  first (often no extra cost beyond gas).
- For burn/sync, verify token behavior in the target chain / fork (fee, burn address,
  blacklist).

## Vulnerable vs safe

```solidity
// VULNERABLE — loops collateral array with no duplicate check
function collateralValue(address user) external view returns (uint256 v) {
    for (uint i = 0; i < userCollateral[user].length; i++) {
        v += price(userCollateral[user][i]) * amounts[user][i];
    }
}

// SAFE — enforce uniqueness / keyed mapping; validate token addresses via registry
require(!isCollateral[user][asset], "duplicate");
```

```solidity
// VULNERABLE — price uses pair balance synced before transfer processing
pair.sync();
uint256 p = reserve1 * 1e18 / reserve0;

// SAFE — read prices from a source not affected by transient balance manipulation;
// sync/process in the correct order per token semantics
```

```solidity
// VULNERABLE — cap checked only on mint; exchange rate counts raw balance incl. donations
require(totalSupply + mintTokens <= supplyCap, "cap");
uint256 rate = (underlying.balanceOf(address(this)) + totalBorrows - reserves) * 1e18
    / totalSupply; // direct underlying.transfer(market, amount) raises rate and bypasses cap

// SAFE — cap total underlying exposure on every path; ignore or account for unsolicited
// transfers explicitly; bound share-rate jumps and revalidate collateral value
```

## Fix patterns

- Key assets/pools by address in mappings; reject duplicates in arrays.
- Use internal accounting (not raw `balanceOf` / reserves) for share and collateral
  valuation; snapshot balances before/after according to EIP-20 transfer semantics.
- For every cap/limit, enforce the invariant on **total exposure** across all paths, not
  just one entrypoint. Choose units carefully (underlying vs shares vs notional) and
  include direct transfers, donations, interest, rebases, and conversions in the check.
- Exclude unsolicited transfers from share-rate accounting or account for them explicitly;
  add bounds/circuit breakers on exchange-rate jumps and collateral revaluation.
- Validate route/path tokens against a registry; verify `transferFrom` return and actual
  received amount; reject fee-on-transfer or unsupported tokens.
- Add reentrancy/state-ordering guards around sync/swap; ensure post-call invariants.
- Freeze/isolate compromised markets; revoke approvals/permissions; add circuit breakers.
- Test with weird tokens: fee-on-transfer, rebasing, burn, ERC777, duplicate arrays.

## Common false positives

- Duplicate arrays rejected by `require` / mapping check.
- Accounting uses internal totals with reentrancy guards and safe token assumptions
  documented/enforced.
- Mint-only cap exists, but a separate global total-exposure invariant covers donations,
  direct transfers, interest, and rebases, and unsolicited transfers do not raise the
  share rate/collateral value — verify all paths before clearing it.
- Issue affects only view/UX values, not value-moving paths.
