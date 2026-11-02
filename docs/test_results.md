# Test results and limits

Updated 2 November 2026. [checked_test.md](../checked_test.md) is the detailed
performed/planned checklist. An implemented feature is not automatically a pass.

## Engine rehearsal

[50d report](../infra/evidence/50d-final-report.json): 50 teams, one diagnostic
service, six complete two-minute rounds. All 300 tasks/flags/checks completed,
with 50 OK results per round and no missing checks, checker restarts or OOM kills.
Peak checker memory was 1,144,057,856 bytes; maximum/p95 duration was
10.415/10.262 seconds. This run did not submit attack captures.

Earlier attempts remain recorded: checker OOM at 768 MiB, an incomplete final
round (390/400 checks), and an organizer-interrupted run (268/300 checks).
They are not counted as successful full rehearsals.

## Team access and source reset

The [first pilot](../infra/evidence/access-pilot-report.json) passed seven
checkpoints covering gVisor startup, authenticated restricted SSH, UID 1000,
source/data writes, management command rejection, restart retention and cooldown.
It failed during team 2's reset; its error reporting truncated the causal output.

The [second diagnostic](../infra/evidence/reset-diagnostic-20261102-1-report.json)
retained full bounded errors. All three resets failed in the first cycle; the
second cycle was skipped. Two failures included gVisor StartRoot EOF. Applications
were running afterward and cleanup reported no errors.

The [startup comparison](../infra/evidence/reset-startup-20261102-1-report.json)
tested PID ceilings 32, 64, 64, 32. One 32-slot helper failed with 20 PID-limit
events, both 64-slot helpers restored source, and a later 32-slot helper passed.
A successful 64-slot helper used 34 slots. The raw automated finding is mixed;
the observed limit pressure supports correcting the helper ceiling locally to 64.
See the [interpretation](../infra/evidence/reset-startup-20261102-1-analysis.md).

The [corrected validation](../infra/evidence/reset-validation-20261102-1-report.json)
passed all 13 checkpoints and all six resets: three authenticated teams, two cycles,
real SSH and gVisor. Each restored the HTTP starter, removed source edits, retained
its data marker and allowed logs. No operation or cleanup errors were recorded;
all ten original running containers were preserved. The organizer copied the
report and confirmed EC2 Stopped. This completes checklist A08/A09/A16 within the
neutral fixture scope. Its 64 MiB RAM storage does not establish host-reboot
persistence, disk quotas, real-service compatibility or full event isolation.

## Local suite

Thirty-nine tests cover roster bounds, actual-device enrollment, separate storage
plans, disabled access, caller/command/runtime/mount guards, data/source separation,
cooldown, error preservation, diagnostic cycle/timeout handling, resource-counter
retention and safe app restart on reset-helper failure. New coverage adds storage
plan/allocation/reserve bounds, mount/image/UUID/volume refusal, in-use detach,
storage-aware broker routing, isolated module loading and bounded pilot/shutdown
handling. Docker and privileged
operations are mocked. This does not certify a hostile production environment.

## Bounded disk storage — not yet run

The [backend](../infra/STORAGE.md) and [pilot](../infra/pilot/STORAGE_PILOT.md) are
prepared locally. Six 64-MiB filesystems will test disk-full/inode limits,
container restart, source reset and detach/reattach retention. No Linux mount,
gVisor/disk execution or new AWS session has occurred. A later successful remount
will still not establish host-reboot/automatic boot recovery or final volume scale.
The storage-aware broker path is locally tested; live SSH integration is pending.

## Remaining event gates

Real challenge patch/checker compatibility, durable quotas and reboot persistence,
compromised-service egress restrictions, final multi-host routing, real participant
devices over venue Internet, measured 70-team load, complete final recovery and a
five-hour elapsed rehearsal all remain open.
