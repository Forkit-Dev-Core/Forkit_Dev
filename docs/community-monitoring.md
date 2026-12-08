# Community monitoring integration

The [operating charter and dated maintainer handoff](https://github.com/Forkit-Dev-Core/Forkit_Dev/pull/36)
are proposed separately from this integration implementation. Read them for the
vision, responsibilities and current work before configuring delivery.

The optional `examples/community_monitor.py` is a read-only event producer for a
unified GitHub, Slack and Discord service. It uses Core's existing `HashEngine`
to fingerprint normalized observations. A fingerprint records evidence consistency;
it does not certify a review, authorize a workflow, or create an AI Passport for
a human contributor. The Core library and local service need no remote account.

## Run on demand

Install Core locally and authenticate the GitHub CLI using a read-only identity.
Run from the repository root:

```bash
python -m examples.community_monitor Forkit-Dev-Core/Forkit_Dev 31 32 --required-check python --required-check web --required-check validate-example-passport
python -m examples.community_monitor Forkit-Dev-Core/footprints 20 21 22 --required-check 'Footprints tests' --required-check 'Footprints tests (Windows)'
```

Output is JSON containing the observation, classification, SHA-256 evidence ID,
maintainer/review route, exact-head approval request, and Slack and Discord payloads.
This example sends no messages and performs no GitHub mutations. API failures exit
1 with `observation_failed`, never a healthy empty report. Both head and merge SHAs
are checked, all run events are queried, pages are collected, unrelated runs are
excluded, and head/base movement invalidates the observation. Supply the actual
required check names; an empty configuration cannot produce a passing CI state.
Repository rules remain the source of truth for merging. This is a queue, not a
replacement for branch protection or technical review.

## State and escalation

| State | Route and next action |
| --- | --- |
| `workflow_authorization_required` | Maintainer inspects all changed code, workflows, dependencies and scripts, then authorizes only the listed runs at the inspected head. |
| `ci_missing` | Maintainer checks head and merge commits, all events, workflow enablement, trigger/path rules, Actions permissions, and whether an automation token suppressed events. An empty list is never a pass. |
| `required_checks_missing` | Maintainer checks configured names and GitHub rules; do not lower required checks to clear the queue. |
| `ci_running` | Wait for a terminal state; a new observation records changes. |
| `ci_failed` | Maintainer triages logs, separates code failures from infrastructure problems, and records the next action. |
| `technical_review_required` | Independent reviewer examines code and behavior; passing checks alone do not authorize a merge. |
| `draft` | Wait for the author to mark the passing PR ready for review. |
| `closed` | Resolve the corresponding integration incident after verifying merged versus closed status in GitHub. |
| `observation_failed` | Integration alerts its operator and retries with backoff; preserve the last known state as stale. |

The integration service should persist an incident keyed by repository, PR number
and head SHA. Fan out each `event_id` through a durable outbox, recording successful
delivery separately for Slack and Discord. Retry a failed destination without
resending to a successful one. A restarted poller must retain its outbox. Preserve
the previous incident and emit recovery when a blocked state clears. Do not mark
an event delivered merely because it was printed or queued. Configure escalation
owners and elapsed-time thresholds in the service; unresolved incidents escalate
once per threshold, rather than producing a message on every poll.

## Human decisions

Slack and Discord notifications link to GitHub for decisions. Emoji reactions,
free-form replies and model output cannot grant approval. Authorizing an Actions
run and approving a merge are separate decisions. Re-fetch the PR head, run SHA,
run status and maintainer permission immediately before any authorized mutation;
discard the request on head change. Keep read-only monitoring credentials separate
from the identity that performs a human-approved action. Record action, actor,
repository, PR, head SHA, run IDs, evidence ID, timestamp and resulting GitHub URL
in the service's audit log. Never relax the global fork approval policy or execute
untrusted code under `pull_request_target` to clear an incident.

Release verification is a separate manual lane: verify the published tag commit,
release/prerelease status, ZIP and checksum download URLs, exact downloaded ZIP
digest, build attestation and source workflow, then the extracted Windows launch,
discovery and Passport registration/recheck flow. CI success alone cannot close
that lane. Keep a release owner and an independent verifier on the record.

## Beginner work availability

Before advertising `good first issue`, search open PR bodies and issue timelines
for references and closing links, then inspect competing PRs for the same scope.
When a PR claims a starter task, remove its availability label and put a prominent
in-review link in the issue body. Keep it open until the accepted PR merges; closing
an issue early can hide unmet acceptance criteria. Re-advertise only after an
explicit maintainer decision if work is abandoned. New tasks need starting files,
small scope, reproducible expected behavior, test commands and acceptance criteria.

## Deployment boundary

This PR supplies the producer and shared event contract. The existing integration
repository, delivery channels, authenticated actor mapping, durable outbox and
operator configuration must be connected and tested there before calling this
live. Synthetic tests cover authorization, absent CI, failed/cancelled runs,
required checks, moving heads and event identity. No standing monitor or scheduler
is installed by this example.
