# P04 — Share / Receipt / NAV / Conversion-Rate Valuation & Donation

**Core invariant:** A share, LP token, lending receipt, staking/index receipt, strategy
position, or NAV must not be valued from a formula whose inputs an attacker can inflate
in one transaction or across blocks (pool balances, donations, staked balances, exchange
rates, virtual prices, interest/accounting).

**One-line test:** Does any `mint` / `deposit` / `withdraw` / `redeem` / `borrow` /
`liquidate` value a share or receipt using `totalAssets / totalSupply`,
`balanceOf(pool/this)`, `get_virtual_price()`, a manipulable conversion rate/index, or a
strategy's reported holdings — and is that share accepted as collateral?

**Priority:** High — share-price/NAV/conversion-rate inflation is a common high-severity
class, especially when it composes with spot reads, thin-market price moves, or
composable lending markets.

**Flash-loan lens:** Often flash-loan atomic when share/NAV price uses live pool balances,
virtual price, or raw donations. Also check staged donations and position buildup across
blocks; not all share-price manipulations are atomic. Check deposit/withdraw fees,
locks/cooldowns, first-depositor offsets, whether caps cover direct transfers, and
whether both deposit and redeem read the same manipulated state.

---

## Self-issued receipt/collateral share quick scan (start here)

If the protocol mints or accepts a share, receipt, index, or wrapper token as collateral
— or values any balance through a conversion factor — check these before deep-diving
external vaults or oracle adapters. This applies to lending receipts, vault shares,
staking/liquid-staking receipts, LP tokens, wrapped/rebasing receipts, and index tokens.

1. **Write the conversion-rate formula from the protocol's own code.** What is the
   numerator and denominator? Which raw balances, total supply, debt, reserves, NAV,
   index, or exchange-rate inputs feed it?
2. **Check raw-balance sensitivity.** Is any input derived from `token.balanceOf(this)`
   (or similar) so a direct transfer / unsolicited donation changes the conversion rate
   without minting new shares?
3. **Check cap coverage.** Are supply/collateral caps enforced only on `mint`/`deposit`,
   or on total underlying exposure including direct transfers, interest, rebases, wrapper
   conversions, and secondary transfers?
4. **Check collateral use.** Is the receipt/share token actually accepted as collateral,
   and is its recognized value computed as `receipt_balance × conversion_rate × price`
   (or `quantity × NAV × price`)? Do not stop at redeem/mint paths.
5. **Check attacker share capture.** Can the attacker acquire most of the receipt/share
   supply within caps (mint/deposit up to cap, buy on a secondary market, small/young
   market) before changing the conversion rate?
6. **Check combined amplification.** Can conversion-rate inflation multiply with an
   external price/NAV/index move on the underlying? Evaluate the product, not one factor.

Do not limit this scan to externally deployed ERC4626 vaults or LP tokens: the protocol's
own minted receipt/share token is often the collateral token users hold.

---

## Mechanism

An LP token, vault share, or lending receipt token is worth `assets / shares` (or
`shares × exchange rate`). If "assets" or the exchange rate comes from a source the
attacker can inflate, share value rises. The attacker then:

- **mints shares cheaply while price is depressed, redeems when normal** (an LP or vault
  valuation depressed by pool imbalance, then restored), or
- **donates / inflates assets to raise share price, then redeems inflated shares** (direct
  donation, exchange-rate/rate manipulation, or inflating a staked balance), or
- **borrows against inflated share/receipt-token collateral** — including when only the
  exchange rate is inflated and the oracle price is unchanged, or when both multiply.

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
8. **Lending receipt-token exchange-rate inflation / donation** — Compound-style markets
   compute `exchangeRate = (cash + borrows - reserves) / totalSupply`. If `cash` comes
   from `underlying.balanceOf(this)`, a direct transfer/donation raises every share's
   exchange rate without minting new shares. A supply cap that only checks the `mint()`
   path does not bound direct transfers. If the receipt token is accepted as collateral,
   its recognized value is `shares × exchangeRate × oraclePrice`, so borrowing against it
   turns inflated accounting into liquid extraction. Donation may also be used to redeem
   inflated shares, but collateral use is the higher-leverage path.

## Where to look

```
totalAssets(        totalSupply(        balanceOf(
pricePerShare(      convertToAssets(    convertToShares(
previewDeposit(     previewRedeem(      previewMint(
get_virtual_price(  calcTokenPrice(     total_holdings
totalStaked(        stakedBalance       exchangeRate
exchangeRateStored( exchangeRateCurrent getCash(
totalBorrows(       totalReserves(      cash
supplyCap           borrowCap           collateralFactor
convertToShares     deposit(            withdraw(       redeem(
mint(               burn(               donate(
balanceOf(address(this))
balanceOf(address(strategy))
```

