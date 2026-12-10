#!/usr/bin/env bash
# Runner for Hidden Coordination Detection (Relate by Neo4j Hackathon)
#
# Usage:
#   ./run.sh --example   # Run investigative agent + benchmark on data/example/ (offline)
#   ./run.sh             # Run on data/verdicts.json + data/signals.jsonl if present,
#                        # otherwise run the --example demo cleanly.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

if [[ -x ".venv/bin/python" ]]; then
  PYTHON=".venv/bin/python"
else
  PYTHON="python3"
fi

MODE="${1:-auto}"

run_example() {
  echo "[relate] Running investigative agent on data/example/ (with data/example/example.rl)..."
  "$PYTHON" -m agent.investigate \
    --verdicts data/example/verdicts.json \
    --signals data/example/signals.jsonl \
    --thresholds config/thresholds.json \
    --db data/example/example.rl \
    --out data/example/report.md \
    --mode auto

  echo ""
  echo "[relate] Running deterministic benchmark on data/example/..."
  "$PYTHON" -m agent.benchmark \
    --verdicts data/example/verdicts.json \
    --signals data/example/signals.jsonl \
    --ground-truth data/example/ground_truth.json \
    --thresholds config/thresholds.json
}

if [[ "$MODE" == "--example" ]]; then
  run_example
  exit 0
fi

if [[ -f "data/verdicts.json" && -f "data/signals.jsonl" ]]; then
  echo "[relate] Running investigative agent on data/fake-movement.rl..."
  "$PYTHON" -m agent.investigate \
    --verdicts data/verdicts.json \
    --signals data/signals.jsonl \
    --thresholds config/thresholds.json \
    --db data/fake-movement.rl \
    --out report.md \
    --mode auto

  if [[ -f "data/corpus/ground_truth.json" ]]; then
    echo ""
    echo "[relate] Running deterministic benchmark on data/corpus/ground_truth.json..."
    "$PYTHON" -m agent.benchmark \
      --verdicts data/verdicts.json \
      --signals data/signals.jsonl \
      --ground-truth data/corpus/ground_truth.json \
      --thresholds config/thresholds.json
  fi
else
  echo "[relate] data/verdicts.json or data/signals.jsonl not yet generated; running --example demo."
  run_example
fi
