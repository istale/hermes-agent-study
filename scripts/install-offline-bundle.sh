#!/bin/bash
set -euo pipefail

ROOT_DIR="$(pwd)"
BUNDLE_DIR=""
PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${ROOT_DIR}/venv"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
WRITE_CONFIG=true
SKIP_PYTHON_INSTALL=false
SKIP_TUI_RESTORE=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --bundle)
            BUNDLE_DIR="$2"
            shift 2
            ;;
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
        --skip-tui-restore)
            SKIP_TUI_RESTORE=true
            shift
            ;;
        --no-write-config)
            WRITE_CONFIG=false
            shift
            ;;
        -h|--help)
            cat <<'EOF'
Usage: install-offline-bundle.sh --bundle DIR [options]

  --bundle DIR            Offline bundle directory created by build-offline-bundle.sh
  --python BIN            Python executable used to create the venv
  --venv DIR              Virtualenv directory (default: ./venv)
  --hermes-home DIR       Hermes home directory (default: ~/.hermes)
  --skip-python-install   Skip pip installation of .[offline]
  --skip-tui-restore      Skip restoring ui-tui/node_modules from the bundle
  --no-write-config       Do not write ~/.hermes/config.yaml
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 1
            ;;
    esac
done

if [[ -z "${BUNDLE_DIR}" ]]; then
    echo "--bundle is required" >&2
    exit 1
fi

if [[ ! -f "${ROOT_DIR}/pyproject.toml" ]]; then
    echo "Run this installer from the Hermes repo root." >&2
    exit 1
fi

if [[ ! -d "${BUNDLE_DIR}/wheelhouse" && "${SKIP_PYTHON_INSTALL}" != "true" ]]; then
    echo "Bundle wheelhouse not found: ${BUNDLE_DIR}/wheelhouse" >&2
    exit 1
fi

if [[ ! -d "${VENV_DIR}" ]]; then
    "${PYTHON_BIN}" -m venv "${VENV_DIR}"
fi

PIP_BIN="${VENV_DIR}/bin/pip"
PYTHON_VENV_BIN="${VENV_DIR}/bin/python"

if [[ "${SKIP_PYTHON_INSTALL}" != "true" ]]; then
    "${PIP_BIN}" install \
        --no-index \
        --find-links "${BUNDLE_DIR}/wheelhouse" \
        -e ".[offline]"
fi

if [[ "${SKIP_TUI_RESTORE}" != "true" && -f "${BUNDLE_DIR}/node/ui-tui-node_modules.tgz" ]]; then
    rm -rf "${ROOT_DIR}/ui-tui/node_modules"
    tar -xzf "${BUNDLE_DIR}/node/ui-tui-node_modules.tgz" -C "${ROOT_DIR}/ui-tui"
fi

if [[ "${WRITE_CONFIG}" == "true" ]]; then
    mkdir -p "${HERMES_HOME}"
    if [[ ! -f "${HERMES_HOME}/config.yaml" ]]; then
        cp "${BUNDLE_DIR}/config/config.offline.yaml" "${HERMES_HOME}/config.yaml"
    fi
fi

echo "Offline install complete."
echo "Virtualenv python: ${PYTHON_VENV_BIN}"
echo "Hermes home: ${HERMES_HOME}"
