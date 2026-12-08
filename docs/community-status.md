# Community maintenance status

Verified 8 December 2026 at 21:02 Europe/Berlin from GitHub PRs, checks and issue
comments. This is a dated handoff, not a live dashboard. Refresh the linked records
before acting. Read the [operating charter](community-operations.md) for the stable
vision, responsibilities and approval boundaries.

## Immediate sequence

Review the operating charter as a focused documentation change, independently of
the unfinished integration. The project owner confirms direction and role
boundaries; an independent maintainer reviews the repository instructions.

1. **Independent reviewing maintainer:** review the current five PR heads below.
   Review requests are with `arpitasarker01`; acceptance and approval remain
   pending. Merge each PR only after approval and current required checks. Refresh
   remaining PRs after main changes and resolve any resulting conflicts or stale
   checks before proceeding.
2. **Project owner and release verifier:** record an accepted independent verifier
   and fresh Windows result in [Footprints #13](https://github.com/Forkit-Dev-Core/footprints/issues/13).
3. **Project owner:** acknowledge the claim on [Footprints #23](https://github.com/Forkit-Dev-Core/footprints/issues/23#issuecomment-7520819871).
   Its availability label has been removed; no competing implementation should start.
4. **Project owner and integration operator:** identify the existing GitHub–Slack–Discord
   service and accepted operator in [Core #34](https://github.com/Forkit-Dev-Core/Forkit_Dev/issues/34),
   keeping private configuration outside the public issue. Connect and test delivery
   and escalation before deployment or declaring the draft complete.

## Reviewed PR queue

All listed required checks pass at these heads. Each PR remains open and requires
independent approval. The agent's corrective work does not supply that approval.

| PR | Verified head | Technical state | Next action |
| --- | --- | --- | --- |
| [Core #31](https://github.com/Forkit-Dev-Core/Forkit_Dev/pull/31) | `14122a3` | Lowercase-only prefixes enforced; contributor commits retained; 382 local tests passed, with a separate 21-test registry rerun after fixing the regression fixture | Independent review |
| [Core #32](https://github.com/Forkit-Dev-Core/Forkit_Dev/pull/32) | `8dd58a0` | Concise YAML/schema errors, UTF-8 handling and registry isolation fixed; 395 local tests and fresh CI passed; technical COMMENT review recorded | Independent review |
| [Footprints #20](https://github.com/Forkit-Dev-Core/footprints/pull/20) | `ae5d2e2` | Download links, ZIP checksum and build attestation verified | Independent PR review; keep the release-verifier result distinct |
| [Footprints #21](https://github.com/Forkit-Dev-Core/footprints/pull/21) | `4f181bb` | Confidence counts each kind once; all reasons retained; shared contributor history updated; 63 Node and 56 Python tests passed, including fresh Windows packaging | Independent review |
| [Footprints #22](https://github.com/Forkit-Dev-Core/footprints/pull/22) | `c54d4ac` | Fresh Linux, Windows and package checks passed after reopening unchanged head; historical monitoring recorded older successful runs whose URLs later returned 404 | Independent review; cause of lost historical evidence remains unproven |

## Windows preview

[Preview.3](https://github.com/Forkit-Dev-Core/footprints/releases/tag/v0.1.0-preview.3)
is published from `f4a1ea541aeafd0cfdd4085dc8fd559c9280d39d`. The ZIP SHA-256 is
`7173f5563e0f2eccdf05e76ed2634ffe3d5245f554ad292b1c078435351a420d`.
Downloaded bytes, checksum asset and GitHub attestation agree with
[build 45506009856](https://github.com/Forkit-Dev-Core/footprints/actions/runs/45506009856).
The retained run-18 smoke artifact has the same digest. A fresh independent Windows
launch, discovery, synthetic Passport creation and recheck after relaunch is still
outstanding; the checklist is in #13. No new release or asset replacement is implied.

## Beginner work

| Issue | Availability |
| --- | --- |
| [Core #11](https://github.com/Forkit-Dev-Core/Forkit_Dev/issues/11), [Core #14](https://github.com/Forkit-Dev-Core/Forkit_Dev/issues/14), [Footprints #2](https://github.com/Forkit-Dev-Core/footprints/issues/2) | Occupied by Core #31, Core #32 and Footprints #21; availability labels removed; stay open until merge |
| [Core #33](https://github.com/Forkit-Dev-Core/Forkit_Dev/issues/33) | Available at this snapshot: isolated CLI list/search tests; no claim or corresponding PR found |
| [Footprints #23](https://github.com/Forkit-Dev-Core/footprints/issues/23) | Claim from `pebertoncel-sys` recorded on 8 December; acknowledgement pending; availability label removed; no PR found |
| [Footprints #24](https://github.com/Forkit-Dev-Core/footprints/issues/24) | Available at this snapshot: Home/End tab navigation; no claim or corresponding PR found |

Check issue comments again before offering or starting any task.

## Integration milestone

[Core #35](https://github.com/Forkit-Dev-Core/Forkit_Dev/pull/35) is a draft with
passing CI. It implements a read-only event producer, normalized Core evidence
hashes, exact-head/run approval requests and Slack/Discord payloads. Its original
code validation passed 393 tests, Ruff and wheel/source builds. The operating
charter and this status page are proposed as a separate documentation PR so their
adoption does not depend on completing live service wiring.

The existing service location and accepted deployment owner are not identified in
the work record. Durable delivery receipts, retries, deduplication, escalation
thresholds, actor mapping and end-to-end testing remain integration-service work.
Live Slack/Discord delivery and a recurring monitor are not enabled by this PR.
The handoff checklist is in [Core #34](https://github.com/Forkit-Dev-Core/Forkit_Dev/issues/34#issuecomment-7526977717).

## Separate backlog

- [Core #25](https://github.com/Forkit-Dev-Core/Forkit_Dev/pull/25) is the existing
  draft interoperability profile. It is not a new emergency or an approved
  identity-contract change; keep it separate from community integration.
- [Footprints #16](https://github.com/Forkit-Dev-Core/footprints/issues/16), the
  two-device/two-user pilot, still has no recorded outcome. It needs its own
  accepted scope, identity/storage/access decisions and evidence.
- [Footprints #14](https://github.com/Forkit-Dev-Core/footprints/issues/14) still
  invites testing preview.2. The project owner can update the community invitation
  to the current verified preview as part of community engagement.

## Documentation adoption

The Core documentation PR adds this charter/status pair and the agent entry point.
[Footprints #25](https://github.com/Forkit-Dev-Core/footprints/pull/25) is the dependent
agent entry point. Merge the reviewed Core documents first, then switch the
Footprints links to Core main and refresh its checks before merging the handoff.
Core #35 remains the separate draft implementation.

## Next handoff update

After any review, new push, merge, contributor claim or integration decision,
refresh this page from live sources. Include verification time, changed state,
source links and the next responsible role. Keep old evidence in GitHub history;
do not carry forward an old green result as approval of a new head.
