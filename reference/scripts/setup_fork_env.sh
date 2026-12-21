#!/usr/bin/env bash
# Build a runnable Foundry workspace for the 82 oracle-audit benchmark PoCs.
#
# Usage: scripts/setup_fork_env.sh [workdir]
# Default workdir: /tmp/oracle-audit-bench
#
# Installs Foundry + eRPC into the user's home if missing, downloads the pinned
# DeFiHackLabs helpers and forge-std revision, copies the local PoCs from
# benchmark/dfhl_pocs/, and writes foundry.toml + erpc.yaml.
# Paths are relative to the reference/ directory; the blind bundle is ../blind/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKDIR="${1:-/tmp/oracle-audit-bench}"
ERPC_PORT="${ERPC_PORT:-4000}"
ERPC_VERSION="${ERPC_VERSION:-0.7.0}"
FOUNDRY_VERSION="${FOUNDRY_VERSION:-v1.11.0}"
DFHL_COMMIT="f29abfbd14ca5203c9c58a42d3730e3b9673e00d"
FORGE_STD_COMMIT="3353993420c6e488a2914ce02d88174e80ad80f8"

export PATH="$HOME/.config/.foundry/bin:$HOME/.local/bin:$PATH"

if ! command -v forge >/dev/null 2>&1; then
  echo "Installing Foundry..."
  installer="$(mktemp)"
  curl -fsSL https://foundry.paradigm.xyz -o "$installer"
  bash "$installer"
  rm -f "$installer"
  export PATH="$HOME/.config/.foundry/bin:$PATH"
  foundryup --install "$FOUNDRY_VERSION"
fi

if ! command -v erpc >/dev/null 2>&1; then
  echo "Installing eRPC v${ERPC_VERSION}..."
  mkdir -p "$HOME/.local/bin"
  case "$(uname -m)" in
    x86_64|amd64) erpc_asset="erpc_linux_x86_64" ;;
    aarch64|arm64) erpc_asset="erpc_linux_arm64" ;;
    *) echo "Unsupported architecture: $(uname -m)" >&2; exit 1 ;;
  esac
  curl -fsSL "https://github.com/erpc/erpc/releases/download/${ERPC_VERSION}/${erpc_asset}" \
    -o "$HOME/.local/bin/erpc"
  checksums="$(mktemp)"
  curl -fsSL "https://github.com/erpc/erpc/releases/download/${ERPC_VERSION}/checksums.txt" \
    -o "$checksums"
  expected="$(awk -v a="$erpc_asset" '$2 == a {print $1}' "$checksums")"
  actual="$(sha256sum "$HOME/.local/bin/erpc" | awk '{print $1}')"
  rm -f "$checksums"
  if [ -z "$expected" ] || [ "$expected" != "$actual" ]; then
    echo "eRPC checksum verification failed" >&2
    exit 1
  fi
  chmod +x "$HOME/.local/bin/erpc"
fi

mkdir -p "$WORKDIR/src/test" "$WORKDIR/lib" "$WORKDIR/results"

echo "Downloading pinned DeFiHackLabs helper contracts..."
for f in interface.sol basetest.sol tokenhelper.sol; do
  curl -fsSL "https://raw.githubusercontent.com/SunWeb3Sec/DeFiHackLabs/${DFHL_COMMIT}/src/test/${f}" \
    -o "$WORKDIR/src/test/${f}"
done

if [ ! -f "$WORKDIR/lib/forge-std/src/Test.sol" ]; then
  echo "Downloading pinned forge-std..."
  tmp="$(mktemp -d)"
  curl -fsSL "https://github.com/foundry-rs/forge-std/archive/${FORGE_STD_COMMIT}.tar.gz" \
    | tar -xz -C "$tmp"
  rm -rf "$WORKDIR/lib/forge-std"
  mv "$tmp"/forge-std-* "$WORKDIR/lib/forge-std"
  rm -rf "$tmp"
fi

echo "Copying local benchmark PoCs..."
WORKDIR="$WORKDIR" ROOT="$ROOT" ERPC_PORT="$ERPC_PORT" python3 - <<'PY'
import json, os, shutil

root = os.environ["ROOT"]
work = os.environ["WORKDIR"]
port = int(os.environ["ERPC_PORT"])
manifest = json.load(open(os.path.join(root, "benchmark/manifest.json")))

for case in manifest:
    src = os.path.join(root, case["local"])
    rel = case["poc_path"]
    assert rel.startswith("src/test/"), rel
    dst = os.path.join(work, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
print(f"copied {len(manifest)} PoCs")

foundry = f'''[profile.default]
src = 'src'
out = 'out'
libs = ['lib']
fs_permissions = [{{ access = "read", path = "./" }}]
evm_version = 'shanghai'
optimizer = true
optimizer_runs = 200
auto_detect_solc = true
remappings = ["forge-std/=lib/forge-std/src/"]

[rpc_endpoints]
mainnet = "http://127.0.0.1:{port}/main/evm/1"
bsc = "http://127.0.0.1:{port}/main/evm/56"
polygon = "http://127.0.0.1:{port}/main/evm/137"
fantom = "http://127.0.0.1:{port}/main/evm/250"
avalanche = "http://127.0.0.1:{port}/main/evm/43114"
arbitrum = "http://127.0.0.1:{port}/main/evm/42161"
base = "http://127.0.0.1:{port}/main/evm/8453"
linea = "http://127.0.0.1:{port}/main/evm/59144"
'''
open(os.path.join(work, "foundry.toml"), "w").write(foundry)

erpc = f'''logLevel: warn
database:
  evmJsonRpcCache:
    connectors:
      - id: memory-cache
        driver: memory
        memory:
          maxItems: 500000
          maxTotalSize: 4GB
    policies:
      - network: "*"
        method: "*"
        finality: finalized
        empty: allow
        connector: memory-cache
        ttl: 0
server:
  httpHostV4: 127.0.0.1
  httpPortV4: {port}
metrics:
  enabled: false
projects:
  - id: main
'''
open(os.path.join(work, "erpc.yaml"), "w").write(erpc)
PY

cat <<EOF
Setup complete: $WORKDIR

1. Start eRPC (uses public RPC upstreams; leave running):
   $HOME/.local/bin/erpc --config "$WORKDIR/erpc.yaml" > "$WORKDIR/erpc.log" 2>&1 &

2. Wait until local RPC answers, then run all PoCs:
   curl -s http://127.0.0.1:${ERPC_PORT}/main/evm/1 \\
     -H 'Content-Type: application/json' \\
     --data '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}'
   python3 "$ROOT/scripts/run_fork_pocs.py" --workspace "$WORKDIR"
EOF
