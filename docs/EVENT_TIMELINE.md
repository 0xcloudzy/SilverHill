## Six-service native rehearsal passed - 11 November 2026

The organizer supplied the final corrected-retry report: passed-native-private-multi-service, all nine checkpoints complete, cleanup_errors empty, original inventory/networking restored, temporary keys retired, and source/data storage retained. All 12 team/service combinations were OK in each of five reported rounds (ticks 0-4): 60 successful checker rows. Services: SecretBin, ArchiveRoom, TelemetryHub, KVS-Net, ByteCalc and BitVault; teams 5/6.

All four new intended synthetic reads succeeded before repair. Their real reference patches then blocked the same foreign reads while preserving owner access, historical checker retrieval and the neighboring team's source. Team-scoped uploads/restarts and starter-source resets with retained data passed, followed by later real checker rounds. Restart listeners took approximately 1.48-1.66 seconds to become ready; the explicit wait resolved the previously observed immediate-restart connection refusal in this run.

The retry reused the existing 1536 MiB bounded source/data stores and allocated zero new disk. No images were downloaded or public ports opened. A native Docker snapshot showed application memory around 28-29 MiB each, but this is a single sample, not peak memory, host runtime overhead, event capacity or five-hour reliability acceptance. The four candidates ran on the explicitly selected accepted shared Python runtime; their standalone image builds remain separately untested on the native host.

Evidence: infra/evidence/six-service-native-pass-20261111.json. The previous failed run, recovered cleanup and guarded source restoration remain recorded separately. This closes the private two-team six-service functional/patch/reset rehearsal. Full external participant solve, submission, leaderboard and defensive-patch flow remains open, along with final-host capacity and event-length reliability. No server command is needed to repeat this accepted rehearsal.

## Six-service partial result and recovered cleanup - 11 November 2026

The first six-service native trial (teams 5/6) completed six checkpoints: bounded stores, isolated workspaces, encrypted SSH/SFTP and wrong-team refusal, all six TCP listeners and themed scoreboard, all 12 real checker combinations OK, and all four new intended synthetic reads. It then failed on connection refusal during the first TelemetryHub post-patch retrieval immediately after restart. Reference-patch acceptance is incomplete; this is not an all-six pass.

The original cleanup report is preserved. Later read-only checks showed no containers, TCP 22222 connections/listeners, UDP 51820 listener or namespaces. The reviewed cleanup recheck completed with no errors, restored original inventory/network state and retired temporary keys; the main test status correctly remains failed. The TCP preservation check now rejects live sockets while allowing harmless TIME_WAIT before its real bind check. Linux closed-socket/live-listener regression checks passed.

The organizer's guarded source recovery restored only the known TelemetryHub reference patch to its frozen starter, with a private backup. Other candidate sources already matched. Application data and teams 1-4 were untouched; no containers started or new disks allocated.

Corrected retry six-service-native-20261111-4 is prepared and locally Linux-validated, but has not yet run natively. It reuses the same 1536 MiB stores on teams 5/6 and allocates zero additional disk. A bounded listener wait now precedes each post-restart ownership/foreign-read check; delayed-start and permanent-refusal tests pass. Existing image, receipt, UUID, mount and source guards remain enforced. The four candidates use the explicitly selected accepted shared Python runtime; their standalone images are not covered by this native run. Worker limit remains 900 seconds; no public ports or image downloads.

Evidence: infra/evidence/six-service-native-recovery-20261111.json. Remaining: native reference repairs, fresh checker/history rounds after patch/reset, final cleanup, then full participant solve/submission/score/patch rehearsal. Final-host capacity and event-length reliability remain separate gates. Older dated sections below retain their original checkpoint status.

## Native lifecycle accepted; six-service trial started - 10 November 2026

The organizer supplied the final revision7 report:passed-native-event-lifecycle,all8 checkpoints,cleanup_errors:[],restored original host inventory/networking,retired temporary keys,and retained platform/team storage. The independent timer fired2026-11-10 18:11:25UTC (23:41:25IST),stopped platform/bound team containers,and refused expired startup. Before/after database history persisted;all four team/service pairs were OK again at tick8. DOWN/RECOVERING rows during the deliberate stop/restart remain visible;this was lifecycle/recovery acceptance,not uninterrupted-service or capacity certification.

The inode correction is now native-validated:8192 file slots within the same64MiB static volume. The previous4096-slot failure and its clean cleanup remain in history. Latest supplied disk output after authorized image cleanup:29G total,15G used,14G free.

Next native trial is running from private six-service-native-20261110-3 on fresh teams5/6:SecretBin,ArchiveRoom,and four repaired private candidates. It uses1536MiB new bounded storage (64MiB source plus64MiB data per team/service),existing pinned images,and900-second worker bound plus cleanup. The four standard-library candidates explicitly share the accepted Python3.12 runtime,with per-service HOST/PORT/DATA_DIR;their separately built images are not claimed native-tested by this shared-runtime run. No existing team data is replaced and no public port is opened.

