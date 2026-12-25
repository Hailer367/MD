# Flash-Loan Execution Lens for Oracle Manipulation

**This is an execution lens, not a 14th attack pattern.** A flash loan does not create an
oracle bug; it is how an attacker temporarily supplies the capital to move a price inside
one transaction and repay it before the transaction ends. Use this file alongside
`AGENTS.md` and the pattern cards whenever the goal is to find **flash-loan-funded**
oracle manipulation.

**Relevance varies by mechanism.** Spot, concentrated-liquidity, LP/vault-share,
read-only-reentrancy, order-book/internal-AMM, reward, perp, and accounting paths can be
atomic when the price updates synchronously. Other paths — direct donation/receipt-token
exchange-rate inflation, multi-block thin-market price pressure, staged capital
accumulation, branded/push feeds tracking shallow venues, stale/frozen feeds,
misconfiguration, and update-authority bugs — often work with held capital or without a
flash loan; do not force a flash-loan story onto them. Atomic and staged/multi-block
execution are both valid; judge each candidate by actual economics and execution shape.

---

## What makes a finding a flash-loan oracle exploit

All five must hold:

1. **A manipulable price source** is read by a value-moving consumer (the same
   source→consumer chain as any oracle bug).
2. **The price move is achievable inside one transaction** (or one callback) with borrowed
   capital.
3. **The consumer can be called while the price is distorted** — no dependency on a
   previous block, a multi-block TWAP, a keeper, or a delayed governance action.
4. **The attacker can unwind the price move and repay principal + premium** from the
   extracted value (or the manipulation leaves a profitable residual position).
5. **Net profit > 0** after loan premium, swap fees round-trip, slippage, and gas.

If the attack needs the manipulated price to persist across blocks, label it a
**capital-locked / multi-block** attack, not a flash-loan exploit. It may still be real
and equally valid; evaluate its staged sequence and economics with the same rigor using
`AGENTS.md`. This lens only describes the atomic case and should not be used to discard
multi-block paths.

---

## Flash-loan providers and callbacks

Fees change by governance; verify on-chain before relying on a number.

| Provider | Borrow entrypoint | Repay callback | Approx. fee | How to repay |
|---|---|---|---|---|
| Pool-style flash lender | `Pool.flashLoanSimple` / `flashLoan` | `executeOperation(...)` | ~0.05% default (~0.09% on older pools) | approve Pool for `amount + premium` |
| Vault-style flash lender | `Vault.flashLoan` | `receiveFlashLoan(...)` | 0% typical | **transfer** `amount + fee` to the Vault (Vault checks its balance; approving is not enough) |
| Uniswap V2-style pair (and V2 forks) | `pair.swap(...)` with non-empty `data` | `uniswapV2Call` / fork callback | ~0.3% (some forks ~0.25%) | pay the pair inside the callback: same token or counterpart per pair math |
| Uniswap V3-style / CL pools | `pool.flash(...)` | `uniswapV3FlashCallback` / fork callback | pool fee tier (0.01–1%) | **transfer** `amount + fee` to the pool |
| Uniswap V4-style pools | `unlock` + `take` / `settle` | `unlockCallback` | pool fee tier | settle the currency owed before the unlock ends |
| ERC-3156 / flash-mint lenders | `flashLoan` / `flashMint` | `onFlashLoan(...)` | lender-set / flash-mint fee | approve lender for `amount + fee`; return `keccak256("ERC3156FlashBorrower.onFlashLoan")` |
| DODO-style pools | `flashLoan` | `DVMFlashLoanCall` / `DPPFlashLoanCall` | configurable | transfer borrowed amount + fee back to `msg.sender` (verify variant) |
| Callback-variant flash lender | `flashLoan` | provider-specific callback | 0 typical; verify | approve lender for `assets + fee` |
| Other flash-loan vaults | `flashLoan` | provider-specific | verify | check whether the vault pulls via allowance or checks its balance |

When auditing a protocol, also check whether it **implements ERC-3156** or exposes a
permissionless flash-loan callback that bypasses its own checks.

**Callback access control:** require `msg.sender == expectedProvider` (and the expected
pair/pool for flash swaps) in every callback. Without it, anyone can call your callback
and drain the tokens or approvals you set up.

## Callback/interface signals

```
flashLoan(            flashLoanSimple(      flash(              flashMint(
executeOperation(     onFlashLoan(          receiveFlashLoan(   providerCallback(
uniswapV2Call(        forkV2Callback(       forkV3FlashCallback(
uniswapV3FlashCallback(                  unlockCallback(
IERC3156FlashBorrower  IFlashLoanReceiver  IFlashLoanRecipient
```

Also look for: attacker contract holding borrowed tokens only transiently; functions
approved to a lending pool before/after manipulation; an assertion that the attacker's
balance increased inside the same tx; and helper contracts that receive tokens and call
back into the protocol.

---

## Step-by-step flash-loan audit pass

