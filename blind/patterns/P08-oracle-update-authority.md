# P08 — Oracle Update Authority / Signer

**Core invariant:** Whoever can write a price feed must be strictly authorized, and the
authorization must survive key compromise, permissionless reporting, payload forgery,
ownership transfer, and proxy upgrades.

**One-line test:** Find every function that writes/updates a price or oracle ownership.
Who can call it? What validates the caller, signature, payload, stake, nonce, and bounds?

**Priority:** High severity though less often flash-loan atomic — a missing writer check
can drain the market in one call.

**Flash-loan lens:** Usually key/signature/authority, not a flash loan. Flash capital matters only if the attacker can trigger/update the price atomically in the same tx or fund governance/voting; verify signature/access checks before considering flash paths.

---

## Mechanism

Attack paths:

1. **Permissionless update / missing modifier** — anyone can call `updatePrice`,
   `setPrice`, `updatePrice`, `poke`, `setOracle`, etc. Look for missing assertions or
   improper access control around the writer.
2. **Low-cost reporter / oracle participation** — attacker stakes the minimum to become
   a reporter and posts an arbitrary price with no dispute delay / bounds.
3. **Weak signature validation** — signed price payload accepts crafted amounts, replay,
   wrong signer, or missing domain/nonce; legitimate keys may sign crafted payloads if
   every field and amount is not bound and validated.
4. **Compromised keys / ownership takeover** — private key compromise transfers oracle
   contract ownership, or a guardian/attestation key can be replaced without delay.
5. **Upgradeable oracle adapter / uninitialized proxy / admin transfer** — attacker can
   change implementation, ownership, or feed address.
6. **Governance capture** — flash-loaned voting, low quorum, timelock missing, oracle
   admin is an EOA.
7. **Keeper/relayer trust** — off-chain signer submits price; no threshold, no nonce,
   no bounds, no dispute window.

## Where to look

```
function update           function setPrice     function setOracle
function setFeed          function setAggregator function setAssetPrice
onlyOwner                 onlyRole              onlyOracle
hasRole(                  owner()               admin()
setOwner(                 transferOwnership(    upgradeTo(
ecrecover(                ECDSA.recover(        signature
nonce                     deadline              chainid
reporter                  stake(                stakeToken
guardian                  attestation           enclave
publishPrice(             submitPrice(          postPrice(
validate(                 verify(               latestRoundData(
```

Also inspect:
- Oracle adapter ownership / proxy admin / implementation.
- Permissionless `update()` / `poke()` / `sync()` functions that write an oracle value.
- Price feed contract source (is it a custom oracle? who can set its values?).
- Governance parameters (quorum, voting power, timelock).

## Audit questions

1. Enumerate **every writer** of price state: who can call, what checks, and what can they
   write? Is `anyone` able to trigger an update with attacker-chosen content?
2. For custom oracles: what prevents an attacker from posting an arbitrary price? Stake?
   Bounds? Dispute window? Median of many reporters? Reporter count?
3. Signature validation: signer address fixed? threshold? payload covers asset, price,
   amount, nonce, deadline, chain ID, contract address? replay possible? malleability?
4. Can an attacker register as an oracle/reporter cheaply and become the sole source?
5. Ownership/admin: EOA vs multisig vs timelock; can ownership be transferred without
   timelock? Is proxy initialized? Can admin change feed to a malicious/incorrect one?
6. Sanity bounds on any pushed price: max deviation per update, min/max, rate limits.
7. Can `update` be called in a flash-loan/atomic context with attacker-influenced inputs?
8. For decentralized oracle networks: what is the trust assumption, and does the protocol
   rely on an oracle design that allows guardian/key replacement with no delay?

## Feasibility checklist

- If attacker can write any price, profit = max borrowable × LTV − cost (often near zero).
- For reporter-stake oracles: stake cost vs extractable value; can attacker reverse price
  after borrowing and also liquidate?
- For key compromise: attacker needs the key; the audit finding is "single point of
  failure with a large blast radius" (still relevant even if not permissionless).
- Check if protocol has caps, pause, or timelock that might block atomic exploitation —
  can the attacker wait / front-run the admin?

## Vulnerable vs safe

```solidity
// VULNERABLE — anyone can update the price (no auth, no bounds)
function updatePrice(address token, uint256 price) external {
    prices[token] = price;
}

// SAFE — role-gated, bounds-checked, median/threshold, optional timelock
function updatePrice(address token, uint256 price) external onlyRole(ORACLE_UPDATER) {
    require(price >= minPrice[token] && price <= maxPrice[token], "bounds");
    require(deviation(price, prices[token]) <= MAX_BPS, "deviation");
    prices[token] = price;
}
```

For signed payloads, bind and validate everything:

```solidity
bytes32 h = keccak256(abi.encode(block.chainid, address(this), nonce++, asset,
                                 price, amount, deadline));
require(block.timestamp <= deadline, "expired");
require(isValidSigner(ECDSA.recover(h, sig)), "signer");
```

## Fix patterns

- Strict access control on every price writer; oracle admin role as multisig + timelock.
- Use a decentralized oracle network with strong economic security, or a threshold of
  independent signers; never a single updater/signer for large TVL.
- Validate signed payloads fully (domain separator, chainid, verifying contract, nonce,
  deadline, all fields including amounts), prevent replay.
- Add sanity bounds and per-update rate limits even for trusted writers.
- For reporter-based oracles: meaningful stake, reporter diversity, dispute period,
  median/aggregation, bounds on accepted values.
- Avoid permissionless oracle `poke`/`update` functions; if needed, make them idempotent
  and restrict to a canonical value.
- Monitor oracle ownership/admin changes; use `renounceOwnership` only to a verified
  multisig/timelock.

## Common false positives

- Price updates restricted to a robust multisig/timelock with bounds and monitoring,
  where the trust assumption is explicit and acceptable.
- Permissionless `update` that only recomputes from a manipulation-resistant oracle and
  cannot accept attacker-chosen values.
- Decentralized feed reads (these are read-only consumers; the trust is the network).