The six-service test includes12 real team/service checker combinations,the four new intended synthetic reads/reference repairs,neighbor source isolation,restart/reset and fresh checker rounds after changes,plus a bounded resource sample. Local Linux bundle/journal/port/CLI validation and the exact reference-hook clients against local vulnerable/patched fixtures passed. Current native report has only the first3 setup checks complete;all-six acceptance and participant solve/submission/leaderboard remain pending.

## Latest native failure and image cleanup - 10 November 2026

The organizer completed exact image cleanup:64 backed-up image IDs removed first,then215 unneeded previous-event/build image IDs. The second pass recovered6438006784 bytes (about6.0GiB);all15 SilverHill-tagged/pinned images and ancestor images were verified unchanged. Files,volumes and current SilverHill configuration were untouched. These explicit image deletions supersede the earlier image-preserved checkpoint;the private successful receipts remain on D:.

Native lifecycle revision6 failed during initialization after three real storage/setup checks. Cleanup_errors was empty,host inventory/network state restored,temporary keys retired,and platform/team storage retained. PostgreSQL started successfully. Retained static storage had4096/4096 inodes used with21MiB free;the exact cached ARM64 game image contains5738 static files plus20 directories before Django assets. This is confirmed file-slot exhaustion,not lack of data bytes.

The corrected platform storage profile2 keeps static storage64MiB and raises its inode limit to8192. Historical profile1 stores remain readable at their exact4096-inode limit and are never silently reformatted/upgraded. Failed Compose/init output is now kept in a bounded root-private diagnostic file. All15 focused Linux runtime tests pass (Windows14 pass/one Linux-only skip). Seven image-selection/seven rebase/five native-builder tests pass.

Native revision7 is prepared against both successful image-cleanup receipts and the original backup/container-cleanup journals. It reuses team disks,preserves failed-trial storage,and allocates another bounded576MiB for a fresh platform. Its actual local Linux/root seal/journal/installer/isolated-CLI validation passed. The corrected native initialization,deadline and final cleanup remain pending;do not mark release acceptance complete.

# Current continuation - 10 November

## Continuation checkpoint - 10 November 2026

Actual off-host backup integrity and engine/data restoration passed for 46 stopped snapshots,66 image records and mounted data. The organizer then executed exact-ID removal of all46 previous-event containers. All images,volumes,networks,bind data and SilverHill resources were preserved. No filesystem path was deleted. Private receipts remain on D:; older pending notes below are historical.

Read-only organizer output: zero containers;29G root filesystem,20G used,8.6G free. Docker reports100 image entries /11.61GB;overlay2 is about12G. /usr2.7G,/home2.3G,/opt501M,/var/log690M. Nested totals overlap. All images are labelled reclaimable because no containers exist,including required SilverHill images; do not globally prune or delete them by that label.

Four private repaired challenge candidates passed68 local acceptance checks,150 accelerated rounds each,six-tick history,restart,actual pinned CLI ticks0/1,malformed inputs and reference repairs. Unified patches were applied separately and their bytes matched the tested repaired servers. Both AMD64/ARM64 images built from existing pinned bases. Native ARM64/gVisor,pressure,full-duration reliability and final integration/capacity remain open. The original submissions and ZIP are unchanged; two nonworking intended mechanics were explicitly redesigned. No author material was published.

Private handoff: ChallengeHandoffs/20261110-2/START_HERE.md. Measured source is roughly6-7KiB,process RSS around28MiB,and sampled SQLite/WAL footprint under300KiB after accelerated rounds. These are executed local process/write-count samples,not whole-container/gVisor overhead or five-hour soak measurements. Keep disk minimization evidence-based.

Native lifecycle revision6 is prepared for a receipt-bound empty-original-container baseline. It verifies the original root-owned cleanup/backup journals,preserves exact retained-store guards,and permits only known snapshot-image listing changes. Seven cleanup,six rebase,five builder tests plus an actual local Linux/root bundle-install/isolated-CLI check pass. Old packages expecting46 originals must not be run. The new launcher's initial CRLF error stopped at shell line2 before any trial mutation; the generator/launcher are corrected to LF and regression-checked. Native mounting/timer/game acceptance is still pending.

Next: complete the already-authorized bounded native lifecycle trial,then prepare the full participant solve/submission/score/patch rehearsal. The four new candidates need their own native challenge acceptance before release. Preserve all current SilverHill files,images,configuration and team data.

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
- [x] P02: Native revision7 trial passed with final cleanup evidence; require real quota/mount,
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
