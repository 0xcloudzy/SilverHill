# SilverHill event release checklist

**Latest offline progress:** [13 November preparation handoff](OFFLINE_PREPARATION_13_NOVEMBER.md)
records the real 104-team/234-person mapping, fresh provisional six-service
75/104-team packages, participant/operator guides and 26 passing Linux checks.
No final-service approval, device enrollment, native installation or release is
implied. The release gates below remain open for the actual final environment.

**13 November readiness review:** not yet release-ready. The six-service scored
hour and separate database record-volume probe passed within their scope, but
the inspected older official candidates still contain two services and 64+128
MiB team storage. Fresh final packaging/roster, rules/access distribution, official
score-source binding and operational recovery remain alongside final-host load
acceptance. See [the current ordered readiness review](EVENT_READINESS_13_NOVEMBER.md).
Older dated checkpoint text below retains its original scope.

**Execution order and deadlines:** [EVENT_TIMELINE.md](EVENT_TIMELINE.md) covers
the next 2-3-hour preparation sprint, final scaling/testing on 13 November, the
14 November 12:00-17:00 event, and approved cleanup afterwards. Use T01-T21 to
track execution; R01-R09 below define what constitutes acceptance.

Schedule confirmed by organiser: **14 November, 12:00-17:00**, with scaling
proposed for **13 November**. Maximum 104 teams/234 people; expected attendance
about 50 teams. Five/six-challenge sizing candidates and acceptance conditions:
[VM sizing](VM_SIZING_14_NOVEMBER.md). Final host and challenge acceptance remain open.

This is the current ordered release checklist. checked_test.md retains the full
historical test record; a pass here requires the evidence stated below. Preparation
is not live acceptance. Update these boxes as results arrive. No new feature work
or redesign is on the critical path.

## Accepted baseline

- [x] B02: Private six-service rehearsal on teams 5/6 passes all nine checkpoints,
  including all four new reference repairs, team-scoped source changes/reset and
  60 OK checker results across five rounds. Cleanup restores the original
  inventory/network and retires keys. Existing 1536 MiB source/data reused with
  zero new allocation. The four candidates use the accepted shared Python
  runtime; standalone candidate images, full player flow, resource pressure and
  event capacity remain separate gates.
  Evidence: infra/evidence/six-service-native-pass-20261111.json.

- [x] B01: Native ARM64/gVisor private rehearsal with two teams and both SecretBin
  and ArchiveRoom: common SSH/SFTP, wrong-team key refusal, private encrypted
  access, independent starts, approved theme, all checker targets, scoped source
  edits/restarts/resets and later history checks pass. Final cleanup preserves
  original inventory/network and retires keys. Existing disks reused without new
  allocation. Evidence: infra/evidence/native-multi-service-pass-20261110.json.

The baseline is a timed private fixture. It does not establish a production
running deployment, intended participant solve, full-fleet capacity or current VM
state after the recorded run.

## R01 - Freeze the deployment inputs (first dependency)

- [ ] Confirm maximum admitted teams, per-team device/session policy, final
  challenge count and delivery deadline, event duration and host owner/contact.
- [ ] Confirm exact final VM SKU/vCPUs/RAM, architecture, usable disk and storage
  type, region, upgrade availability and agreed spend ceiling. Planned upgrades
  are not measured available capacity. Record which facts remain pending.
- [ ] Freeze setup period, initially stopped applications, common scored start,
  tick duration, flag lifetime, scoring/tie rules, reset effects and outage policy.

Done when: one approved event specification drives configuration and public rules.
No assumption that only half the registered teams will attend.

## R02 - Assemble the actual event deployment (offline preparation first)

- [ ] Create one reproducible event manifest from the confirmed roster/services,
  exact image/checker hashes, endpoint map, resource limits and disk budget.
- [ ] Prepare and review event start/status/stop operations with a fixed event
  window, storage-before-services/network-guard-before-access ordering, readiness
  checks and explicit failure reports. The 15-minute fixture is not the launcher.
- [ ] Preserve source/data and scoring DB across intended service/host recovery;
  distinguish stopping services from destructive cleanup. Verify rerun refusal or
  safe resumption; no silent fallback, roster truncation or runtime substitution.
- [ ] Validate generated configuration locally without contacting Azure. Record
  which deployment operations still require native acceptance.

Done when: versioned manifest, operator commands and rollback are reviewable.
Requires R01 for final values; placeholders remain visibly unaccepted.

## R03 - Accept every final challenge

- [ ] Receive release source, ARM64 image, checker, private reference patch and
  author verification material for every challenge. Keep author material private.
- [ ] Verify each service under native gVisor/non-root/read-only-root restrictions:
  start/stop/restart, source sharing, source reset and persistent application data.
- [ ] Verify legitimate behavior, current/historical flags and reference patch;
  stopped/broken/data-loss cases must produce the correct checker failures.
- [ ] Measure per-service memory/CPU/PID and source/data/WAL growth; select quotas
  with documented headroom. Check disk-full behavior, bounded logs and recovery.

Done when: each final challenge has its own acceptance record and resource profile.
The two-service baseline is reusable evidence; it does not accept later challenges
or close their resource-pressure tests. Do not rebuild accepted images gratuitously.

## R04 - Prepare and test participant access/distribution

