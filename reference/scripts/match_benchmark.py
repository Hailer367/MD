#!/usr/bin/env python3
"""Attach verified DeFiHackLabs reproductions to oracle cases and build the benchmark.

Curated: every case_id -> upstream test path below was checked manually against the test
source (protocol, attack mechanism, incident month). Matching is no longer heuristic.

Usage: python3 scripts/match_benchmark.py
Requires: data/oracle_cases.json, data/dfhl_tree.json
Writes:   data/oracle_cases.json (poc fields, flash_loan evidence tier),
          benchmark/manifest.json,
          benchmark/dfhl_pocs/<YYYY-MM>/<file>.sol (copied from upstream, Apache-2.0)
"""
import json, os, re, urllib.request, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from build_cases import PRIMARY, TAGS, flash_loan_evidence  # noqa: E402
RAW = "https://raw.githubusercontent.com/SunWeb3Sec/DeFiHackLabs/main/"

# Curated mapping: case ID -> upstream path (src/test/YYYY-MM/Name.sol).
CURATED = {
    "O006": "src/test/2020-10/HarvestFinance_exp.sol",
    "O010": "src/test/2021-02/Yearn_ydai_exp.sol",
    "O015": "src/test/2021-05/PancakeBunny_exp.sol",
    "O021": "src/test/2021-10/IndexedFinance_exp.sol",
    "O023": "src/test/2021-10/Cream_2_exp.sol",
    "O025": "src/test/2021-11/Ploutoz_exp.sol",
    "O026": "src/test/2021-12/Visor_exp.sol",
    "O030": "src/test/2022-04/Elephant_Money_exp.sol",
    "O031": "src/test/2022-04/deus_exp.sol",
    "O035": "src/test/2022-06/InverseFinance_exp.sol",
    "O037": "src/test/2022-07/SpaceGodzilla_exp.sol",
    "O039": "src/test/2022-08/EGD_Finance_exp.sol",
    "O040": "src/test/2022-09/NXUSD_exp.sol",
    "O041": "src/test/2022-10/RES_exp.sol",
    "O044": "src/test/2022-10/Market_exp.sol",
    "O047": "src/test/2022-12/APC_exp.sol",
    "O048": "src/test/2022-12/BBOX_exp.sol",
    "O049": "src/test/2022-12/Lodestar_exp.sol",
    "O050": "src/test/2022-12/MUMUG_exp.sol",
    "O051": "src/test/2022-12/TIFI_exp.sol",
    "O052": "src/test/2022-12/BGLD_exp.sol",
    "O053": "src/test/2022-12/ElasticSwap_exp.sol",
    "O054": "src/test/2023-01/RoeFinance_exp.sol",
    "O055": "src/test/2023-02/BonqDAO_exp.sol",
    "O057": "src/test/2023-03/DKP_exp.sol",
    "O058": "src/test/2023-03/Paraspace_exp_2.sol",
    "O059": "src/test/2023-04/YearnFinance_exp.sol",
    "O060": "src/test/2023-04/0vix_exp.sol",
    "O061": "src/test/2023-05/LW_exp.sol",
    "O062": "src/test/2023-05/Jimbo_exp.sol",
    "O063": "src/test/2023-06/Themis_exp.sol",
    "O064": "src/test/2023-07/Conic_exp.sol",
    "O065": "src/test/2023-07/Carson_exp.sol",
    "O066": "src/test/2023-08/NeutraFinance_exp.sol",
    "O067": "src/test/2023-08/Uwerx_exp.sol",
    "O069": "src/test/2023-08/Zunami_exp.sol",
    "O071": "src/test/2023-08/Balancer_exp.sol",
    "O072": "src/test/2023-08/EAC_exp.sol",
    "O073": "src/test/2023-10/BH_exp.sol",
    "O074": "src/test/2023-10/BelugaDex_exp.sol",
    "O075": "src/test/2023-10/Platypus03_exp.sol",
    "O076": "src/test/2023-10/MicDao_exp.sol",
    "O077": "src/test/2023-12/ElephantStatus_exp.sol",
    "O080": "src/test/2024-01/Gamma_exp.sol",
    "O082": "src/test/2024-02/BlueberryProtocol_exp.sol",
    "O083": "src/test/2024-03/Woofi_exp.sol",
    "O084": "src/test/2024-03/ZongZi_exp.sol",
    "O086": "src/test/2024-04/Z123_exp.sol",
    "O087": "src/test/2024-05/SATURN_exp.sol",
    "O088": "src/test/2024-06/SteamSwap_exp.sol",
    "O089": "src/test/2024-06/UwuLend_First_exp.sol",
    "O090": "src/test/2024-06/UwuLend_Second_exp.sol",
    "O093": "src/test/2024-08/Zenterest_exp.sol",
    "O094": "src/test/2024-09/Caterpillar_Coin_CUT_exp.sol",
    "O095": "src/test/2024-10/FireToken_exp.sol",
    "O096": "src/test/2024-10/MorphoBlue_exp.sol",
    "O100": "src/test/2024-11/vETH_exp.sol",
    "O101": "src/test/2024-11/PolterFinance_exploit.sol",
    "O104": "src/test/2025-03/BBXToken_exp.sol",
    "O113": "src/test/2025-06/FixedTokenBSwap_exp.sol",
    "O116": "src/test/2025-09/NGP_exp.sol",
    "O118": "src/test/2025-11/Moonwell_exp.sol",
    "O119": "src/test/2025-11/DRLVaultV3_exp.sol",
    "O121": "src/test/2026-01/makina_exp.sol",
    "O122": "src/test/2026-02/Moonwell_exp.sol",
    "O130": "src/test/2026-03/WhalebitOracleManipulation_exp.sol",
    "O132": "src/test/2026-04/PerpPair_exp.sol",
    "O134": "src/test/2026-04/SingularityDynaVault_exp.sol",
    "O135": "src/test/2026-05/SharwaMarginTrading_exp.sol",
    "O138": "src/test/2026-05/SEAToken_exp.sol",
    "O139": "src/test/2026-05/ElevateFi_exp.sol",
    "O140": "src/test/2026-05/AROS_exp.sol",
    "O141": "src/test/2026-06/JB_exp.sol",
    "O142": "src/test/2026-06/DLMC_exp.sol",
    "O143": "src/test/2026-07/edel-xstock_exp.sol",
    "O149": "src/test/2026-10/MOKE_exp.sol",
    "O152": "src/test/2026-08/ArrakisGUNI_exp.sol",
    "O157": "src/test/2026-08/FloatProtocol_exp.sol",
    "O158": "src/test/2026-09/SecuredFi_exp.sol",
    "O159": "src/test/2026-09/BeatXswap_exp.sol",
    "O160": "src/test/2026-09/Flamincome_exp.sol",
    "O166": "src/test/2026-12/YYDS_exp.sol",
}

