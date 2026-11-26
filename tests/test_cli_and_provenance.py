import json
import subprocess
import sys

import pytest

from bengaluru_gis.cli import main
from bengaluru_gis.config import load_settings
from bengaluru_gis.provenance import fingerprint, make_manifest, sha256_file, write_json


def test_module_help(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "bengaluru_gis", "--help"],
        check=False,
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "{doctor,config,datasets,acquire,phase2}" in result.stdout


def test_doctor_and_config_are_offline(tmp_path, capsys):
    prefix = ["--root", str(tmp_path)]
    assert main([*prefix, "config", "validate"]) == 0
    assert json.loads(capsys.readouterr().out)["years"] == [2019, 2024]
    assert main([*prefix, "doctor", "--init-paths"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["remote"] == "NOT_CHECKED"
    assert report["independent_validation"] == "PENDING_REVIEW"
    assert (tmp_path / "outputs/maps").is_dir()


def test_blocked_cli_writes_diagnostic_history(tmp_path, capsys):
    args = ["--root", str(tmp_path), "datasets", "check"]
    assert main(args) == main(args) == 2
    directory = tmp_path / "outputs/provenance"
    assert len(list(directory.glob("ee_check_*.json"))) == 2
    manifest = json.loads((directory / "phase0_earth_engine_latest.json").read_text("utf-8"))
    assert manifest["status"] == "BLOCKED"
    assert manifest["details"]["remote_attempted"] is False
    assert manifest["details"]["checks"] == []
    assert manifest["data_status"] == "diagnostic"
    assert "missing_project" in capsys.readouterr().out


def test_manifest_records_checksums_and_excludes_project(tmp_path):
    config = tmp_path / "overrides.toml"
    config.write_text('[earth_engine]\nproject = "project-example"', encoding="utf-8")
    settings = load_settings(tmp_path, config)
    fixture = tmp_path / "fixture.txt"
    fixture.write_bytes(b"synthetic test bytes")
    manifest = make_manifest(
        settings,
        stage="test",
        status="PASSED",
        data_status="synthetic_test",
        inputs=[],
        outputs=[fixture],
        details={"reference_status": "PENDING_REVIEW"},
    )
    target = tmp_path / "manifest.json"
    write_json(target, manifest)
    text = target.read_text("utf-8")
    assert "project-example" not in text
    record = json.loads(text)
    assert record["outputs"] == [
        {"path": "fixture.txt", "sha256": sha256_file(fixture), "bytes": 20}
    ]
    assert record["config_sha256"] == fingerprint(record["config"])
    assert record["generated_at"].endswith("+00:00")
    with pytest.raises(ValueError):
        make_manifest(
            settings,
            stage="test",
            status="PASSED",
            data_status="unknown",
            inputs=[],
            outputs=[],
            details={},
        )
