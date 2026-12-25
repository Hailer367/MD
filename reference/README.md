# Oracle Audit — A Specialized AGENTS.md for Oracle-Manipulation Bug Hunting

> **Reference/evaluator directory — never give this directory to the AI under audit.**
> The AI-usable package is the sibling `blind/` directory:
> [`AGENTS.md`](../blind/AGENTS.md) + [`patterns/`](../blind/patterns/README.md).
> This `reference/` directory is for the evaluator/human only: named historical
> evidence, datasets, benchmark PoCs, and scripts.

A ready-to-use audit playbook and knowledge base built from **166 real DeFi
oracle-manipulation incidents** (DeFiLlama hack history, cross-checked against
DeFiHackLabs reproductions). Point an AI agent at a protocol's pre-exploit code with
`blind/AGENTS.md` in its context; the agent gets a structured procedure, 13 attack-pattern
cards, a flash-loan lens, a live target-discovery guide, and real attack economics —
instead of a generic "find a flaw" prompt.

Run the commands in this README from the `reference/` directory (the scripts
locate `../blind/` automatically).

## Why this works better than a giant case dump

- **Shorter, stronger playbook.** `AGENTS.md` is a decision procedure (inventory →
  price-source map → config/freshness/authority → manipulable sources → price consumers
  → economics → PoC → false-positive kill), not a 50k-token encyclopedia.
- **Generalizable, leakage-free pattern cards.** 13 cards (`../blind/patterns/P01`–`P13`)
  encode the *invariant*, code signals, audit questions, economic math, safe snippets, and
  common false positives — with no historical protocol names, case IDs, loss figures, or
  case tables. Named evidence lives only in
  [`cases/pattern-case-evidence.md`](cases/pattern-case-evidence.md) (reference-only), so
  the blind package tests mechanism reasoning rather than protocol-name recall.
- **Leakage-controlled blind bundle.** The blind audit package is exactly
  `../blind/AGENTS.md` + `../blind/patterns/`. `scripts/export_blind_bundle.py` exports
  only those files into a clean `AGENTS.md` + `patterns/` bundle, and
  `scripts/validate.py` rejects case IDs, historical protocol names/aliases,
  addresses/tx hashes, dollar loss figures, non-blind path references, and links that
  escape the bundle. Generic infrastructure/interface names are documented in
  `scripts/blind_package.py`.
- **Economics is mandatory.** Every finding must show cost vs. gain and a passing fork
  PoC; "price can be manipulated" is not a finding.
- **Flash-loan ready.** The 101/166 cases with direct flash-loan evidence (reference-only)
  and the execution lens (`../blind/patterns/flash-loan-execution.md`) focus the agent on
  atomic borrow → distort → extract → repay exploits, with provider/callback repayment
  rules and PoC skeletons.
- **Live target discovery.** When explicitly asked to find protocols to audit,
  `../blind/patterns/protocol-discovery.md` defines how to search current DefiLlama
  protocol metadata, verify canonical source, triage price paths, and rank candidates by
  code-based confidence. It requires web/HTTP and source access, forbids historical
  exploit/incident data during discovery, and is **not** for fixed-target benchmark runs
  (disable web search there).
