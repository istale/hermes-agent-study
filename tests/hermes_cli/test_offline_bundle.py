from pathlib import Path
import json
import subprocess

import yaml

from hermes_cli.offline_bundle import (
    DEFAULT_API_SERVER_PORT,
    DEFAULT_LLM_BASE_URL,
    DEFAULT_MODEL_NAME,
    OFFLINE_EXTRA,
    OFFLINE_TUI_ARCHIVE_NAME,
    build_bundle_manifest,
    offline_project_requirement,
    render_offline_config,
    write_bundle_manifest,
    write_offline_config,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build-offline-bundle.sh"
INSTALL_SCRIPT = REPO_ROOT / "scripts" / "install-offline-bundle.sh"
ZIP_INSTALL_SCRIPT = REPO_ROOT / "scripts" / "install-from-zip.sh"


def test_offline_project_requirement_uses_offline_extra(tmp_path):
    requirement = offline_project_requirement(tmp_path)
    assert requirement == f"{tmp_path.resolve()}[{OFFLINE_EXTRA}]"


def test_render_offline_config_is_local_first():
    config = render_offline_config()

    assert config["model"]["provider"] == "custom"
    assert config["model"]["base_url"] == DEFAULT_LLM_BASE_URL
    assert config["model"]["default"] == DEFAULT_MODEL_NAME
    assert config["platform_toolsets"]["cli"] == ["hermes-cli"]
    assert config["platform_toolsets"]["api_server"] == ["hermes-api-server"]
    assert config["platforms"]["api_server"]["enabled"] is True
    assert config["platforms"]["api_server"]["extra"]["port"] == DEFAULT_API_SERVER_PORT
    assert config["stt"]["enabled"] is False
    assert "telegram" not in config["platform_toolsets"]


def test_build_bundle_manifest_describes_tui_archive():
    manifest = build_bundle_manifest()

    assert manifest["python_extra"] == OFFLINE_EXTRA
    assert manifest["python_requirement"] == ".[offline]"
    assert manifest["tui_archive"] == OFFLINE_TUI_ARCHIVE_NAME
    assert manifest["recommended_config"]["llm_base_url"] == DEFAULT_LLM_BASE_URL


def test_write_offline_config_and_manifest(tmp_path):
    config_path = tmp_path / "config.yaml"
    manifest_path = tmp_path / "manifest.json"

    write_offline_config(config_path, model_name="qwen-local")
    write_bundle_manifest(manifest_path, model_name="qwen-local")

    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert config["model"]["default"] == "qwen-local"
    assert manifest["recommended_config"]["model_name"] == "qwen-local"


def test_offline_bundle_scripts_are_valid_shell():
    for script in (BUILD_SCRIPT, INSTALL_SCRIPT, ZIP_INSTALL_SCRIPT):
        result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr


def test_install_script_uses_local_wheelhouse_and_offline_extra():
    content = INSTALL_SCRIPT.read_text(encoding="utf-8")

    assert "--no-index" in content
    assert "--find-links" in content
    assert '-e ".[offline]"' in content
    assert "config.offline.yaml" in content
    assert "ui-tui-node_modules.tgz" in content


def test_build_script_generates_metadata_and_tui_bundle():
    content = BUILD_SCRIPT.read_text(encoding="utf-8")

    assert "-m hermes_cli.offline_bundle" in content
    assert "pip download" in content
    assert "npm ci" in content
    assert "ui-tui-node_modules.tgz" in content


def test_zip_install_script_uses_offline_extra_and_no_network_bootstrap():
    content = ZIP_INSTALL_SCRIPT.read_text(encoding="utf-8")

    assert '-e ".[offline]"' in content
    assert "npm ci" in content
    assert "PIP_INDEX_URL" in content
    assert "NPM_CONFIG_REGISTRY" in content
    assert "curl -fsSL" not in content
    assert "wget http" not in content
    assert "git clone https://" not in content


def test_build_script_can_generate_minimal_bundle(tmp_path):
    output_dir = tmp_path / "bundle"
    result = subprocess.run(
        [
            "bash",
            str(BUILD_SCRIPT),
            "--output",
            str(output_dir),
            "--skip-wheelhouse",
            "--skip-tui-bundle",
            "--model-name",
            "airgap-qwen",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (output_dir / "config" / "config.offline.yaml").exists()
    assert (output_dir / "metadata" / "offline-manifest.json").exists()
    assert (output_dir / "install-offline-bundle.sh").exists()


def test_install_script_can_apply_offline_config_without_network(tmp_path):
    bundle_dir = tmp_path / "bundle"
    (bundle_dir / "config").mkdir(parents=True)
    (bundle_dir / "wheelhouse").mkdir(parents=True)
    config_path = bundle_dir / "config" / "config.offline.yaml"
    config_path.write_text("model:\n  default: offline-test\n", encoding="utf-8")

    venv_dir = tmp_path / "venv"
    hermes_home = tmp_path / "hermes-home"
    result = subprocess.run(
        [
            "bash",
            str(INSTALL_SCRIPT),
            "--bundle",
            str(bundle_dir),
            "--skip-python-install",
            "--skip-tui-restore",
            "--venv",
            str(venv_dir),
            "--hermes-home",
            str(hermes_home),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (venv_dir / "bin" / "python").exists()
    assert (hermes_home / "config.yaml").read_text(encoding="utf-8") == config_path.read_text(encoding="utf-8")


def test_zip_install_script_can_apply_offline_config_without_installing_deps(tmp_path):
    hermes_home = tmp_path / "hermes-home"
    venv_dir = tmp_path / "venv"
    result = subprocess.run(
        [
            "bash",
            str(ZIP_INSTALL_SCRIPT),
            "--skip-python-install",
            "--skip-npm-install",
            "--venv",
            str(venv_dir),
            "--hermes-home",
            str(hermes_home),
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (venv_dir / "bin" / "python").exists()
    assert (hermes_home / "config.yaml").exists()