Watch ERC4626 vaults, LP oracles, strategy wrappers, index vaults, liquid staking /
rebasing wrappers, lending receipt tokens, and any `getPricePerFullShare` /
`pricePerShare`. Do not limit the search to externally deployed vaults or LP tokens:
check the protocol's own minted receipt/share token too. For receipt tokens, check
whether caps are enforced only in `mint`/`deposit` while direct transfers/donations
change the underlying balance.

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
10. **Lending receipt tokens:** Write the exchange-rate formula. Does `cash` come from raw
    `underlying.balanceOf(this)` and include unsolicited transfers? Can a direct
    donation/transfer raise the exchange rate or underlying-per-share? Which paths
    enforce supply/collateral caps — mint/deposit only, or total underlying exposure
    including donations? Does the protocol value the receipt token as collateral via
    `shares × exchangeRate × oraclePrice`?
11. **Attacker share of supply:** Can the attacker acquire most receipt shares before
    donating (mint up to a cap, buy shares on a secondary market, small/young market)?
    How much of the donation is attributable to the attacker's own collateral vs other
    holders?
12. **Combined factors:** If donation raises the share rate and a thin-market oracle
    raises the underlying price, what is the combined recognized value? Are caps/LTV
    checked on the pre- or post-manipulation state? Can the donated assets stay in the
    market backing the borrow?
13. **Cap bypass:** For each cap/pause/limit, what quantity does it measure and which
    entrypoints enforce it? Could direct transfers, donations, interest accrual, rebasing,
    wrapper conversions, or secondary transfers change that quantity without hitting the
    check? See P13.

## Feasibility checklist

- If mint/redeem fee is `f`, the price distortion must exceed `2f` (round trip) + gas.
- For donation attacks, do **not** stop at "the attacker doesn't hold most shares, so it is
  uneconomic." Compute the full combined economics:
  - attacker's achievable share fraction after depositing up to caps / buying shares;
  - donation `D` and the resulting exchange-rate increase `Δr`;
  - recognized collateral `attacker_shares × (r + Δr) × oracle_price × LTV`;
  - value retained or recoverable: donated assets remain in the market backing shares and
    can collateralize borrows; abandoning the position can leave bad debt;
  - combined thin-market price inflation of the underlying (P10) — share rate and oracle
    price multiply, so a donation that looks unprofitable alone may be profitable combined;
  - total cost vs borrowed liquid assets plus any redeemed value. A collateral factor
    below `1` alone does not kill the path.
- If the donation is genuinely not counted in share price, check whether it is ignored by
  internal accounting or excluded from `totalAssets`; if raw `balanceOf` is used, assume
  it counts.
- For flash-imbalance: estimate pool depth + fee; check if the protocol has an internal
  TWAP / virtual price circuit breaker.
- Check repeatability / per-block caps and whether a mint-only cap can be bypassed by
  direct transfers.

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

Lending receipt-token accounting:

```solidity
// VULNERABLE — raw cash balance includes unsolicited transfers; cap checked only on mint
function exchangeRateStoredInternal() internal view returns (uint256) {
    uint256 cash = underlying.balanceOf(address(this)); // donation-inflatable
    return (cash + totalBorrows - totalReserves) * 1e18 / totalSupply;
}
function mint(uint256 mintAmount) external {
    // supplyCap enforced here only; a direct underlying.transfer(market, amount) bypasses it
}
// SAFE — track internal cash / ignore or sweep unsolicited transfers; cap total underlying
// exposure, not just minted shares; bound exchange-rate/price jumps and value collateral
// conservatively.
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
- For lending receipt tokens, do not use raw `underlying.balanceOf(this)` as cash for
  share-rate accounting; track internal cash or explicitly ignore/sweep unsolicited
  transfers. Apply caps to total underlying exposure, not only minted shares, and include
  donation/direct-transfer paths in invariant checks.
- Do not value shares via live pool `get_virtual_price()` or an unbounded live exchange
  rate; add circuit breakers on share-price jumps and conservative bounds on collateral.
- Use independent oracle for the underlying assets; valuation should not depend on a
  single pool's instantaneous state.
- Validate LP token identity by pool address, not symbol/name; verify the pool belongs to
  the expected factory.
- Keep deposit and withdrawal pricing consistent; snapshot price once per operation;
  restrict rebalancing to keepers with slippage bounds.

## Common false positives

- ERC4626 vault using virtual shares / internal accounting, with no external manipulable
  valuation and a deposit fee/cooldown — verify donation is not counted.
- Receipt token uses internal cash accounting so unsolicited transfers do not raise the
  exchange rate, and caps bound total underlying exposure — still check combined oracle
  and collateral valuation.
- LP oracle using a long TWAP + independent price sanity check.
- Share price used only for display, not for mint/redeem/borrow amounts.
- Donation genuinely uneconomic **after** checking attacker share fraction, cap bypasses,
  retained collateral value, and combined oracle-price amplification — not merely assumed
  because the attacker does not already hold most shares.
