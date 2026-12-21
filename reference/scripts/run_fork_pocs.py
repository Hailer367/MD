#!/usr/bin/env python3
"""Execute the curated benchmark PoCs with Foundry against a local eRPC endpoint.

Prerequisite: build a workspace with scripts/setup_fork_env.sh and start its eRPC.
Every case runs as its own `forge test --match-path <PoC> -vv` invocation.

Usage:
  python3 scripts/run_fork_pocs.py --workspace /tmp/oracle-audit-bench
  python3 scripts/run_fork_pocs.py --jobs 4 --timeout 420
  python3 scripts/run_fork_pocs.py --cases O006 O015 --out /tmp/results.json

Writes per-case logs + JSON under <workspace>/results/ and a consolidated JSON file
(default: benchmark/execution-results.json) unless --no-output is passed.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_WORKSPACE = "/tmp/oracle-audit-bench"
FORGE_DEFAULT = os.path.expanduser("~/.config/.foundry/bin/forge")
# --fork-state-by-number avoids block-hash state lookups on public archive RPCs;
# --hardfork cancun matches the pre-Osaka EVM used by these PoCs (some call
# precompiles that are NotActivated under newer defaults); disabling the
# historical block gas limit lets PoCs whose single test exceeds the old chain
# limit (e.g. mainnet ~30M in O059) complete.
HARNESS_FLAGS = [
    "--fork-state-by-number",
    "--hardfork",
    "cancun",
    "--disable-block-gas-limit",
]
KNOWN_ISSUES = {
    "O049": {
        "issue": "upstream PoC forks block 45121903 but hardcodes a cToken deal amount "
                 "matching block 45121904",
        "cause": "Compound-style interest accrual uses block.number; the pinned fork block "
                 "yields a slightly lower exchange rate and ~7,998 more cTokens, so the "
                 "prank transfer from address(0) underflows.",
        "verification": "Unmodified PoC fails. With vm.roll(45121904) after the fork "
                        "(pre-attack state, attack block.number), testExploit passes "
                        "with gas 23,451,056 and drains the markets.",
    },
}


def run_one(case, workspace, results_dir, timeout, force):
    cid = case["case_id"]
    out = os.path.join(results_dir, cid + ".json")
    logp = os.path.join(results_dir, cid + ".log")
    if not force and os.path.exists(out):
        try:
            prev = json.load(open(out))
            if (prev.get("status") == "passed"
                    and prev.get("harness_flags") == HARNESS_FLAGS):
                return prev, True
        except Exception:
            pass

    rel = case["poc_path"]
    forge = os.environ.get("FORGE_BIN") or (FORGE_DEFAULT if os.path.exists(FORGE_DEFAULT)
                                            else "forge")
    cmd = [forge, "test", "--match-path", rel, "-vv"] + HARNESS_FLAGS
    env = os.environ.copy()
    foundry_bin = os.path.dirname(forge) if os.path.dirname(forge) else ""
    if foundry_bin:
        env["PATH"] = foundry_bin + os.pathsep + env.get("PATH", "")
    env.setdefault("FOUNDRY_DISABLE_NIGHTLY_WARNING", "1")
    # AROS_exp.sol accepts BSC_RPC_URL to override its hardcoded public endpoint.
    port = case.get("_erpc_port", 4000)
    env.setdefault("BSC_RPC_URL", f"http://127.0.0.1:{port}/main/evm/56")

    t0 = time.time()
    timed_out = False
    try:
        p = subprocess.Popen(cmd, cwd=workspace, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, errors="replace",
                             start_new_session=True)
        try:
            output, _ = p.communicate(timeout=timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except Exception:
                pass
            output, _ = p.communicate()
            rc = -9
    except Exception as e:
        output = "RUNNER ERROR: %r" % (e,)
        rc = -1
    dur = round(time.time() - t0, 1)
    with open(logp, "w", encoding="utf-8") as f:
        f.write(output)

    passed_n = failed_n = 0
    m = re.search(r"(\d+) passed; (\d+) failed", output)
    if m:
        passed_n, failed_n = int(m.group(1)), int(m.group(2))
    n_pass = len(re.findall(r"\[PASS\]", output))
    n_fail = len(re.findall(r"\[FAIL", output))
    if passed_n == 0 and n_pass:
        passed_n = n_pass
    if failed_n == 0 and n_fail:
        failed_n = n_fail
    status = "passed" if (not timed_out and rc == 0 and failed_n == 0
                          and passed_n > 0) else (
        "timeout" if timed_out else "failed")
    if "No tests to run" in output or "no tests match" in output.lower():
        status = "no_tests"

    reason = ""
    if status != "passed":
        lines = [ln for ln in output.splitlines() if ln.strip()]
        interesting = [ln for ln in lines if re.search(
            r"(FAIL|Error|error|revert|panic|timeout|No tests|not found|429|missing|failed)",
            ln)]
        reason = " | ".join((interesting or lines[-5:])[:6])[:1000]

    res = {
        "case_id": cid,
        "name": case["name"],
        "chain": case["chain"],
        "path": rel,
        "status": status,
        "returncode": rc,
        "timed_out": timed_out,
        "duration_s": dur,
        "tests_passed": passed_n,
        "tests_failed": failed_n,
        "reason": reason,
        "harness_flags": HARNESS_FLAGS,
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    return res, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE,
                    help="workspace created by scripts/setup_fork_env.sh")
    ap.add_argument("--jobs", type=int, default=4, help="parallel forge processes")
    ap.add_argument("--timeout", type=int, default=420,
                    help="per-PoC wall-clock timeout in seconds")
    ap.add_argument("--cases", nargs="*", help="optional subset of case IDs")
    ap.add_argument("--force", action="store_true",
                    help="rerun cases that already have a passing result file")
    ap.add_argument("--out", default=os.path.join(ROOT, "benchmark/execution-results.json"),
                    help="consolidated JSON output path")
    ap.add_argument("--no-output", action="store_true",
                    help="do not write the consolidated JSON file")
    args = ap.parse_args()

    manifest = json.load(open(os.path.join(ROOT, "benchmark/manifest.json")))
    # Read the port from the workspace foundry.toml so custom ERPC_PORT works.
    port = 4000
    ft = os.path.join(args.workspace, "foundry.toml")
    if os.path.exists(ft):
        mm = re.search(r"127\.0\.0\.1:(\d+)/main/evm/56", open(ft).read())
        if mm:
            port = int(mm.group(1))
    for c in manifest:
        c["_erpc_port"] = port

    if args.cases:
        wanted = set(args.cases)
        cases = [x for x in manifest if x["case_id"] in wanted]
    else:
        cases = manifest
    results_dir = os.path.join(args.workspace, "results")
    os.makedirs(results_dir, exist_ok=True)
    t0 = time.time()
    print(f"running {len(cases)} cases with {args.jobs} workers, timeout={args.timeout}s",
          flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        futs = {ex.submit(run_one, c, args.workspace, results_dir, args.timeout,
                          args.force): c for c in cases}
        for f in as_completed(futs):
            res, skipped = f.result()
            results.append(res)
            tag = "CACHED" if skipped else ("PASS" if res["status"] == "passed"
                                            else res["status"].upper())
            print(f"{tag:8s} {res['case_id']} {res['chain']:9s} {res['duration_s']:7.1f}s "
                  f"{res['tests_passed']}p/{res['tests_failed']}f {res['name']} "
                  f"{res['reason'][:180]}", flush=True)
    results.sort(key=lambda x: x["case_id"])

    def tool_version(cmd):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                               timeout=15, env=env)
            lines = (p.stdout or p.stderr).strip().splitlines()
            return lines[0] if lines else ""
        except Exception:
            return ""

    env_path = os.environ.get("PATH", "")
    foundry_bin = os.path.dirname(FORGE_DEFAULT)
    erpc_default = os.path.expanduser("~/.local/bin/erpc")
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join(
        [foundry_bin, os.path.dirname(erpc_default), env_path])
    forge_bin = os.environ.get("FORGE_BIN") or (
        FORGE_DEFAULT if os.path.exists(FORGE_DEFAULT) else "forge")
    erpc_bin = os.environ.get("ERPC_BIN") or (
        erpc_default if os.path.exists(erpc_default) else "erpc")
    environment = {
        "forge": tool_version([forge_bin, "--version"]),
        "erpc": tool_version([erpc_bin, "--version"]),
        "harness_flags": HARNESS_FLAGS,
    }
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.time() - t0, 1),
        "total": len(results),
        "passed": sum(1 for r in results if r["status"] == "passed"),
        "failed": sum(1 for r in results if r["status"] == "failed"),
        "timeout": sum(1 for r in results if r["status"] == "timeout"),
        "other": sum(1 for r in results if r["status"] not in ("passed", "failed", "timeout")),
        "environment": environment,
    }
    known = [dict(case_id=cid, **info)
             for cid, info in sorted(KNOWN_ISSUES.items())
             if any(r["case_id"] == cid and r["status"] != "passed" for r in results)]
    if known:
        summary["known_issues"] = known
    print("SUMMARY " + json.dumps(summary), flush=True)
    if not args.no_output:
        payload = {"summary": summary, "results": results}
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            f.write("\n")
        print(f"wrote {args.out}", flush=True)
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
