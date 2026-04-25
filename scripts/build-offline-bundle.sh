#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUTPUT_DIR="${ROOT_DIR}/dist/offline-bundle"
PYTHON_BIN="${PYTHON_BIN:-python3}"
LLM_BASE_URL="http://127.0.0.1:11434/v1"
MODEL_NAME="local-model"
API_SERVER_HOST="127.0.0.1"
API_SERVER_PORT="8642"
SKIP_WHEELHOUSE=false
SKIP_TUI_BUNDLE=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --python)
            PYTHON_BIN="$2"
            shift 2
            ;;
        --llm-base-url)
            LLM_BASE_URL="$2"
            shift 2
            ;;
        --model-name)
            MODEL_NAME="$2"
            shift 2
            ;;
        --api-server-host)
            API_SERVER_HOST="$2"
            shift 2
            ;;
        --api-server-port)
            API_SERVER_PORT="$2"
            shift 2
            ;;
        --skip-wheelhouse)
            SKIP_WHEELHOUSE=true
            shift
            ;;
        --skip-tui-bundle)
            SKIP_TUI_BUNDLE=true
            shift
            ;;
        -h|--help)
            cat <<'EOF'
Usage: build-offline-bundle.sh [options]

  --output DIR            Bundle output directory
  --python BIN            Python executable for metadata + pip download
  --llm-base-url URL      Local OpenAI-compatible LLM endpoint
  --model-name NAME       Model name to write into the offline config
  --api-server-host HOST  Hermes API server bind host
  --api-server-port PORT  Hermes API server port
  --skip-wheelhouse       Do not download Python wheels
  --skip-tui-bundle       Do not prebundle ui-tui/node_modules
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

mkdir -p "${OUTPUT_DIR}/config" "${OUTPUT_DIR}/metadata" "${OUTPUT_DIR}/wheelhouse" "${OUTPUT_DIR}/node"

"${PYTHON_BIN}" -m hermes_cli.offline_bundle \
    --write-config "${OUTPUT_DIR}/config/config.offline.yaml" \
    --write-manifest "${OUTPUT_DIR}/metadata/offline-manifest.json" \
    --llm-base-url "${LLM_BASE_URL}" \
    --model-name "${MODEL_NAME}" \
    --api-server-host "${API_SERVER_HOST}" \
    --api-server-port "${API_SERVER_PORT}"

cp "${ROOT_DIR}/offline/README.md" "${OUTPUT_DIR}/README.md"
cp "${ROOT_DIR}/scripts/install-offline-bundle.sh" "${OUTPUT_DIR}/install-offline-bundle.sh"

if [[ "${SKIP_WHEELHOUSE}" != "true" ]]; then
    "${PYTHON_BIN}" -m pip download \
        --dest "${OUTPUT_DIR}/wheelhouse" \
        "${ROOT_DIR}[offline]"
fi

if [[ "${SKIP_TUI_BUNDLE}" != "true" ]]; then
    if ! command -v npm >/dev/null 2>&1; then
        echo "npm not found; cannot bundle ui-tui dependencies" >&2
        exit 1
    fi
    (
        cd "${ROOT_DIR}/ui-tui"
        npm ci
        tar -czf "${OUTPUT_DIR}/node/ui-tui-node_modules.tgz" node_modules
    )
fi

echo "Offline bundle ready: ${OUTPUT_DIR}"
