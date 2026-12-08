"""Optional, read-only GitHub monitor. Emit events for Slack/Discord adapters.

Run with `python -m examples.community_monitor OWNER/REPO NUMBER ...`.
Uses the authenticated `gh` CLI; never executes PR code or writes to GitHub/chat.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone

from forkit.domain.hashing import HashEngine

REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
SHA = re.compile(r"[a-f0-9]{40}\Z")


def api(path: str, collection: str | None = None):
    """Fetch every page; API/auth/rate-limit failures fail the observation."""
    command = ["gh", "api", "--hostname", "github.com", path]
    if collection is not None:
        command.extend(["--paginate", "--slurp"])
    result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60)
    data = json.loads(result.stdout)
    if collection is None:
        return data
    return [item for page in data for item in (page if collection == "" else page[collection])]


def collect(repo: str, number: int) -> dict:
    """Use both head and merge SHA; never rely only on pull_request run filtering."""
    if not REPOSITORY.fullmatch(repo) or number < 1:
        raise ValueError("Expected OWNER/REPO and a positive PR number")
    prefix = f"repos/{repo}"
    pr = api(f"{prefix}/pulls/{number}")
    head = pr["head"]["sha"]
    merge = pr.get("merge_commit_sha")
    runs = {}
    checks = {}
    for sha in dict.fromkeys([head, merge]):
        if not sha:
            continue
        for run in api(f"{prefix}/actions/runs?head_sha={sha}&per_page=100", "workflow_runs"):
            # A matching SHA alone does not establish that a workflow tested this PR.
            associated = any(p["number"] == number for p in run.get("pull_requests", []))
            # Fork runs can have an empty pull_requests array, even after approval.
            associated = associated or (
                run.get("head_sha") == head
                and run.get("head_branch") == pr["head"].get("ref")
                and run.get("head_repository", {}).get("full_name")
                == (pr["head"].get("repo") or {}).get("full_name")
            )
            if run["event"] == "pull_request" and associated:
                runs[run["id"]] = {k: run.get(k) for k in (
                    "id", "name", "status", "conclusion", "run_attempt", "workflow_id", "event",
                )}
        for check in api(f"{prefix}/commits/{sha}/check-runs?per_page=100", "check_runs"):
            if check.get("app", {}).get("slug") == "github-actions":
                checks[check["id"]] = {k: check.get(k) for k in (
                    "id", "name", "status", "conclusion", "started_at",
                )}
    # Detect a new push during collection rather than combining two revisions.
    current = api(f"{prefix}/pulls/{number}")
    if current["head"]["sha"] != head or current["base"]["sha"] != pr["base"]["sha"]:
        raise ValueError("PR changed during collection; retry")
    return {
        "repository": repo, "number": number, "head_sha": head,
        "base_sha": pr["base"]["sha"], "state": current["state"], "draft": current["draft"],
        "runs": sorted(runs.values(), key=lambda r: r["id"]),
        "checks": sorted(checks.values(), key=lambda r: r["id"]),
    }


def latest_runs(runs: list[dict]) -> list[dict]:
    """Retried/superseded executions cannot mask the latest workflow execution."""
    latest = {}
    for run in sorted(runs, key=lambda r: (r["id"], r.get("run_attempt") or 1)):
        latest[run["workflow_id"]] = run
    return list(latest.values())


def classify(observation: dict, required_checks: list[str]) -> str:
    """CI state only. Passing CI always still needs independent technical review."""
    if observation["state"] != "open":
        return "closed"
    runs = latest_runs(observation["runs"])
    if any(r["conclusion"] == "action_required" for r in runs):
        return "workflow_authorization_required"
    if not runs:
        return "ci_missing"
    if any(r["status"] != "completed" for r in runs):
        return "ci_running"
    if any(r["conclusion"] not in ("success", "skipped", "neutral") for r in runs):
        return "ci_failed"
    checks = {}
    for check in sorted(observation["checks"], key=lambda c: (c.get("started_at") or "", c["id"])):
        checks[check["name"]] = check
    if not required_checks or any(name not in checks for name in required_checks):
        return "required_checks_missing"
    if any(checks[name]["status"] != "completed" for name in required_checks):
        return "ci_running"
    if any(checks[name]["conclusion"] != "success" for name in required_checks):
        return "ci_failed"
    return "draft" if observation.get("draft") else "technical_review_required"


def event(observation: dict, required_checks: list[str]) -> dict:
    repo, number, head = (observation[k] for k in ("repository", "number", "head_sha"))
    if not REPOSITORY.fullmatch(repo) or not SHA.fullmatch(head) or not isinstance(number, int) or number < 1:
        raise ValueError("Invalid observation identity")
    state = classify(observation, required_checks)
    url = f"https://github.com/{repo}/pull/{number}"
    # Core canonical serialization binds each event to the normalized evidence.
    evidence = {"observation": observation, "required_checks": sorted(required_checks), "state": state}
    digest = HashEngine.hash_dict(evidence)
    run_ids = sorted(r["id"] for r in latest_runs(observation["runs"])
                     if r["conclusion"] == "action_required" and state != "closed")
    text = f"{repo} #{number}: {state}. Head {head}. {url}"
    return {
        "schema_version": 1, "event_id": digest, "evidence_sha256": digest,
        "route": "maintainers" if state in (
            "workflow_authorization_required", "ci_missing", "ci_failed", "required_checks_missing",
        ) else "review_queue",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        **evidence,
        "approval_request": {
            "action": "authorize_workflow_runs" if run_ids else "review_in_github",
            "repository": repo, "pr_number": number, "head_sha": head, "run_ids": run_ids,
            "decision_url": url, "requires_human": True,
        },
        "slack": {"text": text, "unfurl_links": False, "unfurl_media": False},
        "discord": {"content": text, "allowed_mentions": {"parse": []}},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("numbers", type=int, nargs="+")
    parser.add_argument("--required-check", action="append", default=[])
    args = parser.parse_args()
    try:
        # Buffer the batch so a collection failure never emits a partial healthy report.
        events = [event(collect(args.repository, n), args.required_check) for n in args.numbers]
    except (subprocess.SubprocessError, ValueError, KeyError, OSError):
        # Avoid dumping command output or credentials from the environment.
        print(json.dumps({"state": "observation_failed", "requires_human": True}))
        return 1
    print(json.dumps(events, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
