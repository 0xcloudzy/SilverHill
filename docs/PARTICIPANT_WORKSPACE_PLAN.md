# Participant workspace and service lifecycle plan

Recorded 5 November 2026. This is an agreed direction and an implementation
checklist, not final competition rules. Updated 6 November: common-shell code and
local runc source/control tests pass; production gVisor/SSH validation is open.
See [implementation](COMMON_WORKSPACE.md).

7-8 November update: native common folders, brokered controls, reset recovery and
actual two-team loopback common SSH now pass. Final participant-device VPN,
guarded networking, complete scored game and final fleet acceptance remain
open; see the current [master checklist](../checked_test.md). Earlier proposed
competition timing and tie rules below are still proposals.

8 November: private native game wiring now passes real flags/checkers,
diagnostic accepted capture/leaderboard, flag-ID HTTP feed and patch/history.
That does not close the actual participant solve or final access gates. Native
revision-2 source transfer now passed all seven two-team SSH/SFTP/modern-SCP
checks with clean removal, enabling the intended local-editor workflow in the
validated pilot. [Transfer acceptance](../infra/pilot/NATIVE_WORKSPACE_TRANSFER.md).
Active-transfer/reset overlap, combined session budget, memory peaks and final
external-device access remain open. The old frozen common-SSH pilot continues
to reject transfers; deployment must explicitly select the validated new gate
and workspace image.

## Team entry point

The organizer wants participants to SSH into one common workspace for their
team, browse all of that team's challenge sources, and choose which service to
work on. New code maps default SSH to an assigned common workspace. The previous
deployed practice still opens a named service and was not changed in this phase.

Proposed layout:

```text
/workspace/challenges/
  secretbin/
  another-service/
```

Use a restricted team workspace environment, with only the assigned team's
source mounts. Each challenge application continues to run in its own isolated
container. Starting or stopping a challenge must not remove workspace access.
Do not expose the host shell, Docker socket, host filesystem, other teams'
volumes, checker material, solutions or infrastructure credentials.

## Participant-controlled services

Teams should be able to start their own challenge services, view status/logs,
restart after editing, and reset source without deleting persistent application
data. Start/stop are implemented behind the broker with a disabled-by-default
feature flag and boundary tests. Native two-team broker/gVisor/common-SSH
validation has passed, including start/stop, retained data and source reset.
Final external participant deployment and fleet validation remain open.

Implemented in-workspace commands, for use after the new deployment is validated.
The broker now accepts exact two-word SSH `start SERVICE` and `stop SERVICE`
requests only when the organizer separately enables and validates the feature:

```sh
silverhill start secretbin
silverhill stop secretbin
silverhill status secretbin
silverhill logs secretbin
silverhill restart secretbin
silverhill reset-source secretbin
```

These must use the trusted access broker. Derive the team from the authenticated
account, validate only its assigned targets, retain resource/network/storage
checks, and bound concurrent actions and operation frequency. A participant
must not acquire host Docker privileges to manage a service.

## Startup and scoring

Accepted direction: support team-controlled startup. Proposed competition flow:
services begin stopped; everyone receives a common unscored setup period, then
all teams enter scored rounds at the same announced time. Ten minutes was
suggested for setup; its exact length and the stopped initial state still need
to be frozen in the published rules before deployment.

Our current engine awards SLA from periodic checker outcomes. It does not
automatically rank teams by the number of seconds taken to start a service.
Two teams starting at different times can earn equal SLA if they pass the same
scored checks. Check legitimate application behavior and retained flags, not
just whether the process or health endpoint responds.

Equal SLA is normal. Do not manufacture differences through random startup
delays, unequal access times or organizer-host performance differences. Attack
captures and defense should contribute to competition results. A tie-break
policy remains undecided and must be published and tested separately; do not
silently change the scoring formula or pretend manual startup prevents ties.

## What a complete rehearsal means

The organizer clarified that playing a challenge means the complete sequence:
game-engine flag placement, participant attack on an opponent's application,
accepted flag submission, visible leaderboard change, and a defensive patch
that preserves legitimate checks while blocking the intended attack.

The 4 November VPN/SSH/edit/restart/reset practice passed within its recorded
scope. It did not certify that complete scored game. Keep the two claims
separate in updates and test records.

## Implementation and acceptance reminders

Checked functional items below cover two teams and SecretBin; final six-service
fleet and external participant acceptance remain separate.

- [x] Build the common team workspace and document its actual SSH entry command.
- [x] Show all and only the assigned team's editable challenge files.
- [x] Keep the workspace usable when every application service is stopped.
- [x] Add controlled start/stop with existing broker identity and safety checks.
- [x] Verify shared source edits reach only the matching team's application.
- [x] Verify restart retains source/data; source reset restores the exact starter and retains data.
- [x] Reject wrong-team targets, host commands, Docker access and extra mounts.
- [ ] Freeze initial service state, setup duration, first scored round and reset semantics.
- [ ] Verify startup before/after a check boundary produces the documented SLA result.
- [ ] Test stopped services, broken legitimate behavior and historical flag loss.
- [ ] Complete the real challenge-to-engine-to-submission-to-leaderboard rehearsal.
- [ ] Agree, publish and test the tie-break policy, including genuinely equal scores.
- [ ] Measure workspace overhead and full challenge load before choosing event VM size.

Bring this plan back into discussion when implementing participant access,
preparing friend rehearsals or finalizing event rules. Do not mark items complete
from source review, screenshots of a shell, or a previous service-only pilot.

9 November native integration result: two synthetic encrypted peers exercised
the actual gateway/common SSH/SFTP, own-source editing, service controls,
controller/checker flags, diagnostic accepted capture/scoreboard, patch/history
and retained-data resets together; all seven groups and cleanup passed.
[Evidence](../infra/evidence/azure-arm-participant-stack-20261108-6.json).
The unchecked real participant game row above stays open: the flag was obtained
through an organizer diagnostic, not an external participant's intended solve.
