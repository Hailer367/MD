#!/usr/bin/env python3
"""Build the base 166-case dataset from the raw DeFiLlama hacks snapshot.

Reads:  data/defillama_hacks.json (from scripts/fetch_data.py)
Writes: data/oracle_cases.json (base metadata, PoC fields empty)

IDs O001-O166 follow DeFiLlama's API order for entries with
classification == "Oracle Manipulation". Run scripts/match_benchmark.py next to attach
curated DeFiHackLabs reproductions, then scripts/build_cases.py to add pattern tags,
flash-loan evidence, and rebuild the markdown case library.
"""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    hacks = json.load(open(os.path.join(ROOT, "data/defillama_hacks.json")))
    oracle = [h for h in hacks if h.get("classification") == "Oracle Manipulation"]
    if len(oracle) != 166:
        raise SystemExit(f"expected 166 Oracle Manipulation entries, found {len(oracle)}; "
                         "upstream data changed — review before regenerating IDs")
    cases = []
    for i, h in enumerate(oracle, 1):
        date = datetime.datetime.fromtimestamp(h["date"], datetime.UTC).strftime("%Y-%m-%d")
        cases.append({
            "id": f"O{i:03d}",
            "name": h.get("name"),
            "date": date,
            "chain": h.get("chain", []),
            "technique": h.get("technique"),
            "targetType": h.get("targetType"),
            "amount_usd": h.get("amount"),
            "description": h.get("description"),
            "source": h.get("source", ""),
            "returnedFunds": h.get("returnedFunds"),
            "poc": None,
            "poc_local": None,
            "poc_verified": False,
        })
    out = os.path.join(ROOT, "data/oracle_cases.json")
    json.dump(cases, open(out, "w"), indent=2)
    print(f"wrote {len(cases)} base cases to data/oracle_cases.json")


if __name__ == "__main__":
    main()