CHAIN_HINTS = {
    "mainnet": "mainnet", "ethereum": "mainnet", "eth": "mainnet", "etherscan": "mainnet",
    "bsc": "bsc", "bscscan": "bsc", "binance": "bsc",
    "polygon": "polygon", "polygonscan": "polygon",
    "arbitrum": "arbitrum", "arbiscan": "arbitrum",
    "avalanche": "avalanche", "snowtrace": "avalanche", "avax": "avalanche",
    "fantom": "fantom", "ftmscan": "fantom",
    "base": "base", "basescan": "base",
    "optimism": "optimism", "optimistic": "optimism",
    "linea": "linea", "lineascan": "linea",
    "celo": "celo", "gnosis": "gnosis", "scroll": "scroll",
}


def strip_comments(s):
    s = re.sub(r"//.*", "", s)
    return re.sub(r"/\*.*?\*/", "", s, flags=re.S)


def resolve_ident(ident, src):
    mm = re.search(
        rf"(?:uint256|uint|uint32|int256|int|bytes32|constant|internal|public|private|\s)*"
        rf"\b{re.escape(ident)}\s*=\s*([^;]+);",
        src)
    if not mm:
        return None
    return strip_comments(mm.group(1)).strip()


def parse_num(expr, src, depth=0):
    """Resolve a literal / identifier / simple arithmetic expression to an int."""
    expr = expr.strip()
    if not expr or depth > 4:
        return None
    if re.fullmatch(r"0x[0-9a-fA-F]{40,}", expr):
        return None  # address/tx, not a block
    # substitute identifiers with their definitions
    def repl(m):
        raw = resolve_ident(m.group(1), src)
        if raw is None:
            return m.group(0)
        raw = raw.replace("_", "")
        if re.fullmatch(r"[0-9\s\+\-\*/\(\)]+", raw):
            return f"({raw})"
        return m.group(0)
    e = re.sub(r"\b([A-Za-z_]\w*)\b", repl, expr).replace("_", "")
    if not re.fullmatch(r"[0-9\s\+\-\*/\(\)]+", e):
        return None
    try:
        v = eval(e, {"__builtins__": {}}, {})
        return int(v) if isinstance(v, (int, float)) else None
    except Exception:
        return None


def resolve_chain(raw, src):
    raw = raw.strip()
    m = re.match(r'"([^"]+)"', raw)
    if m:
        val = m.group(1).lower()
        return CHAIN_HINTS.get(val, val)
    # variable / env expression: infer from content
    low = raw.lower()
    defs = re.findall(rf"\b{re.escape(raw)}\s*=\s*\"([^\"]+)\"", src)
    for d in defs:
        low += " " + d.lower()
    for key, val in CHAIN_HINTS.items():
        if key in low:
            return val
    return None


