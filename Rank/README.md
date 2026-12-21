# Oracle Manipulation Discovery — Top 5 Handoff Dossiers

**Snapshot date:** 2026-12-21  
**Status:** Discovery-only. **No finding below is PoC-confirmed.**  
**Purpose:** Let a fresh session resume the top five audit-priority leads immediately without re-doing discovery or adopting a different confidence standard.

## Ranked shortlist

| Rank | Protocol | Chain(s) | DefiLlama TVL snapshot | Audit-priority confidence | Dossier |
|---:|---|---|---:|---|---|
| 1 | Frankencoin | Ethereum | ~$49.4M | High | [01-frankencoin.md](01-frankencoin.md) |
| 2 | 40 Acres | Base / Avalanche / Optimism per DefiLlama; Ethereum mainnet YieldBasis deployment also in repo | ~$23.0M | Medium-High | [02-40-acres.md](02-40-acres.md) |
| 3 | Curvance | Monad | ~$124.1M | Medium | [03-curvance.md](03-curvance.md) |
| 4 | Cap | Ethereum | ~$92.6M | Medium | [04-cap.md](04-cap.md) |
| 5 | Curve LlamaLend + V2 | Arbitrum / Ethereum / Fraxtal / Optimism | ~$82.2M + ~$21.6M = ~$103.8M | Medium | [05-curve-llamalend.md](05-curve-llamalend.md) |

## Confidence rubric — use the same standard

Confidence here means **audit-priority confidence that the protocol has a real, economically testable oracle-manipulation surface**, not confidence that an exploit exists. No candidate has a passing PoC.

- **High** — A direct manipulable oracle/price surface is source-verified, material value depends on it, and the code itself describes or clearly enables a manipulation path. Missing live deployment/economics verification is why it is not yet “confirmed.”
- **Medium-High** — The live oracle path and dependency chain are source- and live-state-verified, with material exposure, but one or more guards or economics questions materially affect exploitability.
- **Medium** — A concrete, high-value oracle path exists in source or deployment config, but key live contracts, feed types, exposures, or manipulation-economics checks are still unresolved (or some obvious sub-hypotheses have already been killed).
- **Low-Medium** — Material TVL or plausible mechanism, but the actual oracle path has not yet been source-verified.
- **Low** — High TVL but mature/standard oracle surface or very broad unexplored scope; audit only after higher-priority leads.

**When updating a dossier:**
- Upgrade confidence only with new source or live-state evidence covering the previously missing step.
- Downgrade/kill when a guard blocks the price movement, the relevant exposure is immaterial/paused, or the cost exceeds extractable value.
- Include cost vs gain numbers and caps/cooldowns in any elevation to a finding.
- Never report a hypothesis as a finding; a finding requires a passing fork PoC once Foundry is available.

## Allowed evidence and working rules

- **Allowed:** current DefiLlama metadata, official docs, verified source code, and read-only live on-chain state (`eth_call`, `debug_traceCall`, read-only logs).
- **Forbidden for discovery evidence:** historical exploit/incident pages, hacks fields, remembered incident names/dates/tx hashes, and `/tmp/opencode/DeFiHackLabs`, `/tmp/opencode/bench-results`, `/tmp/opencode/bench-run`.
- **Off-limits archive:** `/home/runner/OP-original/` (contains the original workspace/toolkit).
- **Protocol source is read-only.** Do not modify protocol contracts. Scratch/test files may be created under a test or scratch folder if needed.
- **No mainnet transactions.** Read-only calls only.

## Environment state from the snapshot

- **Workspace:** `/home/runner/OP` (blind playbook: `AGENTS.md` + `patterns/` plus this `Rank/` handoff).
- **Tooling:** `forge`, `cast`, `anvil`, and `solc` were **not installed**. If a PoC is written later, mark it **unverified (needs fork run)** until actually executed.
- **Local eRPC:** was running at `http://127.0.0.1:4000/main/evm/{chainId}` (e.g. Ethereum `1`, Optimism `10`, Base `8453`, Monad `143`). Check whether it is still up before querying.
- **Helper:** `/tmp/opencode/eth.py` contains a pure-Python Keccak selector/ABI helper plus `eth_call`/`call` helpers. Its `RPC` map currently lists `ethereum`, `arbitrum`, `optimism`, `base`, `monad` (direct `https://rpc.monad.xyz`), `hyperevm`, `berachain`. Prefer eRPC for Monad (`http://127.0.0.1:4000/main/evm/143`) and pace small sequential calls because Monad is rate-limit prone (`HTTP 429` / rate limit messages). Do not retry-storm.
- **Discovery artifacts still referenced:**
  - `/tmp/opencode/discovery/details.json` — DefiLlama metadata snapshot used for TVLs/chains/oracle breakdowns.
  - `/tmp/opencode/discovery/protocols.json` — raw protocol list.
  - `/tmp/opencode/discovery/curvance_live.json`, `curvance_configs.json`, `curvance_live.txt` — Curvance live state/config snapshot.
  - `/tmp/opencode/discovery/hyperlend_live.json` — HyperLend live reserves (killed, retained for reference).
  - `/tmp/opencode/discovery/sourcify/` — verified source snapshots used in these dossiers.
  - `/tmp/opencode/repos/` — cloned source repos: `Frankencoin`, `loan-contracts`, `curvance-contracts`, `cap-contracts`, `curve-stablecoin`, plus lower-priority repos.

## How to continue a lead

1. Open the dossier for the chosen protocol.
2. Re-verify the listed live addresses/values if they matter, using read-only calls only.
3. Follow the “Next-session checklist” in the dossier first; it is ordered to resolve the confidence-driving unknowns fastest.
4. Fill out the value-moving consumer → price variable → source → transform → pattern map before attempting an exploit narrative.
5. Apply the economics gate: attacker cost vs extractable value, caps/cooldowns/limits, flash-loan availability, atomicity, and protocol liquidity. Kill false positives explicitly.
6. Only after a profitable candidate is established, write a Foundry PoC (currently unverified because Foundry is absent).

## Push location

These files are maintained in the `Rank/` directory at the repository root of `Hailer367/MD` (alongside `blind/` and `reference/`).

The local working copy is `/home/runner/OP/Rank/`.