- [ ] Generate roster-bound team SSH access and distinct per-device VPN profiles;
  distribute private packs through a workable check-in/team-leader process using
  available team IDs/names. No participant public-IP collection at event check-in.
- [ ] Verify key permissions/known-hosts, pack identity, duplicate-device handling,
  reconnect, revocation and lost-key replacement. No common VPN key across devices.
- [ ] Publish concise participant instructions: VPN, common shell, download/edit/
  upload source, per-service start/logs/restart/reset, target list and submission.
- [ ] Verify actual aggregate per-team shell/transfer limits and timeouts, slot
  release after disconnect, and venue Wi-Fi/hotspot connectivity. Avoid forced
  short disconnects during active editing unless explicitly agreed in R01.

Done when: another person can use the issued pack unaided and cannot enter another
team's management workspace. Earlier loopback tests alone do not close this gate.

## R05 - Verify final network and resource containment

- [ ] Verify final deployed allowlist permits intended opponent challenge ports
  while blocking host/admin/backend/metadata/other participant devices and outside
  Internet destinations. Include IPv6 behavior and route/forwarding bypass checks.
- [ ] Verify production traffic/connection limits, SSH authentication pressure,
  bounded logs and per-team CPU/memory/PID/disk controls under bounded tests.
- [ ] Verify guard failure refuses access, and host/service recovery restores
  storage and guards before participant access. Confirm revocation remains applied
  across the supported restart procedure.

Done when: recorded final-host tests cover allowed and live forbidden targets,
limits and failure recovery. Existing private network/crypto tests are baseline
coverage; do not claim complete event-scale DoS protection from them.

## R06 - Complete the actual participant game rehearsal

- [ ] On an external participant laptop: connect issued VPN, enter common shell,
  obtain source, start the service and observe checker/SLA status.
- [ ] Participant independently obtains an engine-issued opponent flag through
  the intended challenge path, submits it and observes a real leaderboard change.
- [ ] Participant deploys the defensive patch; intended flaw is blocked while
  legitimate/current/history checks pass. Verify flag expiry/duplicate/self-team
  submission handling and documented scoring behavior.
- [ ] Verify the approved Home/Guide/native scoreboard and source-transfer flow
  from the participant device. Freeze the design after functional acceptance.

Done when: saved full player-flow evidence, not an organiser diagnostic flag.
Native engine wiring and previous diagnostic captures already passed separately.

## R07 - Prove capacity on the intended hardware

- [ ] Run all final challenges for the maximum admitted roster, with realistic
  concurrent peers, SSH/SFTP, checker rounds, submissions, edits/restarts and
  legitimate game traffic. Increase load in measured stages with stop thresholds.
- [ ] Measure total host usage including gVisor processes, DB/checkers, disk I/O,
  storage/log growth, checker deadlines, submission latency and typing response.
- [ ] Test actual configured memory/disk pressure boundaries without harming
  shared originals. Confirm reserves, no sustained OOM/restart loop or missed ticks.
- [ ] Run the planned event-length soak and record resource growth. If resources
  or time prevent a gate, report it open; agree a reduced tested scope explicitly.

Done when: measured accepted team/service/concurrency limits and spend fit the
final host. RAM ceilings and two-team snapshots are not capacity measurements.
Requires R01/R03 and final hardware availability; cannot honestly close offline.

## R08 - Rehearse operations and recovery

- [ ] Take a consistent backup of scoring DB/configuration and team persistent
  state as required; actually restore it into an isolated destination and verify
  expected scores/history. Define recovery-point and downtime expectations.
- [ ] Exercise controller/checker/application interruption and the supported host
  restart path; verify own data, no duplicate scoring and guarded access recovery.
- [ ] Prepare a short operator runbook: start, verify readiness, monitor health/
  missed ticks/disk/memory/spend, pause/resume rules, revoke access, recover,
  contact host owner and stop at event end. Assign a backup operator if possible.

Done when: restore/recovery results and understandable commands are saved.
Preparing a backup command without testing its restore does not close this gate.

## R09 - Freeze and release

- [ ] Record final approved manifest/hashes, roster/credential handoff, timings,
  published rules, tested limits, owner budget and any explicitly accepted gaps.
- [ ] Perform final deployment smoke checks, verify public exposure is limited to
  agreed endpoints and private author/admin material is absent from player access.
- [ ] Confirm venue onboarding/help, monitoring responsibility and event-end
  service shutdown/credential retirement while retaining required evidence/data.

Done when: R01-R08 results support the actual released scope and the organiser
accepts it. No unexplained open capacity/security/recovery failures get labelled
ready. No blanket cleanup of the alumni's preserved resources.

## Work order for the available preparation day

1. Freeze R01 inputs while preparing R02 manifest/runbook and R04 instructions
   locally. Collect remaining R03 deliveries immediately.
2. Finish R02/R03 integration, then one external R06 game rehearsal. Use failures
   to target fixes; repeat only affected checks.
3. Verify R04/R05 on the final layout, then R07 staged load/soak and R08 recovery
   on the intended host. Hardware availability is an external dependency.
4. Freeze R09. Keep newly discovered failures visible and adjust the accepted
   event scope only by explicit decision.

Keep the accepted architecture and theme. No Kubernetes migration, cloud split,
frontend redesign, speculative optimization or deletion of old evidence on this
critical path. Revisit architecture only if measured release blockers require it.
