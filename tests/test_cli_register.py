from pathlib import Path

from typer.testing import CliRunner

from forkit.cli.main import app

runner = CliRunner()
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def test_register_missing_file(tmp_path, monkeypatch):
    monkeypatch.setenv("FORKIT_HOME", str(tmp_path / "home"))
    result = runner.invoke(app, ["register", "model", str(tmp_path / "missing.yaml")])
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert "file not found" in result.output


def test_register_invalid_yaml(tmp_path, monkeypatch):
    monkeypatch.setenv("FORKIT_HOME", str(tmp_path / "home"))
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: [unclosed\n", encoding="utf-8")
    result = runner.invoke(app, ["register", "model", str(bad)])
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert "invalid YAML" in result.output


def test_register_non_mapping_yaml(tmp_path, monkeypatch):
    monkeypatch.setenv("FORKIT_HOME", str(tmp_path / "home"))
    lst = tmp_path / "list.yaml"
    lst.write_text("- item1\n- item2\n", encoding="utf-8")
    result = runner.invoke(app, ["register", "agent", str(lst)])
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert "expected a YAML mapping" in result.output


def test_register_missing_required_field(tmp_path, monkeypatch):
    monkeypatch.setenv("FORKIT_HOME", str(tmp_path / "home"))
    incomplete = tmp_path / "incomplete.yaml"
    incomplete.write_text("name: demo\nversion: '1.0'\n", encoding="utf-8")
    result = runner.invoke(app, ["register", "model", str(incomplete)])
    assert result.exit_code == 1
    assert "Traceback" not in result.output
    assert "architecture" in result.output


def test_register_examples_succeed(tmp_path, monkeypatch):
    monkeypatch.setenv("FORKIT_HOME", str(tmp_path / "home"))
    res_model = runner.invoke(app, ["register", "model", str(EXAMPLES / "register_model.yaml")])
    assert res_model.exit_code == 0, res_model.output
    assert "Registered model:" in res_model.output

    valid_agent = tmp_path / "agent.yaml"
    valid_agent.write_text(
        "name: demo-agent\nversion: '1.0.0'\ncreator:\n  name: demo\nmodel_id: demo-model\n"
        "task_type: code-assistant\narchitecture: ReAct\n",
        encoding="utf-8",
    )
    res_agent = runner.invoke(app, ["register", "agent", str(valid_agent)])
    assert res_agent.exit_code == 0, res_agent.output
    assert "Registered agent:" in res_agent.output
