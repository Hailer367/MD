# P11 — Reward / Payout / Interest Consumer

**Core invariant:** Any payout, reward, fee, interest, or redemption amount computed from
a live/manipulable price can be inflated even if the price is never used for borrowing.
The "sink" is the payout formula, not collateral valuation.

**One-line test:** Does any staking reward, referral reward, performance fee, interest
owed, bond/redeem payout, or reward claim convert a token amount using a spot price (or
a recorded principal/NAV derived from spot)?

**Priority:** High — often overlooked because auditors focus on borrowing and miss
reward/payout math.

**Flash-loan lens:** Atomic flash path: borrow → pump spot price → record/accrue reward or principal → reverse swap → repay → claim/sell later. Check cooldowns, per-block/account caps, repeat loops, and whether reward uses live spot vs. snapshot.

---

## Mechanism

1. **Staking/reward formula uses spot price.** Attacker flash-pumps the token price,
   triggers reward accrual/claim/fee calculation at inflated value, then reverses. Repeated
   add/remove-liquidity or stake/unstake loops can multiply a small distortion.
2. **Recorded principal derived from manipulated price.** Attacker deposits while price
   is inflated → recorded staking principal/junk collateral is huge → later payout or
   borrowing. The recorded value can be looped across repeated deposits.
3. **Performance fee / share minting uses inflated price.** Attacker injects donated
   tokens to inflate the performance fee, minting excessive shares.
4. **Burn / supply manipulation moves the price used for rewards.** Attacker buys nearly
   all supply, burns tokens, manipulates the price/TWAP, and claims rewards at an inflated
   rate.
5. **Interest owed computed from pool spot price** → protocol pays out at an inflated
   price after donation/sync manipulation.
6. **Referral/invitation rewards** triggered by a manipulated token price.
7. **Payout in LP token / bond minted at a pre-swap snapshot** — snapshotted price used
   while the pool moves in the same transaction.

## Where to look

```
reward              rewardRate          earned(
pendingReward       claim               claimReward
stakingReward       referralReward      performanceFee
fee                 interest            interestOwed
mintFor             principal           stakedValue
convertToAssets     price               valueOf
distribution        emission            payout
->price             getPrice            getTokenPrice
```

Review all `staking`, `rewards`, `vault`, `fee`, `referral`, `bond` modules. Also check
"recorded balance/value" fields stored during deposit that are later multiplied by price.

## Audit questions

1. **Which price(s) does the payout formula read?** Live spot? TWAP? Recorded at deposit?
2. **Can the attacker change it in the same tx** (or a short window) before the payout
   calculation? Can they call claim/accrue after pumping in the same transaction?
3. Is the price from a thin pool / single source (P10)? Is there a cap on reward per
   block/account/total?
4. Does the protocol record a **principal/value** at deposit time using price? Can that
   recorded value be inflated and later withdrawn?
5. Are payouts paid from protocol-owned / reward pool funds (actual value at stake)? Can
   the attack be repeated via loops or multiple accounts?
6. Does the payout formula use **total supply / burn** manipulation?
7. Is there a lockup / vesting / cooldown that blocks immediate claim?
8. Does the protocol check that the reward price is reasonable vs a reference (deviation,
   max payout per token)?

## Feasibility checklist

- Payout profit = inflated_payout − cost_to_move_price − fees − gas.
- Check reward pool size and per-claim caps; repeatability matters (if you can loop many
  times, even a small distortion is profitable).
- Compare pump cost against reward emission rate (in USD).
- Check if price can be moved back after claim within same tx (flash loan).

## Vulnerable vs safe

```solidity
// VULNERABLE — reward amount = staked amount × live spot price
function pendingReward(address user) public view returns (uint256) {
    return staked[user] * tokenPriceFromPool() / 1e18;
}

// SAFE — fixed reward rate in reward token, independent oracle + caps
function pendingReward(address user) public view returns (uint256) {
    uint256 reward = staked[user] * rewardRate / 1e18; // no price in payout
    return min(reward, maxRewardPerUser);
}
```

If value must be USD-denominated, use a long TWAP/independent oracle, cap per-block and
per-epoch payouts, snapshot prices at epoch boundaries, and add a cooldown/vesting.

## Fix patterns

- Decouple payouts from live spot prices; use fixed emission rates in reward-token units
  or snapshot prices at an earlier block with caps.
- Use independent TWAP oracles + deviation caps and max payout per account/block.
- Do not record depositor value/principal from manipulable spot price.
- Add per-epoch reward caps and cooldowns/vesting; avoid same-tx claim.
- Check and limit repeatable reward paths (add/remove liquidity loops).

## Common false positives

- Fixed-rate emissions in reward token, not USD/price-dependent; caps and locks present.
- Price used only for display / analytics, not payout computation.
- USD rewards sourced from a robust oracle with low cap and cooldown — verify caps and
  whether same-tx claim is possible.
