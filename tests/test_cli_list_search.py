"""User-facing regression tests for the list and search commands."""

import pytest
from typer.testing import CliRunner

from forkit.cli import main as cli
from forkit.registry import LocalRegistry
from forkit.schemas import AgentPassport, ModelPassport


@pytest.fixture()
def registry(tmp_path, monkeypatch):
    root = tmp_path / "registry"
    monkeypatch.setattr(cli, "_REGISTRY_ROOT", root)
    registry = LocalRegistry(root)
    registry.init()
    return registry


@pytest.fixture()
def passports(registry):
    model = ModelPassport(
        name="cedar-model",
        version="1.0.0",
        creator={"name": "Example Lab"},
        task_type="text-generation",
        architecture="transformer",
        status="active",
    )
    draft_model = ModelPassport(
        name="maple-model",
        version="2.0.0",
        creator={"name": "Sample Team"},
        task_type="text-generation",
        architecture="transformer",
        status="draft",
    )
    registry.register_model(model)
    registry.register_model(draft_model)

    agent = AgentPassport(
        name="cedar-agent",
        version="1.1.0",
        creator={"name": "Example Lab"},
        model_id=model.id,
        task_type="customer-support",
        architecture="ReAct",
        status="active",
    )
    draft_agent = AgentPassport(
        name="birch-agent",
        version="1.0.0",
        creator={"name": "Sample Team"},
        model_id=draft_model.id,
        task_type="customer-support",
        architecture="ReAct",
        status="draft",
    )
    registry.register_agent(agent)
    registry.register_agent(draft_agent)
    return model, draft_model, agent, draft_agent


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["list"], "No passports found."),
        (["search", "missing"], "No results."),
    ],
)
def test_empty_registry(registry, args, message):
    result = CliRunner().invoke(cli.app, args)

    assert result.exit_code == 0, result.output
    assert result.stderr == ""
    assert result.stdout == f"{message}\n"


@pytest.mark.parametrize(
    ("options", "expected_indices"),
    [
        ([], (0, 1, 2, 3)),
        (["--type", "model"], (0, 1)),
        (["--type", "agent"], (2, 3)),
        (["--status", "active"], (0, 2)),
        (["--type", "model", "--status", "active"], (0,)),
        (["--type", "agent", "--status", "active"], (2,)),
    ],
)
def test_list_filters(passports, options, expected_indices):
    result = CliRunner().invoke(cli.app, ["list", *options])

    expected = []
    for index in expected_indices:
        passport = passports[index]
        expected.append(
            f"[{passport.passport_type:5}] {passport.id[:16]}... "
            f"{passport.name} v{passport.version}  ({passport.status.value})"
        )
    assert result.exit_code == 0, result.output
    assert result.stderr == ""
    assert sorted(result.stdout.splitlines()) == sorted(expected)


def test_list_without_matching_status(passports):
    result = CliRunner().invoke(cli.app, ["list", "--status", "revoked"])

    assert result.exit_code == 0, result.output
    assert result.stderr == ""
    assert result.stdout == "No passports found.\n"


@pytest.mark.parametrize(
    ("query", "expected_indices"),
    [
        ("maple-model", (1,)),
        ("cedar", (0, 2)),
        ("Example Lab", (0, 2)),
        ("Sample Team", (1, 3)),
    ],
)
def test_search_by_name_or_creator(passports, query, expected_indices):
    result = CliRunner().invoke(cli.app, ["search", query])

    expected = []
    for index in expected_indices:
        passport = passports[index]
        expected.append(
            f"[{passport.passport_type:5}] {passport.id[:16]}... "
            f"{passport.name} v{passport.version}"
        )
    assert result.exit_code == 0, result.output
    assert result.stderr == ""
    assert sorted(result.stdout.splitlines()) == sorted(expected)


def test_search_without_matches(passports):
    result = CliRunner().invoke(cli.app, ["search", "unmatched-query"])

    assert result.exit_code == 0, result.output
    assert result.stderr == ""
    assert result.stdout == "No results.\n"
