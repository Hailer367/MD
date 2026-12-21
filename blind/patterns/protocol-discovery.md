# Live Protocol Discovery & Triage

Use this guide only when the user explicitly asks you to **find or select protocols to
audit** — for example, "search DefiLlama for protocols you are most confident have an
oracle-manipulation flaw." If the user gives you a specific repository or codebase, audit
that target instead and do not browse for other protocols.

Discovery produces a **ranked candidate list**. It does not prove a vulnerability.
Confirmed findings still require the economics and PoC procedure in [`../AGENTS.md`](../AGENTS.md).

## Prerequisites

- Live discovery needs a **web search or HTTP-fetch tool** to read current DefiLlama data,
  protocol docs, and source/explorer pages. It also needs a way to read the candidate's
  source code (official repository, verified explorer source, or a local checkout).
- Full confirmation later needs the usual build/test environment and, for fork proofs, an
  RPC provider. A public explorer read is enough for triage; it is not a fork test.
- These Markdown instructions cannot grant network, filesystem, RPC, or shell permissions.
  If your tools cannot browse or fetch the web, say so plainly and ask the user for a
  protocol list, repository URLs, or source snapshots. Never invent live data.
- Never send transactions or touch real funds. Discovery is read-only.

## Blind discovery rules

1. **Use current data only.** Read live protocol metadata, official docs, verified source
   code, and live on-chain read state.
2. **Never use historical exploit evidence for target selection.** Do not open or query
   hack/exploit/incident/loss pages, post-mortems, exploit databases, or API endpoints
   dedicated to historical incidents. Do not search for `<protocol> hack`,
   `<protocol> exploit`, `<protocol> oracle manipulation`, or similar queries. If a
   metadata response or web result contains a `hacks` field or historical incident
   details, ignore it completely. Reason from the current code.
3. **Do not rely on remembered incident names, dates, transaction hashes, or loss
   figures.** They are not evidence and must not influence the ranking.
4. **Record what was actually fetched.** Include the UTC time, endpoint/URLs, filters,
   and any missing fields. Do not call a result "live" unless you actually fetched it.
5. **Do not present a triage candidate as a confirmed finding.** Confidence means "worth
   a full audit first," not "exploitable."

## Stage 1 — Build the candidate universe from DefiLlama

If you have HTTP access, fetch the current public protocol list:

`https://api.llama.fi/protocols`

If you only have browser/search access, use DefiLlama's current protocol pages and record
the page URLs you used. Prefer the protocol list response over per-protocol detail pages:
use only current metadata fields such as `name`, `slug`, `category`, `chains`, `tvl`,
`url`, `description`, `listedAt`, and `oraclesBreakdown`. Field names can change over
time — inspect the live response and adapt. Ignore historical exploit fields such as
`hacks`.

The protocol list is large. Filter it with a local script/tool when available; do not
paste the entire response into context. If you only have browser/search access, narrow by
category, chain, and TVL first and record the URLs you actually inspected.

Apply the user's scope, or ask if it is unclear:

- **Chains:** filter to the requested chain(s), or prefer chains with accessible verified
  source and usable read state.
- **Price-consuming categories:** prioritize categories where a wrong price moves value.
  Current examples include `Lending`, `CDP`, `Derivatives`, `Yield`, `Yield Aggregator`,
  `Liquid Staking`, `RWA`, `Algo-Stables`, `Dexs`, `Liquidity Manager`, and
  `Risk Curators`. Use the exact category strings returned by the live response and
  include analogous categories.
- **Oracle signal:** a non-empty `oraclesBreakdown` is a positive signal that the protocol
  uses price sources. Its absence does **not** prove there is no oracle — inspect code or
  lower its priority, do not auto-exclude it.
- **TVL filter:** respect any user-provided threshold or range. Otherwise prefer
  protocols with meaningful live TVL and skip zero/missing TVL unless specifically asked.
  TVL is only a screening metric, not extractable value or proof of a flaw.
- **Auditable scope:** prefer candidates with verified, accessible source and a narrow
  price path. For very large multi-chain protocols, select one chain/market/version to
  inspect first rather than trying to cover everything. Do not sort only by highest TVL —
  include focused or newer protocols across TVL bands when their source is accessible;
  high TVL does not imply a flaw, and low TVL does not rule one out.
