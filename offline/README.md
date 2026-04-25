# Hermes Offline Install

This fork supports an offline-first deployment model for environments where:

1. The repo is downloaded on a machine with limited internet access.
2. Files are transferred into the air-gapped machine over USB.
3. `pip` and `npm` on the offline machine are available only in a constrained, audited way.

## Primary flow: zip install

This is the main path for enterprise-controlled environments.

### 1. On the connected machine

Download the repo zip from GitHub.

### 2. Transfer to the offline machine

Copy the repo zip to the offline machine over USB, then extract it.

### 3. On the offline machine, from the extracted repo root

```bash
./scripts/install-from-zip.sh
```

The installer will:

- create `venv/` if needed
- install `.[offline]` using your enterprise-approved Python package source
- run `npm ci` in `ui-tui/` using your enterprise-approved npm registry
- write `~/.hermes/config.yaml` if it does not already exist

If your environment requires explicit registry settings:

```bash
export PIP_INDEX_URL=https://your-enterprise-pypi/simple
export PIP_EXTRA_INDEX_URL=https://your-enterprise-pypi-extra/simple
export NPM_CONFIG_REGISTRY=https://your-enterprise-npm/
./scripts/install-from-zip.sh
```

## Optional flow: prebuilt offline bundle

Use this only if you want to pre-package Python wheels and TUI dependencies on another machine.

```bash
./scripts/build-offline-bundle.sh --output ./dist/offline-bundle
./scripts/install-offline-bundle.sh --bundle /path/to/offline-bundle
```

## Runtime modes

- `hermes --tui` for the local terminal UI
- `hermes gateway run` with `platforms.api_server.enabled=true` for Open WebUI

Open WebUI can point at the Hermes API server:

- base URL: `http://127.0.0.1:8642/v1`

## Notes

- Messaging channels are intentionally excluded from the offline profile.
- The zip-install path avoids `git clone`, `curl`, and `wget`.
- The offline bundle path is additive: upstream Hermes can still be merged normally because the core agent loop is left mostly untouched.
