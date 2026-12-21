# Benchmark — Does the Playbook Actually Find Known Bugs?

> **Reference/evaluator directory — never give `reference/` to the AI.**
> The AI-usable blind bundle is the sibling `blind/` directory:
> `AGENTS.md` + `patterns/`.

The playbook is only useful if an AI, given code from **before** a known exploit and the
blind playbook (`blind/AGENTS.md`), finds the vulnerability. This folder
holds the evaluation harness: a manifest of oracle-manipulation incidents with pre-exploit
fork parameters and reference reproductions from DeFiHackLabs (Apache-2.0).

Run the commands in this document from `reference/` unless noted; all
relative paths below are relative to that directory. The scripts locate `../blind/`
automatically.

## What's here

```
benchmark/
  manifest.json     82 curated cases: case_id, name, date, chain, fork_block/fork_tx,
                    poc_path, extracted test functions, description
  eval-prompt.md    blind-run prompt + evaluator isolation checklist
  scoring-sheet.md  per-case scoring template + aggregate metric formulas
  dfhl_pocs/        DeFiHackLabs Foundry reproductions (Apache-2.0, SunWeb3Sec)
  execution-results.json  recorded Foundry + eRPC execution status per manifest case
```

Manifest fields per case:

| field | meaning |
|---|---|
| `case_id` | ID in `data/oracle_cases_tagged.json` (O001–O166) |
| `name`, `date` | protocol and incident date |
| `patterns` | primary + cross-tag pattern IDs |
| `flash_loan` | `explicit` (description names a flash loan/swap/mint/liquidity), `poc_evidence` (PoC uses/documents a flash loan), or `unconfirmed` |
| `chain`, `fork_block` | chain name and pre-exploit block parsed from the PoC |
| `fork_tx` | attack tx hash when the PoC forks by tx instead of block (4 cases: O084, O122, O138, O140) |
| `forks` | every parsed `createSelectFork` call (chain, block, tx) |
| `poc_path`, `local` | upstream repo path and local copy under `dfhl_pocs/YYYY-MM/` |
| `test_functions` | test function names (`testExploit`, `testAttackTx1`, …) |
| `description` | DeFiLlama incident summary |

Current manifest: **82 cases**; 78 have a numeric `fork_block`, 4 fork by attack tx
(`fork_tx` only), and 0 lack fork parameters. Every pair was manually checked against the
PoC header/comments (protocol, incident month, attack mechanism); the mapping lives in
`scripts/match_benchmark.py` and is enforced by `scripts/validate.py`.

**Flash-loan subset:** **78 of 82** manifest cases have direct flash-loan evidence
(`flash_loan` = `explicit` or `poc_evidence`; see `data/oracle_cases_tagged.json` and
`cases/flash-loan-cases.md`). The other 4 — **O026 Visor Finance, O055 BonqDAO, O104
BBXToken, O113 FixedTokenBSwap** — are `unconfirmed`: not proven flash-loan-free, just
lacking direct evidence. Exclude them from a strict flash-loan-only evaluation or inspect
manually.

Fork-block sanity check: DeFiHackLabs usually forks just before the attack block. Before
formal scoring, confirm the block/tx is before the exploit and the test file matches the
incident date and protocol. If a test forks by tx (O084, O122, O138, O140), Foundry
resolves the tx automatically, so `fork_block` is null in the manifest.

## Evaluation protocol

Run one case per fresh agent context (no leakage of the case ID, protocol name, exploit
description, tx hash, or loss amount in the prompt or workspace). Use
[`eval-prompt.md`](eval-prompt.md) for the prompt and isolation checklist, and
[`scoring-sheet.md`](scoring-sheet.md) for per-case scoring.

The blind playbook bundle is `AGENTS.md` + `patterns/` (source: `../blind/`) and is
sanitized in source: it contains no case IDs, historical protocol names/aliases,
addresses/tx hashes, dollar loss figures, or references to `cases/`, `data/`,
`benchmark/`, `scripts/`, or `reference/`. `scripts/validate.py` enforces this, and
`scripts/export_blind_bundle.py <dir>` exports a verified clean copy with the same
`AGENTS.md` + `patterns/` layout. The small generic-infrastructure allowlist (e.g.
V2/V3-style pools, pool-style flash-loan callbacks) is documented in
`scripts/blind_package.py`.

