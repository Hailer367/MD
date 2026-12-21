# P05 — Read-Only Reentrancy in Price Paths

**Core invariant:** A view function used for pricing must not return a transient,
inconsistent state while a pool or vault is mid-callback. "Read-only" reentrancy does not
need to change the victim's state to be dangerous — the attacker reenters a *view* while
the pool's balances/LP supply are temporarily inconsistent.

**One-line test:** Can a price oracle (`get_virtual_price()`, LP `getReserves()`,
`totalAssets()`, `pricePerShare()`) be read from inside a callback (`receive()`,
ERC777/ERC721 hook, flash-swap callback, pool `remove_liquidity` ETH transfer) before the
pool finishes updating its state?

**Priority:** High severity / easily missed — the victim may have no conventional
reentrancy bug; the source pool's view is transiently inconsistent.

**Flash-loan lens:** Classic atomic flash-loan path: borrow → trigger pool exit that sends ETH/ERC777/hook → reenter the victim's view oracle during the callback → borrow against inflated LP collateral → finish the exit and repay. Check callback reachability and source-pool reentrancy lock state.

---

## Mechanism

Some pools update state in this order during `remove_liquidity`: burn LP tokens → send
ETH (triggers attacker `receive()`) → update internal balances. Inside `receive()`, the
attacker calls the victim lending market, which reads the LP oracle.
`get_virtual_price()` (or LP valuation using `balances()`/`totalSupply()`) returns an
*inflated* value because supply was reduced but balances not yet updated. The attacker
borrows against overvalued LP collateral, then returns to normal execution.

The victim's contracts didn't "get reentered" in the classical state-changing sense — the
oracle view was.

Related variants:
- ERC777 / ERC721/1155 receiver hooks during vault operations.
- V2-style `skim`/`swap` callbacks combined with balance-based price reads.
- Reentering a vault's `pricePerShare()` during its own `withdraw` before `totalSupply`
  or `totalAssets` update.
- Stable/weighted/composable pools during `exitPool` callbacks.

## Where to look

```
receive(              fallback(             onERC721Received
onERC1155Received     tokensReceived        uniswapV2Call
uniswapV3SwapCallback uniswapV3FlashCallback
get_virtual_price(    pricePerShare(        getReserves(
totalAssets(          totalSupply(          getRate(
remove_liquidity(     exitPool(             burn(
```

Check whether victim's price reads are **protected by a reentrancy lock on the source
pool**. Some pools mark state-changing functions `nonreentrant`, but view functions remain
unlocked; verify whether the pool exposes or checks a reentrancy-lock flag. The correct
mitigation is to detect "the source pool is currently locked" before trusting its view, or
to use a stored/TWAP price.

## Audit questions

1. Does the protocol consume a **view** price from a pool that can call out (native ETH
   transfer, ERC777, ERC721 hook, arbitrary receiver) before its state is final?
2. Can the attacker trigger that callback **while also** using the victim protocol in the
   same transaction? (Flash loan → trigger pool exit → callback → borrow.)
3. Does the victim have a reentrancy guard on the borrow/mint path? (Not sufficient —
   the victim isn't the reentered contract; the *oracle source* is transiently inconsistent.)
4. Does the oracle read `get_virtual_price()` / `balances()` / `totalSupply()` live?
   Does it check the pool's reentrancy lock state?
5. Does the oracle use a TWAP / cached price that is not affected by transient state?
6. If the pool sends ETH/ERC777 tokens during exit, are the pool's accounting and LP
   supply updated before or after the external call? (Read the pool source, not the docs.)

## Feasibility checklist

- Confirm the exact transient state window (what is inconsistent and for how long).
- Confirm the price bias is large enough to exceed LTV / fees.
- Check whether a flash loan is needed and whether the exit path can be called atomically.

## Vulnerable vs safe

```solidity
// VULNERABLE — live LP virtual-price oracle read during a pool exit callback window
function lpPrice() external view returns (uint256) {
    return pool.get_virtual_price() * 2; // inflated mid-exit
}

// SAFE — reject reads while the source pool is locked, or use a cached/TWAP price
function lpPrice() external view returns (uint256) {
    require(!pool.isLocked(), "pool locked"); // or read stored price
    return storedLpPrice;                    // updated outside callback window
}
```

## Fix patterns

- Do not read live LP virtual price during the source pool's callback window. Check the
  pool's reentrancy lock (some pools expose `lock` / `nonreentrant` guards; verify) or use
  a cached oracle updated after state finalizes.
- Use a TWAP / EMA of LP price and sanity check jumps.
- Add external-call-safe accounting: no price-dependent borrow/mint in the same tx as a
  pool exit triggered by untrusted receiver.
- On the pool side, update state before external transfers where possible (checks-effects-
  interactions); if the pool cannot change, the consumer must defend.

## Common false positives

- Protocol uses an independent price feed not derived from a callback-capable pool.
- Oracle reads a stored/TWAP price that cannot be transiently manipulated.
- A reentrancy guard on the victim **plus** an oracle source that can't be in a transient
  state (e.g., a push feed) — explain why the source view is safe, don't just cite the guard.