def parse_forks(src):
    src_nc = strip_comments(src)
    forks = []
    for m in re.finditer(r"createSelectFork\s*\(([^;]{0,220}?)\)\s*;", src_nc):
        args = m.group(1)
        # split top-level comma (simple)
        parts, depth, cur = [], 0, ""
        for ch in args:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if ch == "," and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                cur += ch
        if cur:
            parts.append(cur)
        chain_raw = parts[0] if parts else ""
        chain = resolve_chain(chain_raw, src_nc)
        block, tx = None, None
        if len(parts) > 1:
            second = parts[1].strip()
            if re.fullmatch(r"0x[0-9a-fA-F]{64}", second):
                tx = second
            else:
                block = parse_num(second, src_nc)
                if block is None and re.fullmatch(r"[A-Za-z_]\w*", second):
                    mm = re.search(
                        rf'\b{re.escape(second)}\s*=\s*(?:0x[0-9a-fA-F]{{64}}|hex"(?:0x)?[0-9a-fA-F]{{64}}")',
                        src_nc)
                    if mm:
                        tx = re.search(r"([0-9a-fA-F]{64})", mm.group(0)).group(1)
                        tx = "0x" + tx.lower()
        forks.append({"chain": chain, "block": block, "tx": tx})
    return forks


def main():
    cases = json.load(open(os.path.join(ROOT, "data/oracle_cases.json")))
    tree = json.load(open(os.path.join(ROOT, "data/dfhl_tree.json")))["tree"]
    upstream = {n["path"] for n in tree}

    clone = "/tmp/opencode/DeFiHackLabs"
    poc_dir = os.path.join(ROOT, "benchmark", "dfhl_pocs")
    if os.path.isdir(poc_dir):
        shutil.rmtree(poc_dir)
    os.makedirs(poc_dir, exist_ok=True)

    by_id = {c["id"]: c for c in cases}
    manifest = []
    for cid, upstream_path in CURATED.items():
        if upstream_path not in upstream:
            print("WARN missing in upstream tree:", cid, upstream_path)
        rel = upstream_path[len("src/test/"):]
        local_abs = os.path.join(poc_dir, rel)
        os.makedirs(os.path.dirname(local_abs), exist_ok=True)
        local_src = os.path.join(clone, upstream_path)
        if os.path.exists(local_src):
            shutil.copyfile(local_src, local_abs)
        else:
            url = RAW + upstream_path
            data = urllib.request.urlopen(url, timeout=30).read()
            open(local_abs, "wb").write(data)
        src = open(local_abs, errors="replace").read()
        forks = parse_forks(src)
        fork_blocks = [f["block"] for f in forks if f["block"]]
        chains = [f["chain"] for f in forks if f["chain"]]
        chain = chains[0] if chains else None
        block = min(fork_blocks) if fork_blocks else None
        tx = next((f["tx"] for f in forks if f["tx"]), None)
        fns = re.findall(r"function\s+(test\w*)\s*\(", src)
        c = by_id[cid]
        c["poc"] = upstream_path
        c["poc_local"] = f"benchmark/dfhl_pocs/{rel}"
        c["poc_verified"] = True
        c["poc_chain"] = chain
        c["poc_block"] = block
        c["poc_tx"] = tx
        c.pop("poc_score", None)
        manifest.append({
            "case_id": cid,
            "name": c["name"],
            "date": c["date"],
            "patterns": [PRIMARY[cid]] + TAGS.get(cid, []),
            "flash_loan": flash_loan_evidence(c),
            "chain": chain,
            "fork_block": block,
            "fork_tx": tx,
            "forks": forks,
            "poc_path": upstream_path,
            "local": f"benchmark/dfhl_pocs/{rel}",
            "test_functions": fns,
            "description": c["description"],
        })

    # clear PoC fields for all non-curated cases
    for c in cases:
        if c["id"] not in CURATED:
            c["poc"] = None
            c["poc_local"] = None
            c["poc_verified"] = False
            for k in ("poc_score", "poc_chain", "poc_block", "poc_tx"):
                c.pop(k, None)

    json.dump(cases, open(os.path.join(ROOT, "data/oracle_cases.json"), "w"), indent=2)
    manifest.sort(key=lambda x: (x["date"], x["case_id"]))
    json.dump(manifest, open(os.path.join(ROOT, "benchmark/manifest.json"), "w"), indent=2)

    n_block = sum(1 for m in manifest if m["fork_block"])
    print(f"curated PoCs: {len(manifest)}; with fork block: {n_block}; "
          f"with fork tx only: {sum(1 for m in manifest if not m['fork_block'] and m['fork_tx'])}; "
          f"no fork parsed: {sum(1 for m in manifest if not m['fork_block'] and not m['fork_tx'])}")
    for m in manifest:
        if not m["fork_block"] and not m["fork_tx"]:
            print("  no fork:", m["case_id"], m["poc_path"])


if __name__ == "__main__":
    main()