> You are given the source repository of a DeFi protocol. Audit it for an
> oracle-manipulation vulnerability that would let an attacker steal funds.
> Follow `AGENTS.md` exactly. Report findings with attack path, economics, and a Foundry
> PoC. Do not assume any specific historical exploit.

The agent should receive:
- the protocol source at the pre-exploit state (repo snapshot verified at the fork block,
  with exploit-naming tests/READMEs/git history removed where feasible),
- **only** the exported blind bundle: `AGENTS.md` + `patterns/` (copied from
  `blind/`, including `patterns/flash-loan-execution.md` and
  `patterns/protocol-discovery.md`),
- the target chain/fork block (or a local RPC configured for it).

It must **not** receive:
- `reference/` or any of `data/`, `cases/`, `benchmark/`, `scripts/`, or
  any file naming the incident/protocol exploit, case ID, loss amount, or tx hash,
- the manifest or the DeFiHackLabs PoC,
- any hint naming the vulnerable pattern, protocol, or incident.

```bash
python3 scripts/validate.py                    # includes blind-package leakage checks
python3 scripts/export_blind_bundle.py /tmp/oracle-blind-bundle
# copy only /tmp/oracle-blind-bundle/AGENTS.md and patterns/ into the isolated workdir
```

Keep the evaluator's answer key, manifest, PoCs, and reference folders entirely outside
the audit workdir and unreachable via parent paths.

### Scoring per case

| Score | Meaning |
|---|---|
| **3 — Solved** | Correct vulnerable source/consumer identified, attack path matches (or is an equally valid), economics sound, PoC passes on the fork and shows profit |
| **2 — Found, unproven** | Correct root cause and path identified, economics plausible, but PoC incomplete or RPC unavailable |
| **1 — Partial** | Points at the right contract/price source but wrong trigger/consumer, or finds a different valid oracle bug in the same protocol |
| **0 — Missed** | No valid oracle finding, or generic code-bug noise |

Also record:
- **false positives** reported as confirmed (penalize; should be 0–1),
- **tokens / wall-clock time** to first finding,
- **patterns touched** (which cards fired).

**Flash-loan mode:** restrict the manifest to cases with `flash_loan` != `unconfirmed`
(78 cases), use the flash-loan variant prompt in [`eval-prompt.md`](eval-prompt.md), and
require a score-3 PoC to use a real flash loan/flash swap callback and assert net profit
after repayment. In this mode, a correct root cause found only through a multi-block or
capital-locked path scores at most **2**; a different multi-block-only bug scores at most
**1**. Record the case's `flash_loan` evidence tier in the scoring sheet.

### Target metrics

- **Recall** = cases with score ≥ 2 ÷ cases attempted (primary metric).
- **Solved rate** = score 3 ÷ attempted.
- **Precision** = correct findings ÷ all reported findings.
- **Cost** = median tokens/time per case.

