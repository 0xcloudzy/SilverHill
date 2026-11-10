# SilverHill: work now, validate on the 13th, run on the 14th

Confirmed: 14 November, 12:00-17:00 Asia/Kolkata; maximum 104 teams/234 people.
Expected attendance is about 50, but that is not a tested admission cap.
Scaling is proposed for 13 November. Five/six challenges are desired; only
SecretBin and ArchiveRoom have passed the combined private native rehearsal.

This timeline schedules [R01-R09](EVENT_RELEASE_CHECKLIST.md), not a replacement
for their acceptance criteria. Check a box only when its result exists. Time
boxes are priorities and targets, not promises to conceal unresolved failures.

## Current evidence

- [x] T00: Two-team/two-challenge native common SSH/SFTP, encrypted access,
  service controls, real checker/history, approved theme and final cleanup pass.
  Evidence: ../infra/evidence/native-multi-service-pass-20261110.json.
- [ ] Full player solve/submission/leaderboard/patch remains open.
- [ ] Final-host capacity, event-length reliability and event deployment remain open.

## The next 2-3 hours: finish the preparation candidate

| Window from starting | Work | Required output |
|---|---|---|
| 0-20 min | R01: record confirmed inputs, resource proposal and missing decisions | One event specification with explicit pending fields |
| 20-90 min | R02: assemble/review the event manifest and start/status/stop path using accepted code | Reproducible local candidate; exact image/checker mapping, guards, persistent state and fixed event window |
| 90-125 min | R04/R08: participant packs/check-in procedure and operator instructions | Private pack-generation/distribution plan, participant steps, backup/recovery/end-of-event commands |
| 125-165 min | R02/R03: targeted local validation with the two accepted services | Configuration checks, relevant regressions and explicit unresolved failures; clean local fixture teardown |
| 165-180 min | Review/freeze the candidate and handoff | Updated checklist, pushed public changes and private checksummed operator artifacts |

- [x] T01: Event specification recorded in EVENT_SPECIFICATION.md; confirmed team cap/people/time are not
  repeated questions. Pending: exact host SKU/CPU/RAM/disk/region/cost and test
  availability, final challenge deliveries/count, device/session policy and rules.
- [ ] T02: Prepare actual event manifest/deployment candidate. The 15-minute
  test package is not the event launcher. Preserve state on stop; no silent
  image/runtime fallback, unsupported roster truncation or deletion on rerun.
  Partial: offline event input builder and hash-verified private 50/104-team
  two-service candidates now pass configuration tests. Platform/database and
  native lifecycle integration remain open; see EVENT_INPUT_BUILDER.md.
  Update: real event-platform configuration now assembled and locally tested
  with both reference patches, checker/history and database-service restart.
  Native persistent-volume/lifecycle acceptance remains open; see EVENT_PLATFORM.md.
  Update: native installer/platform storage/lifecycle and fixed timer code now
  pass local tests. Actual mount/timer/access integration still needs a bounded
  native trial; see EVENT_NATIVE_LIFECYCLE.md. T02 is not fully accepted yet.
- [ ] T03: Prepare distribution and instructions using team IDs/names, distinct
  VPN profiles per device, team-scoped SSH and known-host verification. Include
  source download/upload and per-challenge start/logs/restart/reset.
- [ ] T04: Prepare operator readiness/monitoring/backup/restore/stop instructions
  and targeted local test evidence. Mark native operations as untested until run.
- [ ] T05: Freeze/push only the tested preparation candidate; retain failed runs
  and private author material. Record any work still open after three hours.

This block can finish preparation for the accepted services. It cannot certify
missing challenges, a VM not yet available, 104-team load or a five-hour soak in
three hours. Azure/network/resource changes still require the agreed approval.

## Before 13 November: remove external blockers

### Immediate two-challenge rehearsal path

Only SecretBin and ArchiveRoom are required for this rehearsal; do not wait for
the remaining event challenges or attempt full-roster provisioning on the small VM.

- [x] P01: Freeze the small native lifecycle trial package:512 MiB DB/64 MiB
  static contract, exact retained team-store identity/source checks, preservation
  of the46 old containers, bounded execution and independent shutdown. Existing
  local lifecycle/patch/interface results remain accepted within their scope.
  Prepared native-event-lifecycle-20261110-4; 26 Linux checks pass (Windows25
  pass/one skip), and the actual root installer/isolated CLI/checker modes pass.
  Native mounts, timer firing and integrated restart remain P02, not accepted here.
