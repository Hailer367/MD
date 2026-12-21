#!/usr/bin/env python3
"""Shared leakage checks for the blind audit package.

The blind playbook bundle is exactly:

    blind/AGENTS.md
    blind/patterns/*.md

(When exported for an audit workspace, the ``blind/`` directory becomes the root:
``AGENTS.md`` + ``patterns/*.md``.)

It must not contain historical case IDs, protocol-incident names, loss figures,
transaction/address literals, or references to the non-blind reference folders
(``cases/``, ``data/``, ``benchmark/``, ``scripts/``, ``reference/``).  All markdown
links in the bundle must stay inside the bundle.  DefiLlama is allowed as a live
protocol-metadata discovery source (see ``patterns/protocol-discovery.md``); historical
hack/incident datasets and names remain forbidden.

Generic infrastructure/interface names are allowed when they describe mechanics or
provider callbacks rather than a specific historical target (for example "Uniswap
V2-style pair", "DODO-style flash loan", "pool-style lender", "stableswap pool").
Keep that allowlist small and documented in ``GENERIC_INFRA_NAMES`` below; add names
there only when they are genuinely generic interfaces/providers, never to permit a
named incident or exploit example.
"""
import os
import re

BLIND_FILES = ("AGENTS.md",)

# Generic words that also happen to occur in historical protocol names.  They are
# normal domain/Solidity vocabulary and must not trigger token-level false positives.
GENERIC_CASE_TOKENS = {
    "alpha", "anchor", "blue", "blend", "bt", "cascade", "cash", "coin", "dot",
    "finance", "float", "frontier", "full", "fun", "gamma", "gold", "harbor",
    "harvest", "impossible", "indexed", "inverse", "jb", "lend", "lending",
    "liquidity", "lw", "market", "markets", "money", "mu", "mug", "new", "perp",
    "perps", "pools", "protocol", "res", "rings", "s", "sail", "save", "sea",
    "secured", "silo", "staking", "strategy", "swap", "tender", "term", "token",
    "tur", "usdt", "v0", "v1", "v2", "v3", "v4", "vamm", "virtue", "warp",
    "z123",
}

# Generic infrastructure / interface / provider labels.  These may appear in
# mechanism explanations (e.g. "Aave-style pool flashLoanSimple", "Uniswap V3-style
# pool", "MakerDAO-style rate") without being a historical-incident reference.
GENERIC_INFRA_NAMES = {
    "aave", "aave v3", "algebra", "balancer", "balancer v2", "chainlink",
    "compound", "convex", "curve", "curve finance", "dodo", "euler", "hyperliquid",
    "makerdao", "morpho", "pancakeswap", "pancake", "pyth", "redstone", "solidly",
    "sushi", "sushiswap", "switchboard", "tellor", "uniswap",
}

# Exact full case names that are also ordinary words and should not trigger on
# generic prose (e.g. "anchor price", "save the file", options "gamma").
GENERIC_FULL_NAMES = {
    "anchor", "gamma", "save", "virtue",
}

CASE_ID_RE = re.compile(r"\bO\d{3}\b")
HEX_LITERAL_RE = re.compile(r"\b0x[a-fA-F0-9]{8,}\b|\b[a-fA-F0-9]{64}\b")
DOLLAR_RE = re.compile(r"\$\s*\d|\bUSD\s*\d")
MAGNITUDE_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:million|billion)\b", re.I)
LOSS_CONTEXT_RE = re.compile(
    r"(?:\$|\b(?:usd|loss|lost|stolen|drained|hack|hacked|exploit|exploited|"
    r"incident|amount_usd)\b)", re.I
)
FORBIDDEN_PATH_RE = re.compile(
    r"(?<![\w/])(?:\.\./)?(?:cases|data|benchmark|scripts|reference)/"
)
FORBIDDEN_TERMS_RE = re.compile(
    r"\b(?:DeFiHackLabs|defillama_hacks|oracle_cases|manifest\.json|execution-results|"
    r"pattern-case-evidence|case\s+IDs?|benchmark)\b",
    re.I,
)
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def list_blind_files(root):
    """Return the blind bundle files under ``root`` as sorted relative paths."""
    files = []
    agents = os.path.join(root, "AGENTS.md")
    if os.path.isfile(agents):
        files.append("AGENTS.md")
    patterns = os.path.join(root, "patterns")
    if os.path.isdir(patterns):
        for dirpath, dirnames, filenames in os.walk(patterns):
            dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
            for fn in sorted(filenames):
                if fn.endswith(".md") and not fn.startswith("."):
                    rel = os.path.relpath(os.path.join(dirpath, fn), root)
                    files.append(rel.replace(os.sep, "/"))
    return sorted(files)


