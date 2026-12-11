#!/usr/bin/env bash
# Runner for Hidden Coordination Detection (Relate by Neo4j Hackathon)
#
# Usage:
#   ./run.sh                    # Full 733-account investigation + benchmark (auto: .env LLM if set, else offline deterministic)
#   ./run.sh --llm              # Full 733-account investigation in LLM mode (launches interactive setup wizard if no .env)
#   ./run.sh --deterministic    # Full 733-account investigation strictly offline deterministic (ignores .env)
#   ./run.sh --example          # Standalone 12-account example investigation + benchmark
#   ./run.sh --example --llm    # Standalone 12-account example in LLM mode
#   ./run.sh --help             # Show this usage summary

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [[ -x ".venv/bin/python" ]]; then
  PYTHON=".venv/bin/python"
else
  PYTHON="python3"
fi

USE_EXAMPLE=false
AGENT_MODE="auto"

for arg in "$@"; do
  case "$arg" in
    --example)
      USE_EXAMPLE=true
      ;;
    --llm)
      AGENT_MODE="llm"
      ;;
    --deterministic)
      AGENT_MODE="deterministic"
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./run.sh [OPTIONS]

Options:
  (no flags)       Run investigative agent + benchmark on the 733-account Relate store
                   (uses .env/env LLM if configured, otherwise 100% offline deterministic)
  --llm            Force LLM agent mode (launches interactive setup wizard if no key is configured)
  --deterministic  Force 100% offline deterministic mode (ignores any .env key)
  --example        Run on the compact 12-account standalone dataset (data/example/)
  -h, --help       Show this help message
EOF
      exit 0
      ;;
    *)
      echo "Unknown option: $arg (use --help for usage)" >&2
      exit 2
      ;;
  esac
done

run_example() {
  echo "[relate] Running investigative agent on data/example/ (mode: ${AGENT_MODE})..."
  "$PYTHON" -m agent.investigate \
    --verdicts data/example/verdicts.json \
    --signals data/example/signals.jsonl \
    --thresholds config/thresholds.json \
    --db data/example/example.rl \
    --out data/example/report.md \
    --mode "$AGENT_MODE"

  echo ""
  echo "[relate] Running deterministic benchmark on data/example/..."
  "$PYTHON" -m agent.benchmark \
    --verdicts data/example/verdicts.json \
    --signals data/example/signals.jsonl \
    --ground-truth data/example/ground_truth.json \
    --thresholds config/thresholds.json
}

if [[ "$USE_EXAMPLE" == true ]]; then
  run_example
  exit 0
fi

if [[ -f "data/verdicts.json" && -f "data/signals.jsonl" ]]; then
  echo "[relate] Running investigative agent on data/fake-movement.rl (mode: ${AGENT_MODE})..."
  "$PYTHON" -m agent.investigate \
    --verdicts data/verdicts.json \
    --signals data/signals.jsonl \
    --thresholds config/thresholds.json \
    --db data/fake-movement.rl \
    --out report.md \
    --mode "$AGENT_MODE"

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
  echo "[relate] data/verdicts.json or data/signals.jsonl not found; running --example demo."
  run_example
fi