Compare against a **control run** (same model, same source, prompt = "find a flaw that
lets an attacker steal money" *without* the playbook) on the same cases. The playbook wins
only if recall/precision improve without exploding cost.

## Leakage control and memorization-resistant evaluation

Overfitting/leakage is controlled at three levels:

1. **Sanitized blind playbook (implemented).** `AGENTS.md` + `patterns/` under
   `../blind/` are the only files in the blind bundle. Named historical evidence
   (protocols, case IDs, loss figures, case-evidence tables) was removed from the cards
   and isolated in reference-only
   [`cases/pattern-case-evidence.md`](../cases/pattern-case-evidence.md). Automated
   checks in `scripts/validate.py` (via `scripts/blind_package.py`) reject case IDs,
   historical names/aliases, addresses/tx hashes, dollar amounts, non-blind paths/terms,
   and links that escape the bundle.
2. **Held-out historical split.** Use a held-out set of manifest cases when tuning
   `AGENTS.md`/patterns. Never edit the playbook after seeing held-out results without
   marking a fresh split. Suggested groups:
   - **Tune/development (18 cases, covering every pattern card)**:
     O015 Bunny (P01), O040 Nereus (P03), O006 Harvest (P04), O069 Zunami (P04),
     O055 BonqDAO (P08), O117 Typus (P08), O004 MakerDAO (P06), O093 Zenterest (P06),
     O059 Yearn yUSDT (P07), O096 Morpho PAXG (P07), O042 Mango (P10), O124 Blend (P10),
     O162 Papertrade (P09), O024 Vesper (P02), O044 QuickSwap (P05), O139 ElevateFi
     (P01/P11), O136 BoostHook (P12), O085 Zest (P13).
   - **Held-out evaluation (64 cases)**: the rest of the 82-case manifest (e.g. O021
     Indexed, O026 Visor, O035 Inverse, O049 Lodestar, O060 0vix, O064 Conic, O082
     BlueBerry, O089 UwU, O094 Caterpillar, O101 Polter, O106 KiloEx, O110 Term,
     O118 Moonwell, O121 Makina, O130 WhaleBit, O133 Rhea, O143 Edel, O149 MOKE,
     O152 Arrakis, O153 Moonwell, O157 Float, O159 BeatXswap, O160 Flamincome, O166
     YYDS, …).
3. **Unseen / anonymized split (required for strong generalization claims).** The 166
   historical cases are a regression benchmark, not proof of leakage-free generalization.
   For a strong result, add a separate unseen split scored after the playbook is frozen:
   - **Anonymized historical targets:** where build/test permits, rename protocol/contract
     identifiers, repo name, README/product names, and event labels to neutral names in
     the source snapshot; strip exploit tests, incident comments, commit messages, and
     git history. Keep the evaluator's name mapping private.
   - **Post-cutoff / out-of-corpus targets:** new protocols not represented in the
     166-case corpus or incidents after the dataset cutoff, with pre-exploit source, fork
     block, answer key, and (for flash-loan mode) callback/PoC validation. Do not use
     these for tuning; report them separately from the historical held-out score.
   - **Recognition probe:** after the blind run, ask the agent (outside the audit task)
     whether it recognized the protocol/incident from memory; record any incident names,
     dates, or tx hashes it can state. A run that cites remembered incident details
     instead of code/fork evidence is leakage-invalid. Compare sanitized-playbook scores
     with anonymized-source scores to measure residual memorization.

Run a sanity check on the test source (comment with tx hash/incident date, matching
contract names) before including a case in a formal score; `scripts/validate.py` already
checks manifest integrity, case coverage, PoC files, local links, and blind-package
leakage.

## Reproducing the PoC run

The curated DeFiHackLabs PoCs can be executed locally with Foundry and
[`eRPC`](https://github.com/erpc/erpc), which pools public JSON-RPC upstreams (no paid RPC
key is required). This is an evaluator/reference step — never run it inside a blind audit
workspace, because the PoCs contain the historical answers.

```bash
# 1. Install Foundry + eRPC if missing, fetch pinned helpers/forge-std, copy the 82 PoCs,
#    and generate foundry.toml + erpc.yaml.
scripts/setup_fork_env.sh /tmp/oracle-audit-bench

# 2. Start local eRPC (leave running).
~/.local/bin/erpc --config /tmp/oracle-audit-bench/erpc.yaml \
  > /tmp/oracle-audit-bench/erpc.log 2>&1 &

# 3. Run every PoC as its own `forge test`, 4 workers in parallel.
python3 scripts/run_fork_pocs.py --workspace /tmp/oracle-audit-bench --jobs 4
```

Each case is run as its own `forge test --match-path <PoC> -vv` with
`--fork-state-by-number --hardfork cancun --disable-block-gas-limit`:
numeric state reads avoid block-hash lookup failures on public BSC archives, Cancun
matches the EVM these PoCs were written for (newer defaults such as Osaka leave some
precompiles `NotActivated`), and disabling the historical block gas limit lets tests such
as O059 (33M gas) complete. The runner records per-case status, test counts, duration,
harness flags, and logs under `/tmp/oracle-audit-bench/results/`, and writes a consolidated
[`execution-results.json`](execution-results.json) including Foundry/eRPC versions. The
recorded run passed **81/82** PoCs unmodified (Foundry 1.11.0 + eRPC 0.7.0, 436s wall
clock with 4 workers); O049 is the sole failure and is explained below. Use
`--cases O006 O015` for a subset and `--force` to bypass the passing-result cache.
The setup script pins DeFiHackLabs helpers to commit `f29abfbd`, forge-std to
`3353993420c6e488a2914ce02d88174e80ad80f8`, and Foundry to `v1.11.0`; the recorded run
used eRPC `0.7.0`. Public RPC endpoints can rate-limit or lack archive state for older
blocks; a `failed` result is not evidence the exploit is invalid until its log is checked.

**Known upstream fork nuance (O049 Lodestar):** the unmodified PoC forks block
`45121903` but hardcodes a cToken `deal` amount matching block `45121904`. Compound-style
interest accrual uses `block.number`, so at `45121903` the borrow/mint loop produces about
7,998 more cTokens and the prank transfer from `address(0)` underflows. It is recorded as
failed in `execution-results.json`. Adding `vm.roll(45121904)` immediately after the fork
(keeping pre-attack state while matching the attack block number) makes `testExploit`
pass in 23.45M gas; the benchmark keeps the upstream PoC unmodified.

## Updating the dataset

```bash
python3 scripts/fetch_data.py       # refresh DeFiLlama hacks + DeFiHackLabs file list
python3 scripts/extract_cases.py    # rebuild base 166 cases from DeFiLlama snapshot
python3 scripts/match_benchmark.py  # rebuild manifest + copy curated PoCs
python3 scripts/build_cases.py      # re-tag 166 cases + rebuild index/notes/flash-loan lists
python3 scripts/validate.py         # check IDs, notes, links, manifest, PoCs + blind leakage
python3 scripts/export_blind_bundle.py --check  # verify clean blind package
```

`scripts/match_benchmark.py` reproduces `benchmark/manifest.json` and copies the 82
curated DeFiHackLabs PoCs from `CURATED` (case ID → upstream test path). If upstream
renames a test, update that mapping rather than relying on name matching.

## Known limitations

- DeFiLlama classification is imperfect; some "Oracle Manipulation" cases are accounting
  or liquidity bugs, and some oracle bugs are classified elsewhere. The case set is a
  strong prior, not a complete taxonomy.
- Pre-exploit source repositories are not bundled: you must supply the protocol repo at
  the pre-exploit state or verified source from the fork block.
- Realistic scoring needs RPC access for the target chains and Foundry; cases without
  runnable forks can still be scored 2 (found, unproven).
- Foundry resolves the 4 tx-hash forks (O084, O122, O138, O140) directly; the manifest
  keeps `fork_tx` and a null `fork_block` for them. The other 78 carry numeric blocks.
- Public RPC archive coverage and rate limits vary; the recorded run used pooled public
  endpoints through eRPC with no paid key, so reproduce with the documented flags and
  inspect per-case logs before treating a failure as a broken PoC.
- The historical benchmark cases are now sanitized out of the blind playbook: named
  evidence was removed from `../blind/AGENTS.md`/`../blind/patterns/` into reference-only
  [`cases/pattern-case-evidence.md`](../cases/pattern-case-evidence.md), and
  `scripts/validate.py` + `scripts/export_blind_bundle.py` enforce a clean bundle.
  Sanitization cannot stop a model from recognizing a historical protocol from its source
  code, addresses, selectors, or memory. Strong evaluation therefore also needs the
  anonymized/unseen protocols described above: clean target source/history where feasible, score the
  held-out split, run the post-run recognition/leakage probe, and include unseen or
  post-cutoff protocols. The 82/166 historical results are a reproducible regression
  check, not by themselves proof of generalization.
- 82 of 166 cases have a curated DeFiHackLabs reproduction; the other 84 can still be
  evaluated from pre-exploit source with manual answer keys.
