# P04 — LP / Vault Share / NAV Valuation & Donation

**Core invariant:** A vault share, LP token, strategy position, or NAV must not be valued
from a formula whose inputs an attacker can inflate in one transaction (pool balances,
donations, staked balances, exchange rates, virtual prices).

**One-line test:** Does any `mint` / `deposit` / `withdraw` / `redeem` / `borrow` price an
LP token or share using `totalAssets / totalSupply`, `balanceOf(pool)`,
`get_virtual_price()`, a manipulable exchange rate, or a strategy's reported holdings?

**Priority:** High — share-price/NAV inflation is a common high-severity class, especially
when it composes with spot reads or composable lending markets.

**Flash-loan lens:** Flash-loan atomic when share/NAV price uses live pool balances, virtual price, or raw donations. Check deposit/withdraw fees, locks/cooldowns, first-depositor offsets, and whether both deposit and redeem read the same manipulated state.

---

## Mechanism

An LP token or vault share is worth `assets / shares`. If "assets" comes from a source
the attacker can temporarily inflate, share price rises. The attacker then:

- **mints shares cheaply while price is depressed, redeems when normal** (an LP or vault
  valuation depressed by pool imbalance, then restored), or
- **donates / inflates assets to raise share price, then redeems inflated shares** (direct
  donation, exchange-rate/rate manipulation, or inflating a staked balance), or
- **borrows against inflated LP collateral**.

Common inflation vectors:
1. **Pool balance / virtual price manipulation** — flash-imbalance a stableswap or
   lending-style pool so `get_virtual_price()` or LP fair price rises.
2. **Direct donation** — transfer tokens to the vault/pool/strategy; formula uses
   `balanceOf(this)` / `total_holdings` and counts the donation in share price.
3. **Staked balance inflation** — a strategy reports `balanceOf` in a reward pool that the
   attacker can increase permissionlessly.
4. **Exchange-rate / cached rate mismatch** — live rate differs from stored/snapshot rate;
   attacker moves the live rate, or an immutable oracle quotes a stale rate.
5. **Accounting mismatch** — `addLiquidity` vs `removeLiquidity` formulas differ; duplicate
   LP token names/symbols map to the wrong pool.
6. **Strategy NAV includes illiquid/manipulable positions** valued via P01/P02.
7. **PT / redemption token priced off a manipulable market**.

## Where to look

```
totalAssets(        totalSupply(        balanceOf(
pricePerShare(      convertToAssets(    convertToShares(
previewDeposit(     previewRedeem(      previewMint(
get_virtual_price(  calcTokenPrice(     total_holdings
totalStaked(        stakedBalance       exchangeRate
convertToShares     deposit(            withdraw(       redeem(
mint(               burn(               donate(
balanceOf(address(this))
balanceOf(address(strategy))
```

Watch ERC4626 vaults, LP oracles, strategy wrappers, index vaults, liquid staking /
rebasing wrappers, and any `getPricePerFullShare` / `pricePerShare`.

## Audit questions

1. **Write the share-price formula.** Which term(s) can the attacker increase or decrease
   within one transaction?
2. Is a **donation** counted in `totalAssets`? `balanceOf(this)` / `total_holdings` style
   accounting is donation-inflatable; internal `totalAssets` variable is safer.
3. Is the first-depositor / ERC4626 inflation attack possible (empty vault, rounding,
   `totalSupply == 0`)?
4. Does the strategy's NAV rely on **spot price** of its holdings (P01/P02) or on
   `balanceOf` in a pool the attacker can stake into?
5. Do deposit/mint and withdraw/redeem use the **same** price snapshot in the same tx?
   Can a flash loan move the price between them? Is there a deposit fee / lock / cooldown?
6. Is the exchange rate cached (and stale) or read live from a manipulable source? Is
   there a sanity bound against a second source?
7. Are LP tokens identified by address or by name/symbol/`symbol()`? Could two pools share
   a name or symbol?
8. Does the vault account for unrealized gains/losses using live pool `get_virtual_price`
   without checking virtual-price bounds?
9. Can the attacker trigger a rebalancing/swap at a manipulated price?

## Feasibility checklist

- If mint/redeem fee is `f`, the price distortion must exceed `2f` (round trip) + gas.
- For donation attacks: cost of donation vs attacker's share of shares × inflated NAV.
  If attacker doesn't already hold most shares, donation is uneconomic unless share supply
  is tiny (inflation attack) or the vault uses `totalAssets` in a way that lets them mint
  right before.
- For flash-imbalance: estimate pool depth + fee; check if the protocol has an internal
  TWAP / virtual price circuit breaker.
- Check repeatability / per-block caps.

## Vulnerable vs safe

```solidity
// VULNERABLE — share price counts a balance the attacker can donate/inflate
function pricePerShare() public view returns (uint256) {
    return token.balanceOf(address(this)) * 1e18 / totalSupply();
}

// SAFE — internal accounting + virtual shares + deposit fees / lock
uint256 private _totalAssets;
function pricePerShare() public view returns (uint256) {
    return (_totalAssets + 1) * 1e18 / (totalSupply() + 1); // virtual offset
}
// _totalAssets only changes on deposit/withdraw, never from raw token balance
```

For LP oracles:

```solidity
// VULNERABLE — virtual price can be manipulated during imbalance
uint256 lpPrice = pool.get_virtual_price() * 2;

// SAFE — read a TWAP/EMA of virtual price or bound it against independent price
require(vp <= previousVp * 105 / 100, "virtual price jump");
```

## Fix patterns

- Use internal accounting for total assets; ignore unsolicited transfers.
- Add virtual shares (ERC4626 `+1` offset) or a minimum initial deposit to kill inflation
  attacks; charge deposit/withdraw fees and/or cooldowns.
- Do not value shares via live pool `get_virtual_price()` without bounds/TWAP; add circuit
  breakers on share-price jumps.
- Use independent oracle for the underlying assets; valuation should not depend on a
  single pool's instantaneous state.
- Validate LP token identity by pool address, not symbol/name; verify the pool belongs to
  the expected factory.
- Keep deposit and withdrawal pricing consistent; snapshot price once per operation;
  restrict rebalancing to keepers with slippage bounds.

## Common false positives

- ERC4626 vault using virtual shares / internal accounting, with no external manipulable
  valuation and a deposit fee/cooldown — verify donation is not counted.
- LP oracle using a long TWAP + independent price sanity check.
- Share price used only for display, not for mint/redeem/borrow amounts.