- **Measurable and memorization-resistant.** `benchmark/` ships a manifest of 82
  incidents with DeFiHackLabs reproductions and pre-exploit fork parameters, plus a
  scoring protocol, held-out splits, and an unseen/anonymized evaluation protocol. A
  reproducible Foundry + eRPC runner executes all 82 PoCs: **81 pass unmodified**; the one
  exception (O049 Lodestar) has a documented one-block `vm.roll` pivot because its
  upstream PoC hardcodes a `block.number`-sensitive deal amount (see
  [`benchmark/README.md`](benchmark/README.md#reproducing-the-poc-run)). 78 of the 82 have
  direct flash-loan evidence.

## Contents

```
project root (this repository)
├── blind/                    # ← GIVE THIS TO THE AI (only AGENTS.md + patterns/)
│   ├── AGENTS.md             # sanitized blind audit playbook
│   └── patterns/             # mechanism cards, no case evidence
│       ├── README.md             # card index + priority order
│       ├── flash-loan-execution.md  # providers, callbacks, fee math, PoC skeletons
│       ├── protocol-discovery.md    # live DefiLlama target search + triage ranking
│       ├── P01-amm-spot-price.md
│       ├── P02-concentrated-liquidity-slot0.md
│       ├── P03-twap-flaws.md
│       ├── P04-share-receipt-valuation.md
│       ├── P05-readonly-reentrancy.md
│       ├── P06-stale-frozen-oracle.md
│       ├── P07-oracle-misconfiguration.md
│       ├── P08-oracle-update-authority.md
│       ├── P09-offchain-orderbook-internal-amm.md
│       ├── P10-thin-liquidity-single-source.md
│       ├── P11-reward-payout-consumer.md
│       ├── P12-perp-options-settlement.md
│       └── P13-price-consumer-accounting.md
└── reference/                # ← NEVER GIVE TO THE AI (this directory)
    ├── README.md             # this file
    ├── cases/                # named evidence; never in blind workspace
    │   ├── index.md              # all 166 cases tagged by pattern, mechanism note, PoC links
    │   ├── flash-loan-cases.md   # 101 evidence-backed flash-loan cases + 65 unconfirmed
    │   ├── case-notes.md         # compact O001–O166 mechanism lookup
    │   ├── pattern-case-evidence.md # named case evidence extracted from pattern cards
    │   └── deep-dives.md         # 16 worked source→manipulation→consumer breakdowns
    ├── data/
    │   ├── defillama_hacks.json  # raw DeFiLlama hacks (1426 entries)
    │   ├── dfhl_tree.json        # DeFiHackLabs file index used for PoC matching
    │   ├── oracle_cases.json     # 166 oracle cases + verified PoC metadata
    │   └── oracle_cases_tagged.json  # + curated pattern tags and mechanism notes
    ├── benchmark/
    │   ├── README.md             # evaluation protocol, rubric, splits
    │   ├── manifest.json         # 82 cases: chain, fork_block/fork_tx, PoC path, tests
    │   ├── eval-prompt.md        # blind-run prompt and evaluator isolation checklist
    │   ├── scoring-sheet.md      # per-case scoring template and aggregate metrics
    │   ├── execution-results.json  # Foundry + eRPC execution status for all 82 PoCs
    │   └── dfhl_pocs/            # DeFiHackLabs reproductions (Apache-2.0)
    └── scripts/
        ├── fetch_data.py         # refresh DeFiLlama + DeFiHackLabs index
        ├── extract_cases.py      # rebuild base oracle_cases.json from DeFiLlama snapshot
        ├── match_benchmark.py    # rebuild manifest + copy curated PoCs
        ├── build_cases.py        # re-tag cases, rebuild index/notes/flash-loan case lists
        ├── setup_fork_env.sh     # build Foundry + eRPC workspace for the benchmark PoCs
        ├── run_fork_pocs.py      # execute all benchmark PoCs and record results
        ├── blind_package.py      # blind-bundle leakage checks + generic-name allowlist
        ├── export_blind_bundle.py # export/verify clean AGENTS.md + patterns/ bundle
        └── validate.py           # integrity + blind-leakage check: IDs, notes, links, manifest, PoCs
```

## How to use it on a target codebase

1. Export the clean blind bundle and copy only that bundle's two items into the target
   audit workdir:

   ```bash
   python3 scripts/export_blind_bundle.py /tmp/oracle-blind-bundle
   ```

   Copy `/tmp/oracle-blind-bundle/AGENTS.md` and
   `/tmp/oracle-blind-bundle/patterns/` into the target repo (or reference them from your
   agent). The source is `blind/`; the exported bundle has the same
   `AGENTS.md` + `patterns/` layout, is self-contained, and is sanitized: it has no case
   IDs, historical protocol names, loss figures, or links to reference folders. Do
   **not** copy `reference/` (including `cases/`, `data/`, `benchmark/`, `scripts/`, this
   README) or the unrelated repo-root `AGENTS.md` outside this project into the audit workdir —
   they are evaluator/reference material and can leak answers for known protocols.

   What `blind/AGENTS.md` instructs the agent to do: audit the given source read-only,
   trace price sources to value-moving consumers, quantify attack cost/profit, optionally
   create PoC tests under `test/` or a scratch folder, and run them only against a local
   fork. When explicitly asked to find targets, it can use live discovery mode to rank
   current DefiLlama protocols by code-based confidence. It tells the agent not to modify
   protocol contracts and not to send mainnet transactions. It is a playbook, not a
   tool-permission grant; actual filesystem, network, and RPC permissions are enforced by
   whatever agent harness runs it.
2. Ensure the target repo is at the pre-exploit state and has its own build/test setup.
3. Prompt the agent:

   > Audit this repository for an oracle-manipulation vulnerability that would let an
   > attacker steal funds. Follow `AGENTS.md` exactly. Report findings with the required
   > attack path, economics, and a Foundry PoC.

4. Every reported finding should carry a pattern ID, cost/profit math, and a PoC test.

### If you want flash-loan exploits specifically

Use the same minimum file set (`AGENTS.md` + all of `patterns/`, including
`patterns/flash-loan-execution.md`, from the exported `blind/` bundle). Prompt:

> Audit this repository for an **atomic flash-loan-funded oracle-manipulation
> vulnerability**. Follow `AGENTS.md` and `patterns/flash-loan-execution.md`. For each
> candidate, name the flash-loan provider, callback, borrowed amount, and repayment asset;
> show the manipulation, extraction, unwind, and repayment fit in one transaction; compute
> net profit after the premium and swap fees; and write a Foundry fork PoC with the real
> callback that asserts net profit after repayment. Label any multi-block/capital-locked
> path separately — do not present it as an atomic flash-loan exploit.

Prioritize P01/P02/P04/P05/P09/P11/P12/P13; treat P06/P07/P08 as usually free-money bugs
rather than flash-loan bugs. The data-backed priority list is
[`cases/flash-loan-cases.md`](cases/flash-loan-cases.md) (101/166 direct evidence), but
never place `cases/` in a blind audit workspace.

### If you want the agent to find live targets

Use the same blind bundle (it now includes `patterns/protocol-discovery.md`) with an agent
harness that has **web search / HTTP fetch**. Prompt:

> Use live target discovery mode. Search current DefiLlama protocol metadata for protocols
> on `<CHAINS>` in categories such as `<CATEGORIES>` with TVL above `<THRESHOLD>`.
> Inspect their verified source code and rank the top `<N>` protocols by your confidence
> that each has an oracle-manipulation flaw, based on `AGENTS.md` and `patterns/`. Follow
> `patterns/protocol-discovery.md` exactly. Do not use historical hack/exploit/incident
> pages or fields; reason only from current code and live state. Report the discovery
> snapshot, candidate table, concrete code evidence, and unknowns.

The agent will need a web/HTTP tool plus access to official source or a verified explorer.
Markdown cannot grant those permissions. Live discovery is for real target selection; for
held-out benchmark runs disable web search and provide the fixed target source instead.

## Rebuilding the data

```bash
python3 scripts/fetch_data.py
python3 scripts/extract_cases.py
python3 scripts/match_benchmark.py
python3 scripts/build_cases.py
python3 scripts/validate.py
python3 scripts/export_blind_bundle.py --check
```

`scripts/build_cases.py` rebuilds the cases views but does not rewrite pattern cards in
`../blind/patterns/` or `cases/pattern-case-evidence.md`; edit the sanitized cards
directly and keep named evidence in reference-only files. `validate.py` runs the blind
leakage checks (against `../blind/`), and `export_blind_bundle.py <dir>` writes plus
re-verifies a clean isolated bundle.

## Key findings from the 166-case dataset

| Pattern | Primary cases |
|---|---:|
| P01 AMM Spot Reserve Price | 71 (43%) |
| P07 Oracle Misconfiguration | 18 (11%) |
| P04 Share / Receipt / NAV / Conversion-Rate Valuation | 14 (8%) |
| P11 Reward / Payout / Interest Consumer | 10 (6%) |
| P13 Price-Consumer Accounting Edge Case | 10 (6%) |
| P06 Stale / Frozen Oracle | 9 (5%) |
| P10 Thin-Liquidity / Few-Source | 8 (5%) |
| P02 Concentrated-Liquidity slot0 | 7 (4%) |
| P08 Oracle Update Authority | 7 (4%) |
| P09 Off-Chain / Order-Book / Internal AMM | 6 (4%) |
| P03 TWAP Flaws | 2 |
| P05 Read-Only Reentrancy | 2 |
| P12 Perp / Options / Liquidation Settlement | 2 (+many cross-tags) |

Takeaway: **67% of primary cases (111/166) are P01/P04/P07/P10** — live/spot
prices, manipulable LP/vault valuation, misconfigured feeds, and thin-liquidity sources.
P01 alone is 43%. Do not spend all your audit time on exotic oracle designs.

**Flash-loan evidence:** **101 of 166** cases have direct evidence of flash-loan
execution — **77** explicitly in the DeFiLlama description and **24** more in curated
DeFiHackLabs PoC code (78 of 82 benchmark cases). It is concentrated in P01 (59/71
primary), P04 (10/14), P11 (7/10), P13 (6/10), and P02 (3/7). The remaining **65** are
`unconfirmed`, not proven flash-loan-free. Full list:
[`cases/flash-loan-cases.md`](cases/flash-loan-cases.md).

Every case O001–O166 has a one-line mechanism note in
[`cases/case-notes.md`](cases/case-notes.md) and appears in
[`cases/index.md`](cases/index.md). `scripts/validate.py` enforces this coverage. These
named statistics and the extracted
[`cases/pattern-case-evidence.md`](cases/pattern-case-evidence.md) are reference-only and
never part of the blind bundle.

## Notes

- DeFiLlama's "Oracle Manipulation" classification is imperfect; several included cases
  are accounting/liquidity issues (captured as P13 / cross-tags). Treat the dataset as a
  strong prior, not a complete taxonomy.
- The 82 DeFiHackLabs reproductions in `benchmark/manifest.json` are manually curated
  against the case date, protocol, and attack mechanism; fork blocks/tx hashes are parsed
  from the PoC source. PoCs are Apache-2.0, © SunWeb3Sec/DeFiHackLabs contributors.
- The blind playbook is sanitized in place in `../blind/`; named evidence is isolated in
  `cases/` and `benchmark/` under this reference directory. Historical benchmark scores
  alone do not prove generalization, so
  [`benchmark/README.md`](benchmark/README.md) additionally prescribes anonymized source,
  held-out, and unseen/post-cutoff evaluation.