- **Output size:** use the user's requested count; otherwise shortlist roughly 15–30
  metadata candidates for code triage, inspect enough to return about five to ten ranked
  candidates, and stop when the tool/time budget is reached. Never claim a candidate is
  code-verified when only metadata was checked.

## Stage 2 — Code triage and confidence ranking

For each shortlisted candidate, inspect the actual code before assigning High confidence:

1. **Verify canonical source.** Start from the protocol's official website/docs (`url` and
   links from it). Find the official repository or verified block-explorer source for the
   target chain. Cross-check contract addresses against official docs or the explorer. Do
   not assume a random fork, copied repo, or similarly named deployment is the protocol.
2. **Find the price consumer.** Use the grep seeds in [`../AGENTS.md`](../AGENTS.md) to
   locate functions where price changes money movement: borrow/withdraw, liquidation,
   mint/redeem, reward/payout, perp/option settlement, LP valuation, and similar paths.
3. **Trace the price source.** Follow the source through adapters/wrappers to its real
   origin. Mark the matching pattern ID(s) from `P01`–`P13` by **invariant**, not by symbol
   name.
4. **Check the gates.**
   - **Reachability:** can an unprivileged user reach the path? Is the asset/market live,
     not paused, and not admin-only?
   - **Manipulability or error path:** can the source be moved, frozen, misconfigured, or
     written by the attacker (or is it already wrong for a reachable asset)?
   - **Guard:** is there an independent oracle, deviation bound, long TWAP, cap, cooldown,
     timelock, or liquidity floor that blocks exploitation?
   - **Value:** does the consumer control enough live liquidity to make extraction
     interesting after costs?
   - **Economics and timing:** is there a plausible cost-vs-gain path, and is it atomic or
     does it require multi-block exposure?
5. **Record evidence.** Note file/function/line references (or explorer URLs) for the
   source, consumer, and guard, plus what you could not verify.

### Confidence levels

- **High** — verified source shows an accessible source → consumer → value path that
  violates a card invariant; no obvious hard blocker appears in the code or live state;
  and the economic hypothesis is plausible. Only the full economics and fork PoC remain.
  For configuration/authority bugs, High requires a reachable wrong-config, writer, or
  signer path.
- **Medium** — a credible pattern match and consumer exist, but one key fact is unverified
  (for example, unclear source depth, missing guard/config detail, partial source, or
  uncertain reachability).
- **Low** — metadata-only signal, source unavailable/unverified, or an obvious guard
  blocks the path.

Confidence measures **how strongly the code matches an exploitable mechanism**, not
potential TVL impact. Report those separately. Never promote a protocol to High because it
is famous or has large TVL.

### Ranking

1. High before Medium before Low.
2. Within the same confidence: more independent pattern matches, permissionless
   reachability, a simpler direct price path, and larger extractable liquidity break ties.
3. If a flash-loan-focused audit was requested, label whether the path looks atomically
   feasible and apply the flash-loan kill criteria in
   [`flash-loan-execution.md`](flash-loan-execution.md). Do not force a flash-loan story
   onto a stale-feed, configuration, or authority bug.

## Report template

Return the discovery snapshot, then the ranked table (or a short per-candidate list if a
table is awkward):

```markdown
## Discovery snapshot
- UTC time:
- Live source(s) / endpoint(s):
- Filters and scope:
- Fields missing or unverified:

| Rank | Protocol (slug) | Chain(s) | Live TVL | Category | Oracle metadata | Source verified? | Pattern(s) | Code evidence | Unknowns / blockers | Confidence |
|---|---|---|---|---|---|---|---|---|---|---|
```

For each High or Medium candidate, add a short paragraph explaining **why it ranks
there**, the concrete code path, and what evidence would confirm or downgrade it.

If no candidate reaches High confidence, say so. Ask for repository access, a source
snapshot, or an RPC only if it would materially improve the ranking; never lower the
evidence bar or fabricate code details.

## Handoff to the full audit

After the user picks the candidate(s), run the normal procedure in
[`../AGENTS.md`](../AGENTS.md): inventory, source → consumer mapping, configuration/
freshness/authority checks, economics, false-positive kill questions, and a local-fork
PoC. Discovery ranking alone is never a confirmed finding.
