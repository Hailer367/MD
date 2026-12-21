#!/usr/bin/env python3
"""Export or verify the clean blind audit package (blind/AGENTS.md + blind/patterns/*.md).

Usage (run from the reference/ directory or anywhere):
  python3 scripts/export_blind_bundle.py /tmp/oracle-blind-bundle
  python3 scripts/export_blind_bundle.py --check

The source blind package lives in ../blind relative to this reference directory.  The
exporter refuses to write if the source blind package fails leakage checks, and
verifies the exported tree contains no extra files.  The destination directory must
be absent or empty, so an existing audit workspace cannot be polluted silently.
"""
import argparse
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLIND_ROOT = os.path.join(os.path.dirname(ROOT), "blind")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from blind_package import list_blind_files, validate_blind_package  # noqa: E402


def load_cases():
    p = os.path.join(ROOT, "data", "oracle_cases_tagged.json")
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def report(issues, label):
    if issues:
        print(f"{label}: {len(issues)} leakage/integrity error(s)")
        for e in issues[:100]:
            print("  ERR:", e)
        if len(issues) > 100:
            print(f"  ... {len(issues) - 100} more")
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", nargs="?", help="destination directory (absent or empty)")
    ap.add_argument("--check", action="store_true",
                    help="only validate the source blind package; write nothing")
    args = ap.parse_args()
    if not args.check and not args.out:
        ap.error("provide an output directory or --check")

    cases = load_cases()
    files = list_blind_files(BLIND_ROOT)
    issues = validate_blind_package(BLIND_ROOT, cases)
    if not report(issues, "blind source"):
        return 1
    total_bytes = sum(os.path.getsize(os.path.join(BLIND_ROOT, rel)) for rel in files)
    print(f"blind source clean: {len(files)} files, {total_bytes} bytes "
          f"(case IDs/names, loss figures, hex literals, non-blind refs/links checked)")
    if args.check:
        return 0

    out = os.path.abspath(args.out)
    if os.path.exists(out):
        if not os.path.isdir(out):
            print(f"destination is not a directory: {out}")
            return 1
        if os.listdir(out):
            print(f"destination must be absent or empty: {out}")
            return 1
    else:
        os.makedirs(out)
    for rel in files:
        src = os.path.join(BLIND_ROOT, rel)
        dst = os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)

    exported = list_blind_files(out)
    issues = validate_blind_package(out, cases, strict_tree=True)
    if not report(issues, "exported bundle"):
        return 1
    if exported != files:
        print("exported file list differs from source")
        return 1
    print(f"exported blind bundle: {len(exported)} files -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
