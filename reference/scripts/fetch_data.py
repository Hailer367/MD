#!/usr/bin/env python3
"""Refresh source data: DeFiLlama hacks API + DeFiHackLabs file tree.

Writes:
  data/defillama_hacks.json
  data/dfhl_tree.json
Then run scripts/build_cases.py.
"""
import json, os, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "oracle-audit/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=60))

def main():
    os.makedirs(DATA, exist_ok=True)
    print("fetching DeFiLlama hacks...")
    hacks = fetch("https://api.llama.fi/hacks")
    json.dump(hacks, open(os.path.join(DATA, "defillama_hacks.json"), "w"))
    n = sum(1 for h in hacks if h.get("classification") == "Oracle Manipulation")
    print(f"  {len(hacks)} total hacks, {n} Oracle Manipulation")
    print("fetching DeFiHackLabs tree...")
    tree = fetch("https://api.github.com/repos/SunWeb3Sec/DeFiHackLabs/git/trees/main?recursive=1")
    json.dump(tree, open(os.path.join(DATA, "dfhl_tree.json"), "w"))
    print(f"  {len(tree.get('tree', []))} tree entries")

if __name__ == "__main__":
    main()