- [ ] P02: Obtain approval and run that native trial; require real quota/mount,
  start/stop/timer and integration results plus clean final preservation evidence.
- [ ] P03: Prepare a fresh external participant session with both challenges,
  approved theme/guide, VPN/SSH/SFTP credentials and restricted temporary public
  VPN access. Confirm participant readiness before starting its fixed session
  clock. Propose45-60 minutes of practice, subject to scoped approval; do not
  silently extend an old timed fixture or reuse retired keys.
- [ ] P04: Participant connects, enters the common shell, downloads/uploads source,
  starts both services, sees checker/SLA status, solves an opponent service,
  submits an engine-issued flag and observes the score change. Deploy a defensive
  patch and verify legitimate/history checks, logs, restart and source reset.
- [ ] P05: End the session, verify removal of temporary access/rules and owned
  test services, retire credentials and preserve data/results as agreed.

P01-P05 accept the two-challenge player experience and new lifecycle only. They
do not accept104-team load, missing final challenges or full-event readiness.

- [ ] T06: Host owner confirms final SKU, vCPU quota/availability, architecture,
  disk layout/performance, cost ceiling, resize downtime and early-13th access.
  Use VM_SIZING_14_NOVEMBER.md for 50/104-team candidates, not a capacity guarantee.
- [ ] T07: Receive each remaining challenge early enough for native runtime,
  checker/history, patch and resource/disk-pressure acceptance (R03). Recommended
  delivery cutoff: evening of 12 November; agree it with authors. Late arrivals
  do not bypass acceptance; explicitly freeze a smaller accepted set if needed.
- [ ] T08: Complete one external participant intended solve, accepted submission,
  leaderboard change and defensive patch with legitimate/history checks intact
  (R06). Use a separately approved session; do not generate diagnostic acceptance.
- [ ] T09: Resolve setup/start/tick/flag/scoring/tie/outage rules and actual roster/
  device/session policy. Prepare packs privately; publish participant guidance.

T06-T09 can proceed earlier; do not leave all integration until the 13th.

## 13 November: final hardware acceptance

- [ ] T10 - Morning: owner-approved resize/storage changes, preservation backup,
  then verify runtime, persistent mounts, guard-before-access ordering, public
  exposure, current inventory and all final services after the restart.
- [ ] T11 - Morning onward: increase representative load in stages, through 50
  teams and up to 104 if all registered teams may play. Include all accepted
  challenges, expected peers/SSH/SFTP, checker rounds, submissions and controls.
  Record host overhead, resource reserves, typing response and missed ticks.
- [ ] T12 - Daytime: five-hour soak on the final configuration, including late
  game state/storage growth; record failure thresholds and stop/recovery results.
- [ ] T13 - Before final freeze: verify consistent backup and isolated restore,
  interruption recovery, key revocation and storage/network guards on restart.
- [ ] T14 - Evening: freeze accepted manifest/images/rules/limits and operator
  artifacts. If a gate fails, fix/retest or explicitly agree a smaller tested
  scope. Do not substitute expected low attendance for a tested team cap.

## 14 November: event operations

- [ ] T15 - Before noon: operator smoke checks, backup, monitoring, participant
  credential distribution/connectivity and service setup. Agree/publish exact
  check-in and setup times; do not silently take time from the five scored hours.
- [ ] T16 - 12:00: common scored start only after readiness checks; confirm first
  complete checker round and public scoreboard/submission health.
- [ ] T17 - 12:00-17:00: monitor resource reserves, missed rounds, submissions,
  access incidents and spend; use the published outage/recovery procedure.
- [ ] T18 - 17:00: end scoring, save verified results and required evidence,
  retire event credentials and stop event services using the approved runbook.

## After the event

- [ ] T19: Export and verify required results/logs/source/config backups; confirm
  retention needs and host-owner approval before any irreversible deletion.
- [ ] T20: Remove only dedicated approved event disk/resources when no longer
  needed; deleting files alone does not stop disk billing. Arrange VM downsize or
  deallocation with the owner; preserve shared VM/OS and previous-year resources.
- [ ] T21: Check remaining disks/snapshots/IPs and the provider cost report;
  document final spend and retain the useful project handoff.

Scope discipline: keep the accepted architecture/theme. No redesign, Kubernetes
migration, speculative cloud split or deletion of old evidence during this sprint.