1. **Pick the source→consumer chain first** (AGENTS.md Steps 0–2). Do not start from a
   flash-loan template and hunt for a place to use it.
2. **Estimate the required price distortion** from the formula in the consumer
   (`collateral × price × LTV`, share price, reward formula, PnL, interest).
3. **Estimate capital to move the source**:
   - constant-product pool: `Δreserve` needed for target price; approximate round-trip
     swap fee and slippage;
   - concentrated-liquidity pool: active liquidity, tick spacing, fee tier, liquidity
     gradient, and range crossings;
   - LP/vault share: size of donation or pool imbalance; account for deposit/withdraw fees
     and any lock/cooldown;
   - TWAP: if the window spans > 1 block, flash loans alone cannot fill the window
     cheaply — check whether `observe`/`consult` uses a short window or spot fallback.
4. **Choose a provider and verify it can lend the needed token/amount** at the fork
   block. Check token availability, pool balance, and whether the protocol can receive the
   callback (e.g., its own reentrancy guard could block a reentrant call).
5. **Order the transaction**:
   ```
   flash borrow → move source price → call vulnerable consumer
                → extract / unwrap → reverse source move (as much as possible)
                → repay amount + premium
   ```
   Check whether the protocol's consumer updates state in an order that blocks a second
   call in the same callback, and whether the oracle source itself needs to be read before
   or after the manipulation.
6. **Compute economics**:
   ```
   gain      = extractable value from consumer (capped by protocol liquidity, LTV, caps)
   cost      = flash premium + swap fee on entry + swap fee on exit
               + price impact/slippage + any donation/position cost + gas
   profitable = gain > cost
   ```
   Include each leg. For a two-pool route, add both pools' fees; for nested flash loans,
   add every premium. If the price move profits partly by selling the borrowed token back,
   track that the pool also pays out tokens — you cannot count the same value twice.
7. **Check atomicity blockers**:
   - oracle uses a TWAP with a real multi-block window or previous-block observation;
   - price update is permissioned/keeper-driven and cannot happen in the callback;
   - cooldown/lock/withdrawal delay/timelock between deposit and withdrawal;
   - per-block / per-account caps, borrow caps, or market pause;
   - fixed oracle snapshot updated after the callback (or only once per block/epoch);
   - the consumer requires a state transition that cannot finish before repayment.
   If a blocker applies, do **not** discard the candidate: re-evaluate it as a staged or
   multi-block path (held capital, position buildup, donation, or wait for a push-oracle
   update) and model those economics.
8. **Write the flash-loan PoC** (or mark `unverified` if no RPC/Foundry), and assert the
   attacker's ending balance exceeds the starting balance after repayment.

---

## Minimal flash-loan PoC skeleton (pool-style lender)

```solidity
address constant LENDING_POOL = 0xLendingPoolAddress;
address constant USDC = 0xUsdcAddress;

contract FlashLoanExploitTest is Test {
    function setUp() public {
        vm.createSelectFork(vm.envString("RPC_URL"), FORK_BLOCK);
    }

    function testExploit() public {
        uint256 before = IERC20(USDC).balanceOf(address(this));
        IPool(LENDING_POOL).flashLoanSimple(
            address(this), USDC, 1_000_000e6, "", 0
        );
        assertGt(IERC20(USDC).balanceOf(address(this)), before, "no net profit");
    }

    function executeOperation(
        address asset,
        uint256 amount,
        uint256 premium,
        address initiator,
        bytes calldata
    ) external returns (bool) {
        require(msg.sender == LENDING_POOL && initiator == address(this), "callback");

        // 1. swap borrowed/other capital to move the oracle source
        // 2. call the vulnerable consumer while the price is distorted
        // 3. unwind swaps / withdraw collateral
        // 4. approve the pool for amount + premium
        IERC20(asset).approve(LENDING_POOL, amount + premium);

        // The test asserts profit after flashLoanSimple returns (repayment done).
        return true;
    }
}
```

If profit is realized in another token, value it or assert that token's balance increase
instead. Do not count the borrowed principal as profit — assert the balance **after**
`flashLoanSimple` returns (or after repayment in the callback).

## Minimal Uniswap V2-style flash-swap skeleton

```solidity
function testExploit() public {
    uint256 before = IERC20(WETH).balanceOf(address(this));
    IPair(PAIR).swap(AMOUNT0_OUT, 0, address(this), hex"01");
    assertGt(IERC20(WETH).balanceOf(address(this)), before, "no net profit");
}

function uniswapV2Call(
    address sender,
    uint256 amount0,
    uint256,
    bytes calldata
) external {
    require(msg.sender == PAIR && sender == address(this), "callback");
    // 1. manipulate source, call consumer, extract, unwind
    // 2. repay the pair in the required token before returning
    uint256 repay = amount0 * 1000 / 997 + 1; // 0.3% fee; adjust for fork / custom fees
    IERC20(TOKEN0).transfer(PAIR, repay);
}
```

