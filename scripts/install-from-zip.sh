#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${ROOT_DIR}/venv"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
CONFIG_TEMPLATE="${ROOT_DIR}/offline/config.offline.yaml.example"
SKIP_PYTHON_INSTALL=false
SKIP_NPM_INSTALL=false
WRITE_CONFIG=true

while [[ $# -gt 0 ]]; do
    case "$1" in
        --python)
            PYTHON_BIN="$2"
            shift 2
            ;;
        --venv)
            VENV_DIR="$2"
            shift 2
            ;;
        --hermes-home)
            HERMES_HOME="$2"
            shift 2
            ;;
        --skip-python-install)
            SKIP_PYTHON_INSTALL=true
            shift
            ;;
        --skip-npm-install)
            SKIP_NPM_INSTALL=true
            shift
            ;;
        --no-write-config)
            WRITE_CONFIG=false
            shift
            ;;
        -h|--help)
            cat <<'EOF'
Usage: install-from-zip.sh [options]

Run this from an extracted Hermes repo zip. This script assumes:
- no git clone
- no curl/wget bootstrap
- Python/npm access is mediated by your enterprise OSS registry

Options:
  --python BIN            Python executable used to create the venv
  --venv DIR              Virtualenv directory (default: ./venv)
  --hermes-home DIR       Hermes home directory (default: ~/.hermes)
  --skip-python-install   Skip `pip install -e ".[offline]"`
  --skip-npm-install      Skip `npm ci` in ui-tui
  --no-write-config       Do not write ~/.hermes/config.yaml

Environment:
  PIP_INDEX_URL           Enterprise Python package index
  PIP_EXTRA_INDEX_URL     Extra Python index
  NPM_CONFIG_REGISTRY     Enterprise npm registry
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

if [[ ! -f "${ROOT_DIR}/pyproject.toml" ]]; then
    echo "Repo root not found near ${BASH_SOURCE[0]}" >&2
    exit 1
fi

if [[ ! -d "${VENV_DIR}" ]]; then
    "${PYTHON_BIN}" -m venv "${VENV_DIR}"
fi

PIP_BIN="${VENV_DIR}/bin/pip"
PYTHON_VENV_BIN="${VENV_DIR}/bin/python"

if [[ "${SKIP_PYTHON_INSTALL}" != "true" ]]; then
    "${PIP_BIN}" install -e ".[offline]"
fi

if [[ "${SKIP_NPM_INSTALL}" != "true" ]]; then
    if ! command -v npm >/dev/null 2>&1; then
        echo "npm not found; rerun with --skip-npm-install or install Node.js first." >&2
        exit 1
    fi
    (
        cd "${ROOT_DIR}/ui-tui"
        npm ci
    )
fi

if [[ "${WRITE_CONFIG}" == "true" ]]; then
    mkdir -p "${HERMES_HOME}"
    if [[ ! -f "${HERMES_HOME}/config.yaml" ]]; then
        cp "${CONFIG_TEMPLATE}" "${HERMES_HOME}/config.yaml"
    fi
fi

echo "Zip install complete."
echo "Virtualenv python: ${PYTHON_VENV_BIN}"
echo "Hermes home: ${HERMES_HOME}"
