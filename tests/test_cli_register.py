from pathlib import Path

import pytest
from typer.testing import CliRunner

from forkit.cli import main as cli

runner = CliRunner()
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture(autouse=True)
def isolated_registry(tmp_path, monkeypatch):
    root = tmp_path / "registry"
    monkeypatch.setattr(cli, "_REGISTRY_ROOT", root)
    return root


def assert_error(result, message):
    assert result.exit_code == 1
    assert result.stdout == ""
    assert len(result.stderr.strip().splitlines()) == 1
    assert message in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("kind", ["model", "agent"])
def test_register_missing_file(tmp_path, kind):
    result = runner.invoke(cli.app, ["register", kind, str(tmp_path / "missing.yaml")])
    assert_error(result, "file not found")


@pytest.mark.parametrize("kind", ["model", "agent"])
def test_register_invalid_yaml(tmp_path, kind):
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: [unclosed\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["register", kind, str(bad)])
    assert_error(result, "invalid YAML")
    assert "line 2, column 1" in result.stderr


@pytest.mark.parametrize("kind", ["model", "agent"])
@pytest.mark.parametrize("contents", ["- item1\n- item2\n", "", "null\n", "42\n"])
def test_register_non_mapping_yaml(tmp_path, kind, contents):
    lst = tmp_path / "list.yaml"
    lst.write_text(contents, encoding="utf-8")
    result = runner.invoke(cli.app, ["register", kind, str(lst)])
    assert_error(result, "expected a YAML mapping")


@pytest.mark.parametrize("kind, missing", [("model", "architecture"), ("agent", "model_id")])
def test_register_missing_required_field(tmp_path, kind, missing):
    incomplete = tmp_path / "incomplete.yaml"
    incomplete.write_text("name: demo\nversion: '1.0'\n", encoding="utf-8")
    result = runner.invoke(cli.app, ["register", kind, str(incomplete)])
    assert_error(result, missing)


@pytest.mark.parametrize("kind", ["model", "agent"])
def test_register_non_utf8_file(tmp_path, kind):
    source = tmp_path / "binary.yaml"
    source.write_bytes(b"\xff\xfe\xff")
    result = runner.invoke(cli.app, ["register", kind, str(source)])
    assert_error(result, "expected UTF-8 text")


@pytest.mark.parametrize("kind", ["model", "agent"])
def test_register_unreadable_file(tmp_path, monkeypatch, kind):
    source = tmp_path / "unreadable.yaml"
    original = Path.read_text

    def read_text(path, *args, **kwargs):
        if path == source:
            raise PermissionError("permission denied")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)
    result = runner.invoke(cli.app, ["register", kind, str(source)])
    assert_error(result, "cannot read")


def test_register_examples_succeed(tmp_path, isolated_registry):
    res_model = runner.invoke(cli.app, ["register", "model", str(EXAMPLES / "register_model.yaml")])
    assert res_model.exit_code == 0, res_model.output
    assert "Registered model:" in res_model.output
    assert res_model.stderr == ""
    model_id = res_model.stdout.strip().split()[-1]
    assert (isolated_registry / "models" / f"{model_id}.json").exists()

    valid_agent = tmp_path / "agent.yaml"
    valid_agent.write_text(
        f"name: demo-agent\nversion: '1.0.0'\ncreator:\n  name: demo\nmodel_id: {model_id}\n"
        "task_type: code-assistant\narchitecture: ReAct\n",
        encoding="utf-8",
    )
    res_agent = runner.invoke(cli.app, ["register", "agent", str(valid_agent)])
    assert res_agent.exit_code == 0, res_agent.output
    assert "Registered agent:" in res_agent.output
    assert res_agent.stderr == ""
    agent_id = res_agent.stdout.strip().split()[-1]
    assert (isolated_registry / "agents" / f"{agent_id}.json").exists()
