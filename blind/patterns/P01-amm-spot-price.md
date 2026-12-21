# P01 — AMM Spot Reserve Price

**Core invariant:** A value that moves money must not depend on an AMM's instantaneous
reserve ratio or spot quote that an attacker can change inside the same transaction.

**One-line test:** Does any borrow, mint, redeem, reward, swap, liquidation, or share
valuation read `getReserves()`, `balanceOf(pool)`, `getAmountsOut()`, a stableswap
`balances()`/`get_dy()`, or a pair ratio as the *sole* price source with no resistant
oracle?

**Priority:** Highest. Live DEX reserves are the dominant manipulable price source; audit
every spot read in a value-moving path first.

**Flash-loan lens:** Most atomic flash-loan oracle attacks are P01-style spot moves. Check
pool depth vs. extractable value, round-trip fees, and whether `sync`/burn helpers let you
skip the reverse leg. See [`flash-loan-execution.md`](flash-loan-execution.md).

---

## Mechanism

1. Attacker flash-borrows a large amount of token A (or already holds it).
2. Swaps A for B in the pool the protocol uses as its oracle, skewing reserves so the
   reported price of B (or of the LP token) spikes / crashes.
3. While the price is skewed, the protocol values collateral, LP tokens, shares, or rewards
   at the false price. The attacker borrows against inflated collateral, mints too many
   shares, or claims oversized rewards.
4. Attacker reverses the swap (usually getting most of the flash liquidity back), repays
   the loan, and keeps the extracted value.

The trade is only profitable if **extracted value > flash-loan fee + swap fees + slippage
+ gas**. Nearly every one of these attacks is a flash loan because the attacker never
needs the capital for more than one transaction.

## Variants

| Variant | What to look for |
|---|---|
| V2-style pair reserves | `pair.getReserves()`, `getAmountsOut`, `balanceOf(pair)` ratio; verify which pair the oracle trusts |
| Stable-swap / virtual-price pool imbalance | `balances()`, `get_dy()`, `get_virtual_price()`, `calc_token_amount`; check manipulable LP/virtual-price formulas |
| Weighted / metapool quote | pool `quote`, `getAmountOut`, metapool rates; check pool identity and rate source |
| Single pair / fake pair | protocol accepts any pair, or a newly created pair with attacker-controlled liquidity |
| Index / multi-asset pool pricing | component weights derived from live balances |
| Deposit / withdraw / rebalance triggers swap | protocol swaps at pool spot price and can be sandwiched or price-manipulated |
| Fee-on-transfer / burn / sync reserve distortion | `sync()`, `skim()`, burn-to-pair changes reserves or balance-based pricing |
| Per-tx price snapshot | price read once before a swap, used after the pool has moved |
| Bonding curve / internal reserve formula | price = reserve / supply or another reserve-derived curve |

## Where to look

Search for these symbols and read every one in context:

```
getReserves(        getAmountsOut(      getAmountsIn(
get_dy(             get_virtual_price(  calc_token_amount(
balanceOf(          totalSupply(        quote(
slot0(              consult(            observe(
latestAnswer(       latestRoundData(    pricePerShare(
price               oracle              spot
sync(               skim(               burn(
```

Also inspect **price adapter / oracle contracts** deployed by the protocol: many
protocols hide the spot read in an `Oracle.sol` / `PriceFeed.sol` / `getPrice()` wrapper
that calls a DEX pair. Trace every wrapper down to its lowest-level source.

## Audit questions

1. **What is the exact price formula?** Write it in math (`P = reserveA / reserveB`,
   `P = totalAssets / totalSupply`, etc.).
2. **Which pool feeds it, and how deep is that pool?** Compare pool liquidity with the
   protocol's TVL / borrowable assets. If moving the price 2× costs less than the
   protocol's extractable value, it is a candidate.
3. **Can the attacker create or choose the pool/pair?** Check factory validation,
   token ordering, `pairFor`/`create2` address derivation, and whether any pair is accepted.
4. **Is the price read live in the same transaction?** Is there a TWAP / previous-block
   snapshot / independent oracle? (If yes, switch to P03 / P04.)
5. **Is there a deviation bound against a second source?** A hardened feed check with a max
   deviation, or a max price impact / max slippage parameter, can kill the attack.
6. **Are the pool balances manipulable without a swap?** Direct token transfer,
   `sync()`, burn-on-transfer, rebasing tokens, or `balanceOf(pool)` reads (see P04/P13).
7. **Can the attack be repeated?** Does a per-block cap, cooldown, or market pause stop it?
8. **What is the profit?** LTV × inflated collateral − cost to move the pool − fees − gas.

## Feasibility checklist

```
profit = min(extractable_value, protocol_liquidity)
         - cost_to_move_price
         - flashloan_fee
         - swap_fees_round_trip
         - slippage_loss
         - gas
```

- To double a constant-product price, you must push reserve ratio to ~4:1
  (buy ~half the pool's base token). Estimate the trade size from pool reserves.
- If the oracle price is only used with a 60–80% LTV, the attacker needs to move price
  by roughly `1/LTV` to profit.
- Check whether the protocol caps the borrow/mint/reward per block or per account. A cap
  can reduce but rarely eliminates profit (attackers can loop or split accounts).

## Vulnerable vs safe

```solidity
// VULNERABLE — live spot from reserves, single source
function price(address token) external view returns (uint256) {
    (uint112 r0, uint112 r1,) = pair.getReserves(); // attacker moves this in one tx
    return uint256(r1) * 1e18 / uint256(r0);
}

// SAFE — independent oracle + deviation guard; never trust one pool alone
function price(address token) external view returns (uint256) {
    uint256 twap = oracle.twap(token, 30 minutes);   // resistant window
    uint256 spot = oracle.spot(token);               // only for sanity check
    require(spot >= twap * 95 / 100 && spot <= twap * 105 / 100, "deviation");
    return twap;
}
```

Safe does **not** mean "use a pool's `getReserves()` with a 1-block delay". A short TWAP
on a shallow pool is also exploitable — see **P03** and **P10**.

## Fix patterns

- Replace spot with a manipulation-resistant oracle (a decentralized feed, a push oracle,
  or a multi-block TWAP over a deep pool).
- If a DEX pool must be used, use **cumulative TWAP observations** with a window that is
  long relative to the attacker's capital cost, plus a second source / deviation bound.
- Add max price deviations, min liquidity requirements, LTV caps on newly listed assets,
  per-block mint/borrow/reward caps, and sanity bounds (`price > 0`, `min <= price <= max`).
- Use internal accounting (`totalAssets` updated on state transitions) instead of
  `balanceOf(pool)` where donations are possible.
- Do not derive a token's price from a pool the token deployer can create or control.

## Common false positives

- A pool read that is **only** used as a deviation sanity check against an independent
  oracle, where the independent oracle is the value returned.
- View-only / UI helper functions that never gate value movement.
- Price reads on pools with a protocol-enforced, unremovable liquidity floor combined with
  a TWAP — verify the floor and window before dismissing.
- `getReserves()` used for a **swap slippage limit** (`amountOutMin`) is not an oracle bug.
