"""Synthetic regression cases for the optional community integration example."""

from copy import deepcopy

import pytest

from examples.community_monitor import classify, collect, event


def observation():
    return {
        "repository": "example/project", "number": 1, "head_sha": "a" * 40,
        "base_sha": "b" * 40, "state": "open", "draft": False,
        "runs": [{"id": 1, "workflow_id": 9, "status": "completed", "conclusion": "success"}],
        "checks": [{"id": 1, "name": "tests", "status": "completed", "conclusion": "success"}],
    }


@pytest.mark.parametrize("conclusion, expected", [
    ("action_required", "workflow_authorization_required"),
    ("failure", "ci_failed"), ("cancelled", "ci_failed"),
    ("timed_out", "ci_failed"), ("success", "technical_review_required"),
])
def test_ci_states(conclusion, expected):
    data = observation()
    data["runs"][0]["conclusion"] = conclusion
    assert classify(data, ["tests"]) == expected


def test_empty_runs_and_unknown_required_checks_never_pass():
    data = observation()
    data["runs"] = []
    assert classify(data, ["tests"]) == "ci_missing"
    assert classify(observation(), []) == "required_checks_missing"
    assert classify(observation(), ["not-run"]) == "required_checks_missing"


def test_required_skipped_check_never_passes():
    data = observation()
    data["checks"][0]["conclusion"] = "skipped"
    assert classify(data, ["tests"]) == "ci_failed"


def test_latest_workflow_supersedes_old_failure_but_running_is_pending():
    data = observation()
    data["runs"].append({"id": 2, "workflow_id": 9, "status": "in_progress", "conclusion": None})
    data["runs"][0]["conclusion"] = "failure"
    assert classify(data, ["tests"]) == "ci_running"


def test_stable_event_identity_changes_on_head_and_outcome():
    data = observation()
    first = event(data, ["tests"])
    assert event(data, ["tests"])["event_id"] == first["event_id"]
    changed = deepcopy(data)
    changed["head_sha"] = "c" * 40
    assert event(changed, ["tests"])["event_id"] != first["event_id"]
    changed = deepcopy(data)
    changed["runs"][0]["conclusion"] = "failure"
    assert event(changed, ["tests"])["event_id"] != first["event_id"]
    assert first["discord"]["allowed_mentions"] == {"parse": []}
    assert first["approval_request"]["requires_human"] is True


def test_authorization_is_bound_to_exact_head_and_runs():
    data = observation()
    data["runs"][0]["conclusion"] = "action_required"
    ticket = event(data, ["tests"])["approval_request"]
    assert ticket["head_sha"] == data["head_sha"]
    assert ticket["run_ids"] == [1]
    assert ticket["action"] == "authorize_workflow_runs"


def test_superseded_authorization_and_closed_pr_never_request_run_approval():
    data = observation()
    data["runs"][0]["conclusion"] = "action_required"
    data["runs"].append({"id": 2, "workflow_id": 9, "status": "completed", "conclusion": "success"})
    result = event(data, ["tests"])
    assert result["state"] == "technical_review_required"
    assert result["approval_request"]["run_ids"] == []
    data["state"] = "closed"
    assert event(data, ["tests"])["approval_request"]["run_ids"] == []


def test_draft_does_not_enter_technical_review_queue():
    data = observation()
    data["draft"] = True
    assert classify(data, ["tests"]) == "draft"


def test_collector_checks_all_events_merge_sha_and_rejects_moving_head(monkeypatch):
    import examples.community_monitor as monitor

    called = []
    reads = 0

    def fake_api(path, collection=None):
        nonlocal reads
        called.append(path)
        if path.endswith("/pulls/1"):
            reads += 1
            return {"head": {"sha": "a" * 40 if reads == 1 else "d" * 40},
                    "base": {"sha": "b" * 40}, "merge_commit_sha": "c" * 40,
                    "state": "open", "draft": False}
        return []

    monkeypatch.setattr(monitor, "api", fake_api)
    with pytest.raises(ValueError, match="changed"):
        collect("example/project", 1)
    assert any("head_sha=" + "c" * 40 in path for path in called)
    assert all("event=" not in path for path in called)


def test_fork_run_without_pr_array_is_matched_by_head_repo_and_branch(monkeypatch):
    import examples.community_monitor as monitor

    def fake_api(path, collection=None):
        if path.endswith("/pulls/1"):
            return {"head": {"sha": "a" * 40, "ref": "fix/example",
                             "repo": {"full_name": "contributor/project"}},
                    "base": {"sha": "b" * 40}, "merge_commit_sha": None,
                    "state": "open", "draft": False}
        if "actions/runs" in path:
            run = {"id": 1, "workflow_id": 9, "name": "CI", "event": "pull_request",
                   "status": "completed", "conclusion": "success", "pull_requests": [],
                   "head_sha": "a" * 40, "head_branch": "fix/example",
                   "head_repository": {"full_name": "contributor/project"}}
            wrong_fork = {**run, "id": 2, "head_repository": {"full_name": "other/project"}}
            return [run, wrong_fork]
        return []

    monkeypatch.setattr(monitor, "api", fake_api)
    assert [r["id"] for r in collect("example/project", 1)["runs"]] == [1]


@pytest.mark.parametrize("repo", ["../project", "example/project?token=bad", "example/@everyone"])
def test_invalid_repositories_cannot_reach_network(repo, monkeypatch):
    import examples.community_monitor as monitor

    monkeypatch.setattr(monitor, "api", lambda *a: pytest.fail("must not call GitHub"))
    with pytest.raises(ValueError):
        collect(repo, 1)