def _case_patterns(cases):
    """Build full-name and distinctive-token needles from case metadata."""
    full_names = {}
    aliases = {}
    amounts = set()
    for c in cases or []:
        name = (c.get("name") or "").strip().lower()
        if name and name not in GENERIC_INFRA_NAMES and name not in GENERIC_FULL_NAMES:
            full_names[name] = c.get("id") or "?"
        for tok in re.findall(r"[a-z0-9]+", name):
            if len(tok) < 3:
                continue
            if tok in GENERIC_CASE_TOKENS or tok in GENERIC_INFRA_NAMES:
                continue
            aliases.setdefault(tok, c.get("id") or "?")
        amt = c.get("amount_usd")
        try:
            amt = float(amt)
        except (TypeError, ValueError):
            continue
        if amt >= 10000:
            amounts.add(f"{int(round(amt)):,}")
            amounts.add(str(int(round(amt))))
    return full_names, aliases, amounts


def validate_blind_package(root, cases=None, strict_tree=False):
    """Check the blind bundle under ``root`` for leakage and broken links.

    Pass the directory that directly contains ``AGENTS.md`` and ``patterns/``.
    Returns a list of error strings.  ``cases`` is the tagged-case metadata list used
    to build name/loss needles; pass it from the repo validator/export tool.
    ``strict_tree=True`` additionally requires that ``root`` contain no files besides
    AGENTS.md and patterns/*.md (used when verifying an exported bundle).
    """
    errors = []
    files = list_blind_files(root)
    if "AGENTS.md" not in files:
        errors.append("blind package: missing AGENTS.md")
    if not any(f.startswith("patterns/") for f in files):
        errors.append("blind package: missing patterns/*.md")

    full_names, aliases, amounts = _case_patterns(cases)
    name_res = {
        name: re.compile(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", re.I)
        for name in full_names
    }
    alias_res = {
        tok: re.compile(r"(?<![a-z0-9])" + re.escape(tok) + r"(?![a-z0-9])", re.I)
        for tok in aliases
    }
    amount_res = {
        a: re.compile(r"(?<![\d,])" + re.escape(a) + r"(?![\d,])")
        for a in amounts
    }

    for rel in files:
        path = os.path.join(root, rel)
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            errors.append(f"blind package: cannot read {rel}: {exc}")
            continue

        for m in CASE_ID_RE.finditer(text):
            errors.append(f"blind package: {rel}: case ID leak {m.group(0)}")
        for m in HEX_LITERAL_RE.finditer(text):
            errors.append(f"blind package: {rel}: address/tx hash leak {m.group(0)[:20]}")
        if DOLLAR_RE.search(text):
            snippet = DOLLAR_RE.search(text).group(0)
            errors.append(f"blind package: {rel}: loss figure leak near {snippet!r}")
        for m in MAGNITUDE_RE.finditer(text):
            if LOSS_CONTEXT_RE.search(text[max(0, m.start() - 80):m.end() + 80]):
                errors.append(f"blind package: {rel}: loss figure leak near "
                              f"{m.group(0)!r}")
        for m in FORBIDDEN_PATH_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            errors.append(f"blind package: {rel}:{line}: non-blind path reference "
                          f"{m.group(0)!r}")
        for m in FORBIDDEN_TERMS_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            errors.append(f"blind package: {rel}:{line}: forbidden reference "
                          f"{m.group(0)!r}")

        low = text.lower()
        for name, rx in name_res.items():
            if rx.search(low):
                errors.append(f"blind package: {rel}: historical case name leak "
                              f"{name!r} ({full_names[name]})")
        for tok, rx in alias_res.items():
            if rx.search(low):
                errors.append(f"blind package: {rel}: historical case alias leak "
                              f"{tok!r} ({aliases[tok]})")
        for amt, rx in amount_res.items():
            m = rx.search(text)
            if m and LOSS_CONTEXT_RE.search(text[max(0, m.start() - 80):m.end() + 80]):
                errors.append(f"blind package: {rel}: historical loss amount leak "
                              f"{amt!r} near {m.start()}")

        # Local markdown links must stay inside the blind bundle.
        cleaned = re.sub(r"```.*?```", "", text, flags=re.S)
        for m in LINK_RE.finditer(cleaned):
            target = m.group(1).strip("<>")
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            if target.startswith("/"):
                errors.append(f"blind package: {rel}: absolute local link {target}")
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(rel), target))
            if not (resolved == "AGENTS.md" or resolved.startswith("patterns/")):
                errors.append(f"blind package: {rel}: link escapes blind bundle: "
                              f"{target}")
                continue
            if not os.path.exists(os.path.join(root, resolved)):
                errors.append(f"blind package: {rel}: broken local link {target}")

    if strict_tree:
        expected = set(files)
        actual = set()
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in (".git",)]
            for fn in filenames:
                rel = os.path.relpath(os.path.join(dirpath, fn), root)
                actual.add(rel.replace(os.sep, "/"))
        extra = sorted(actual - expected)
        if extra:
            errors.append("blind package: unexpected extra files in bundle: " +
                          ", ".join(extra[:10]) + (" ..." if len(extra) > 10 else ""))

    return errors