Some V2-style forks have different fees or fee-on-transfer behavior — verify the pool's
invariant before hardcoding `1000/997`. For ERC-3156 / flash-mint lenders, approve the lender for `amount + fee` and return
`keccak256("ERC3156FlashBorrower.onFlashLoan")`. For Vault-style lenders, **transfer**
`amount + fee` to the Vault from `receiveFlashLoan` (the Vault checks its token balance).
For V3-style pools, **transfer** `amount + fee` to the pool. For DODO-style pools, transfer
the borrowed amount + fee back to `msg.sender`. The repayment style differs by provider; a
PoC that only approves the wrong lender will revert.

---

## Pattern-by-pattern flash-loan relevance

| Pattern | Flash-loan relevance | What to check first |
|---|---|---|
| **P01 AMM spot** | **Core.** Borrow → swap → consumer → reverse swap → repay. | Pool depth vs protocol liquidity, round-trip fee, fake/new pairs, sync/burn helpers. |
| **P02 CL slot0/tick** | **Core.** One-tx swap moves `sqrtPriceX96`/tick. | Active liquidity/tick range, fee tier, LP mint/burn valuation, missing bounds. |
| **P03 TWAP flaws** | **Conditional.** Full multi-block TWAP resists atomic loans; short window/spot fallback/cardinality failure can be atomic. | Window length, observation history, who can write observations, spot fallback. |
| **P04 share/receipt/NAV** | **Core when atomic; staged otherwise.** Flash imbalance/donation changes share price; direct donation to a self-issued receipt token and thin-market price moves are often multi-block. | Whether share/exchange rate uses raw balances, mint-only caps, collateral valuation, lock/fee, deposit vs redeem timing. |
| **P05 Read-only reentrancy** | **Core.** Flash loan funds pool exit, callback reads transient view. | Callback reachability, source pool lock state, whether victim reads during callback. |
| **P06 Stale/frozen oracle** | Usually **not** caused by a flash loan; flash capital only amplifies an already-wrong/frozen price or loops extraction. | Freshness bounds, borrow caps, repeatability. Not a typical flash-only bug. |
| **P07 Oracle misconfiguration** | Usually **no flash loan needed** (wrong feed/decimals/rate = free money); flash loan can amplify if caps limit extraction. | Config path, reachable asset, caps. Do not force a flash-loan narrative. |
| **P08 Update authority/signer** | Usually key/signature/authority, not a flash loan. Flash-funded voting/governance can matter if price update is atomic and attacker-triggerable. | Whether update is in the same tx/callback and signature/access checks. |
| **P09 Off-chain/order-book/vAMM** | **Conditional/strong.** Flash loan skews vAMM or same-block fills/midpoint if price updates synchronously. | Update timing, BBO/TWAP/deviation limits, self-trade, order-fill oracle freshness. |
| **P10 Thin liquidity / price formation** | **High when a thin market is the price source — usually primary P01.** Branded/push feeds tracking thin venues, few-source/median/outlier, or staged pressure often need multi-block or capital-locked moves. | Pool depth vs extractable value, how the price is formed, source count/median/outlier logic, caps vs depth. |
| **P11 Reward/payout/interest** | **Core.** Flash pump → claim/record principal → reverse → repay. | Cooldowns, per-block caps, repeat loops, formula uses spot vs snapshot. |
| **P12 Perp/options/liquidation** | **Core/conditional.** Flash-move mark/settlement price, open/close same tx, liquidation cascade. | Oracle update timing, OI/leverage caps, settlement staleness, bad-debt limits. |
| **P13 Accounting edge cases** | **Strong.** Flash funds sync/burn/duplicate-entry loops atomically; cap-bypass/donation paths may be atomic or staged. | Repeatability, snapshot ordering, fee-on-transfer/burn behavior, path/token validation, cap coverage, receipt-token exchange-rate accounting. |

---

## Flash-loan-specific false positives / kill criteria

- **`flash loan` in a comment or test helper does not prove the attack was atomic.**
  Confirm the transaction sequence or reproduction.
- **A protocol borrow is not a flash loan.** Distinguish borrowing collateral from an
  uncollateralized same-tx loan.
- **Price move is only profitable if the protocol holds enough extractable value** and
  caps/LTV allow it; subtract all fees and slippage.
- **If the oracle requires two blocks or a real TWAP window, a one-tx flash loan loses**
  (unless the window is short/spot-fallback or observations can be pre-seeded cheaply).
- **Check the source pool's reentrancy lock**: a callback into a guarded protocol may
  revert even though the economic attack looks possible.
- **Check that repayment actually happens in the callback/lender's required token**; many
  “profitable” hand calculations ignore the repayment leg or double-count borrowed tokens.
- **Nested loans compound fees and callback complexity** — only count them if the extra
  capital unlocks a larger extraction.
- **Do not report “flash-loan manipulable” without the provider, amount, fee, and net
  profit** in the finding.
