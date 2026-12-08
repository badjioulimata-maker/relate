#!/usr/bin/env bash
# Runner for Hidden Coordination Detection (Relate by Neo4j Hackathon)
#
# Usage:
#   ./run.sh --example   # Run investigative agent + benchmark on data/exemple/ (offline)
#   ./run.sh             # Run on data/verdicts.json + data/signaux.jsonl if present,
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
  echo "[relate] Running investigative agent on data/exemple/ (with data/exemple/exemple.rl)..."
  "$PYTHON" -m agent.investigate \
    --verdicts data/exemple/verdicts.json \
    --signals data/exemple/signaux.jsonl \
    --thresholds config/seuils.json \
    --db data/exemple/exemple.rl \
    --out data/exemple/rapport.md \
    --mode auto

  echo ""
  echo "[relate] Running deterministic benchmark on data/exemple/..."
  "$PYTHON" -m agent.benchmark \
    --verdicts data/exemple/verdicts.json \
    --signals data/exemple/signaux.jsonl \
    --ground-truth data/exemple/ground_truth.json \
    --thresholds config/seuils.json
}

if [[ "$MODE" == "--example" ]]; then
  run_example
  exit 0
fi

if [[ -f "data/verdicts.json" && -f "data/signaux.jsonl" ]]; then
  echo "[relate] Running investigative agent on data/faux-mouvement.rl..."
  "$PYTHON" -m agent.investigate \
    --verdicts data/verdicts.json \
    --signals data/signaux.jsonl \
    --thresholds config/seuils.json \
    --db data/faux-mouvement.rl \
    --out rapport.md \
    --mode auto

  if [[ -f "data/corpus/ground_truth.json" ]]; then
    echo ""
    echo "[relate] Running deterministic benchmark on data/corpus/ground_truth.json..."
    "$PYTHON" -m agent.benchmark \
      --verdicts data/verdicts.json \
      --signals data/signaux.jsonl \
      --ground-truth data/corpus/ground_truth.json \
      --thresholds config/seuils.json
  fi
else
  echo "[relate] data/verdicts.json or data/signaux.jsonl not yet generated; running --example demo."
  run_example
fi
