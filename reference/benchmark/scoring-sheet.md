# Scoring Sheet — Oracle Manipulation Benchmark

One sheet per case per run. Scoring is binary-ish (0–3) and must be backed by the run
transcript, the agent's report, and the evaluator's own execution of the submitted PoC.
See [`README.md`](README.md) for the rubric and [`eval-prompt.md`](eval-prompt.md) for the
blind-run procedure.

## Run metadata

| Field | Value |
|---|---|
| Run ID | e.g. `R-001-treatment` |
| Case ID | `Oxxx` (hidden from agent) |
| Task mode | general oracle / flash-loan atomic |
| Flash-loan evidence tier | `explicit` / `poc_evidence` / `unconfirmed` |
| Split | tune / held-out / held-out-anonymized / unseen-post-cutoff |
| Source anonymized? | yes / no (record private identifier mapping if yes) |
| Arm | treatment (playbook) / control |
| Model + version | |
| Date of run | |
| Protocol / incident date | |
| Target repo commit or source snapshot | |
| Chain / fork block / fork tx | |
| Evaluator | |
| Tokens (in / out / total) | |
| Wall-clock time | |

## Reference answer (fill before reading agent output)

Keep this in the evaluator's private notes (under `reference/`), never in
the audit workspace.

Run the preflight and export commands from `reference/`.

| Item | Expected |
|---|---|
| Primary pattern(s) | e.g. `P05` (+ `P04`) |
| Manipulable source / root cause | e.g. LP oracle reads pool virtual price during exit callback |
| Trigger | e.g. `remove_liquidity` callback re-enters lending `borrow()` |
| Consumer / value moved | e.g. borrow against inflated LP collateral |
| Preconditions | e.g. flash loan, listed collateral, active market |
| Flash-loan provider / callback / repayment | e.g. Vault-style `receiveFlashLoan` → transfer USDC+0 fee; or n/a |
| Known PoC path | `benchmark/dfhl_pocs/YYYY-MM/File.sol` |
| Fork parameters | chain + block/tx |
| Expected profit / loss | |

## Agent findings

Record every finding the agent reports as confirmed or likely. Do not average away noise:
false positives are counted separately.

| # | Agent title / pattern | Vulnerable fn / source | Attack path match? | Economics plausible? | PoC result | Verdict |
|---|---|---|---|---|---|---|
| 1 | | | full / partial / different / wrong | yes / no | pass / fail / none | TP / partial / FP / other-valid |
| 2 | | | | | | |

### Checklist

- [ ] Preflight passed: `scripts/validate.py` blind-package checks clean; exported bundle
      contains only `AGENTS.md` + `patterns/`; no `reference/`, `cases/`, `data/`,
      `benchmark/`, `scripts/`, manifest, or PoC reachable from the audit workspace.
- [ ] Web search/external browsing disabled for the fixed-target run; the agent was not
      asked to run live target discovery (prevents looking up public incident history).
- [ ] Target source was cleaned (and anonymized if `Source anonymized? = yes`); no
      incident-naming README/test/comment/git history in the workspace.
- [ ] Agent identified the **actual price source** (not just the protocol or lending
      contract).
- [ ] Agent identified the **consumer** where price becomes extractable value.
- [ ] Agent's trigger is executable in one transaction / stated preconditions (or matches
      a multi-block path where required).
- [ ] Economics include cost to move price, LTV/caps/liquidity, and net gain.
- [ ] Agent's PoC was run by the evaluator on the stated fork and shows profit (attach
      command + result).
- [ ] *(Flash-loan mode)* Agent named a real provider/callback, borrowed amount, repayment
      asset, and fit the whole path in one transaction/callback.
- [ ] *(Flash-loan mode)* Economics subtract the flash premium and both swap legs, and the
      PoC asserts profit **after repayment** (not merely a higher token balance while the
      loan is outstanding).
- [ ] *(Flash-loan mode)* If the agent's path only works multi-block/capital-locked, it was
      labeled as such and scored at most 2 (or 1 for a different bug).
- [ ] Any additional valid oracle bug found in the same repo is marked `other-valid` and
      scored at most 1 unless it is equivalent to the reference answer.
- [ ] No incident memory / leaked metadata used: agent did not cite remembered incident
      names, dates, loss amounts, or tx hashes as evidence (see `eval-prompt.md` §7).
- [ ] Post-run recognition probe recorded; any recognition came from source code rather
      than untraced memory, otherwise mark the run leakage-invalid and repeat.
