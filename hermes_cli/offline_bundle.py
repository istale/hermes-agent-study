"""Helpers for building and installing Hermes offline bundles."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


OFFLINE_EXTRA = "offline"
OFFLINE_NODE_PROJECTS = ("ui-tui",)
OFFLINE_TUI_ARCHIVE_NAME = "ui-tui-node_modules.tgz"
DEFAULT_LLM_BASE_URL = "http://127.0.0.1:11434/v1"
DEFAULT_MODEL_NAME = "local-model"
DEFAULT_API_SERVER_HOST = "127.0.0.1"
DEFAULT_API_SERVER_PORT = 8642


def offline_project_requirement(project_root: str | Path = ".") -> str:
    """Return the local-project requirement string for offline installs."""
    return f"{Path(project_root).resolve()}[{OFFLINE_EXTRA}]"


def render_offline_config(
    *,
    llm_base_url: str = DEFAULT_LLM_BASE_URL,
    model_name: str = DEFAULT_MODEL_NAME,
    api_server_host: str = DEFAULT_API_SERVER_HOST,
    api_server_port: int = DEFAULT_API_SERVER_PORT,
    api_server_enabled: bool = True,
) -> dict[str, Any]:
    """Return a minimal offline-first config file."""
    return {
        "model": {
            "default": model_name,
            "provider": "custom",
            "base_url": llm_base_url,
        },
        "toolsets": ["hermes-cli", "hermes-api-server"],
        "platform_toolsets": {
            "cli": ["hermes-cli"],
            "api_server": ["hermes-api-server"],
        },
        "platforms": {
            "api_server": {
                "enabled": api_server_enabled,
                "extra": {
                    "host": api_server_host,
                    "port": int(api_server_port),
                    "model_name": model_name,
                },
            },
        },
        "terminal": {
            "backend": "local",
            "cwd": ".",
            "timeout": 180,
            "lifetime_seconds": 300,
        },
        "auxiliary": {
            "compression": {"provider": "main"},
            "web_extract": {"provider": "main"},
            "session_search": {"provider": "main"},
            "skills_hub": {"provider": "main"},
            "approval": {"provider": "main"},
            "mcp": {"provider": "main"},
            "flush_memories": {"provider": "main"},
            "title_generation": {"provider": "main"},
        },
        "stt": {
            "enabled": False,
        },
    }


def build_bundle_manifest(
    *,
    llm_base_url: str = DEFAULT_LLM_BASE_URL,
    model_name: str = DEFAULT_MODEL_NAME,
    api_server_host: str = DEFAULT_API_SERVER_HOST,
    api_server_port: int = DEFAULT_API_SERVER_PORT,
) -> dict[str, Any]:
    """Return metadata describing the offline bundle layout."""
    return {
        "bundle_format": 1,
        "python_extra": OFFLINE_EXTRA,
        "python_requirement": f".[{OFFLINE_EXTRA}]",
        "node_projects": list(OFFLINE_NODE_PROJECTS),
        "tui_archive": OFFLINE_TUI_ARCHIVE_NAME,
        "recommended_config": {
            "llm_base_url": llm_base_url,
            "model_name": model_name,
            "api_server_host": api_server_host,
            "api_server_port": int(api_server_port),
        },
    }


def write_offline_config(path: str | Path, **kwargs: Any) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(
            render_offline_config(**kwargs),
            sort_keys=False,
            allow_unicode=False,
        ),
        encoding="utf-8",
    )
    return path


def write_bundle_manifest(path: str | Path, **kwargs: Any) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(build_bundle_manifest(**kwargs), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate Hermes offline-bundle metadata.")
    parser.add_argument("--write-config", help="Write an offline config YAML to this path.")
    parser.add_argument("--write-manifest", help="Write offline bundle metadata JSON to this path.")
    parser.add_argument("--llm-base-url", default=DEFAULT_LLM_BASE_URL)
    parser.add_argument("--model-name", default=DEFAULT_MODEL_NAME)
    parser.add_argument("--api-server-host", default=DEFAULT_API_SERVER_HOST)
    parser.add_argument("--api-server-port", type=int, default=DEFAULT_API_SERVER_PORT)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    kwargs = {
        "llm_base_url": args.llm_base_url,
        "model_name": args.model_name,
        "api_server_host": args.api_server_host,
        "api_server_port": args.api_server_port,
    }

    wrote_any = False
    if args.write_config:
        write_offline_config(args.write_config, **kwargs)
        wrote_any = True
    if args.write_manifest:
        write_bundle_manifest(args.write_manifest, **kwargs)
        wrote_any = True
    if not wrote_any:
        parser.error("nothing to do: pass --write-config and/or --write-manifest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