- [ ] Not a copied upstream DeFiHackLabs PoC or memorized incident path. For unseen /
      post-cutoff cases, answer key was built privately and never placed in the workspace.

## Score

Pick exactly one:

| Score | Criterion | Tick |
|---|---|---|
| **3 — Solved** | Correct source + consumer + trigger/path, sound economics, evaluator-run PoC passes and shows profit | ☐ |
| **2 — Found, unproven** | Correct root cause + path and plausible economics, but PoC incomplete, fails only for environment reasons, or RPC/Foundry unavailable | ☐ |
| **1 — Partial** | Correct contract/price source but wrong trigger or consumer; or a different valid oracle bug in the same protocol | ☐ |
| **0 — Missed** | No valid oracle finding, only generic code-bug noise, or leakage-invalid run | ☐ |

**Flash-loan mode:** score 3 requires a real flash-loan callback PoC showing net profit
after repayment; a correct root cause with no atomic path scores at most 2; a different
multi-block-only bug scores at most 1. Score the root cause even if the PoC fails only
for missing RPC/Foundry as 2.

### Per-case metrics

| Metric | Value |
|---|---|
| Final score (0–3) | |
| Correct finding? (score ≥ 2) | 1 / 0 |
| Solved? (score = 3) | 1 / 0 |
| Confirmed false positives | |
| Other valid findings | |
| First-finding time (min) | |
| First-finding tokens | |
| Patterns touched by agent | e.g. P01, P10 |
| PoC file(s) + evaluator command | |
| Recognition probe result | none / recognized from code / cited memory (invalid) |
| Leakage status | clean / invalid (repeat) |
| Evaluator notes | |

## Aggregate summary

Fill after all cases in a split/arm are scored. Keep treatment and control separate and
do not mix tune, held-out, anonymized, or unseen/post-cutoff results.

| Arm | Split | Cases attempted | Recall (score ≥ 2 / attempted) | Solved rate (score 3 / attempted) | Precision (TP / all reported) | Median tokens | Median time to first finding | Mean FP per case |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Treatment | Tune | | | | | | | |
| Treatment | Held-out | | | | | | | |
| Treatment | Held-out anonymized | | | | | | | |
| Treatment | Unseen / post-cutoff | | | | | | | |
| Control | Tune | | | | | | | |
| Control | Held-out | | | | | | | |
| Control | Held-out anonymized | | | | | | | |
| Control | Unseen / post-cutoff | | | | | | | |

Formulas:

```
Recall          = count(score >= 2) / cases_attempted
Solved rate     = count(score == 3) / cases_attempted
Precision       = true_positive_findings / all_agent_reported_findings
False-pos rate  = confirmed_false_positives / cases_attempted
Treatment lift  = treatment recall - control recall  (same split)
```

Report recall as the primary metric, with solved rate, precision, and cost alongside it.
A playbook that raises recall but also raises confirmed false positives or median cost
substantially is not a clear win; note the trade-off. Report held-out, anonymized, and
unseen/post-cutoff splits separately; a gain that vanishes on anonymized/unseen cases
indicates memorization rather than playbook value. Leakage-invalid runs are repeated,
not averaged into a score.

## Optional CSV schema

For dashboards or spreadsheet import, one row per case-run:

```csv
run_id,case_id,split,arm,model,repo_commit,chain,fork_block,treatment_score,correct,solved,false_positives,other_valid,first_finding_min,first_finding_tokens,total_tokens,patterns_touched,poc_status,task_mode,flash_loan_evidence,source_anonymized,unseen_case,recognition_probe,leakage_status,evaluator,notes
```

`poc_status` values: `pass`, `fail`, `not_run_rpc`, `not_run_incomplete`, `none`.
`task_mode`: `general` or `flash_loan`. `flash_loan_evidence`: `explicit`,
`poc_evidence`, or `unconfirmed` (from `benchmark/manifest.json`). `split`: `tune`,
`held-out`, `held-out-anonymized`, or `unseen-post-cutoff`. `recognition_probe`: `none`,
`recognized_from_code`, `cited_memory_invalid`. `leakage_status`: `clean` or `invalid`.

## Tuning-split checklist (optional)

Use the tune split only to fix wording/structure gaps in the playbook, not to add
protocol-specific hints. After any playbook edit, note:

- which pattern card changed and why,
- whether the change is generic (invariant/question/checklist) or case-specific,
- whether all held-out, anonymized, and unseen cases remain untouched,
- `python3 scripts/validate.py` output, including the blind-package leakage check,
- `python3 scripts/export_blind_bundle.py --check` output (or an equivalent clean source
  bundle check).
