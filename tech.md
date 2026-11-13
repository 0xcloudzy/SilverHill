## Provisional event packaging and real team mapping — 13 November 2026

The organizer supplied the Unstop export and explicitly kept the six-service
selection provisional. The export maps 104 teams/234 registered participants
(one leader each) to Team1..Team104 in registration order. Private Teams/Members
workbook, original-ID mapping and normalized packaging CSV are prepared; all
234 rows reconcile once. Contacts/IDs stay outside Git. Preserve numbering for
no-shows and append later registrations rather than reassigning issued IDs.

Fresh private 75/104-team capacity candidates now include all six protocol
READMEs, 2+4 MiB team filesystems, explicit 4-GiB DB/256-MiB static candidate
budgets and separate volume namespaces. These are not approved deployments;
their synthetic 150-device distributions are not actual enrollment. No team
credentials were generated/distributed. The generic DB default remains 8 GiB.
Event input preparation now declares the private submission/scoreboard guard
routes; workspace bundles include the existing SFTP helper/gate. Access stays
disabled. All 26 focused Linux checks, both actual candidate Compose validations,
locked bundle/archive checks and generated Python compilation passed. No VM or
cloud changes were made. Participant quick start, operator runbook and pending
rules worksheet are prepared. Final challenge/device/rules/host confirmation,
native installation, scaled load/venue/restore and final release remain open.
See docs/OFFLINE_PREPARATION_13_NOVEMBER.md and
infra/evidence/offline-event-preparation-20261113.json.

## Database sizing probe — 13 November 2026

The organizer executed a bounded native PostgreSQL storage probe: a synthetic
104-team/six-service/150-round dataset plus all 9,640,800 opponent captures fit
in a 4-GiB scratch filesystem. Sampled filesystem use peaked at 2.938 GiB and
PostgreSQL container memory at 320.5 MiB; minimum usable free space was 0.905 GiB.
Cleanup removed only scratch data/container, with no errors and original container
inventory preserved. Host afterward had 7.00 GiB RAM available and 11.5896 GiB
disk free. Read-only breakdown identified 2.6 GiB retained team stores and 1.2 GiB
retained platform stores; these were not deleted. A 4-GiB database is now the next
storage candidate; production still reserves 8 GiB. This bulk SQL fixture does
not accept real scoring queries, duplicate/concurrent submissions, five-hour
operation, venue/VPN load or full-host capacity. CPU/RAM scaling recommendation
is unchanged. With candidate 4-GiB DB plus 256-MiB static, total new allocation is
6.887 GiB for 75 teams or 7.906 GiB for 104, leaving 4.703/3.683 GiB on the measured
host before additional logs/builds/backups. See
docs/SCORING_DATABASE_SIZING_13_NOVEMBER.md and
infra/evidence/database-sizing-20261113.json. No event quota or cloud size changed.

## 13 November sizing review — recommendation pending owner approval

Using the completed 2+4 MiB ten-team run, calculate 75 teams/150 VPN devices and
104 teams/150 devices separately. Ask the owner for a compatible 32 ARM64 vCPU /
128 GiB test machine (D32ps_v6 example); this is not load acceptance or permission
to spend/resize. VM availability, quota, static endpoint, price and downtime need
owner confirmation. Team images reserve only 2.637/3.656 GiB, but production
platform defaults still add 8.25 GiB. Allow about 16/17 GiB free before a fresh
single fleet including 5 GiB planning reserve. Do not buy a 256-GiB data disk by
default: verify current free space/type/IOPS and consider an existing OS-disk
expansion to 64 GiB if needed. Do not reduce the DB budget without measurements.
RAM was measured; separate WireGuard resource/traffic usage and 150 active peers
were not. Test 25/50/75/104 teams and active VPN concurrency after owner-approved
resize, then five-hour growth/recovery. No cloud or VM changes were made.
See docs/VM_SIZING_14_NOVEMBER.md and
infra/evidence/capacity-calculation-20261113.json. Older sizing/checkpoints below
are historical and do not supersede these smaller-quota calculations.

## Final rehearsal review — 12 November 2026

The 2+4 MiB ten-team hour completed with all 1,800 recorded checker results OK
across 30 rounds. Team01 finished first with four captures and +8 offense. Final
score exports and checker summary survived successful automatic cleanup; receipts
confirm original inventory/network restoration, retired keys and deletion of
120 team/two platform images, with no cleanup errors or unrelated data touched.
CPU averaged 48.86% over the scored hour, peaked at 95.93% by sampled interval;
RAM averaged 3.55 GiB and peaked at 4.98 GiB. Source/data peaks across 60 stores
were 1.602/8.676 MiB. Minimum individual free space was 0.657/2.417 MiB, with no
sampled byte/inode exhaustion. Keep 2+4 for the next measured test. Five-hour,
larger-roster, participant-pressure and live defensive-patch acceptance remain
open. Historical preparation/running checkpoints below retain their original scope.
See docs/SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md and
infra/evidence/small-profile-final-report-20261112.json. No VM changes were made
by report collection; post-cleanup RAM and public-site uptime were not measured.

## Version 2 small storage and new rehearsal — 11 November 2026

storage.py now validates legacy/version 2 plans separately, formats new 2/4 MiB
images with 1024-byte blocks and verifies actual journal/block/inode metadata.
A missing/wrong journal is refused rather than silently accepted after mkfs.
Small ext4 automatic journal sizing is verified because explicit -J size=1 is
rejected on 2 MiB images. Version 1 geometry/defaults and platform stores remain
unchanged. Event inputs explicitly select version 2; fresh friends bundles carry
the same format in core/runtime copies and contracts.

friends_rehearsal.py now records each individual source/data filesystem's bytes
and inodes alongside aggregate metrics. Explicit start-apps is supported during
unscored preparation and verifies storage before starting applications. The
60-minute worker preserves score exports before disposable cleanup as before.
The organizer supplied ready-for-participants for project
silverhill-rehearsal-multi-86125b9bb1b7, with source_mib=2, data_mib=4 and 360 MiB
team reservation; the explicit preparation start returned count 60 with scoring
stopped. A fresh sampler then showed 70 app/workspace containers. Actual laptop
opponent TCP, own key-authenticated status and matching protocol README download
passed. The scored hour is running from 11 November 23:15:53 IST to 12 November
00:15:53 IST with 11 platform containers. Completed rounds, full native hour,
pressure and final cleanup are not yet accepted.

Local checks: 47 focused Linux unit tests; exact production provision/reload/
attach, UID1000 editing, legacy compatibility and wrong-journal refusal using
real loop filesystems and mocked Docker metadata; frozen Linux bundle/CLI and
session-start/deletion guards. Raw data/failed local trials remain private.
Current runbook: docs/REHEARSAL_2_4_MIB_11_NOVEMBER.md.

## Persistent public website and connection diagnostics — 11 November 2026

Public website: infra/public_site.py serves a strict read-only route set using
sanitized snapshots and declared static assets. Its independent systemd unit
has no game-end timer or Docker/database access. The separately linked root
publisher validates the official game stage, closes scoring writers at the end,
exports native FAUST results with the official capture timestamp cutoff and
publishes one immutable final snapshot. Late capture audit rows remain intact.
Deployment and manual shutdown: docs/PUBLIC_WEBSITE.md.

infra/connection_check.py performs one bounded TCP connection and sends no
application bytes. Fresh preparation uses journaled source/data filesystems of
8 MiB each with 1024 inodes; allocation budgets derive from the actual plan.
Legacy defaults and existing stores remain compatible. See
docs/CONNECTION_TROUBLESHOOTING.md and docs/STORAGE_MINIMIZATION.md.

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

## Continuation checkpoint - 10 November 2026

Actual off-host backup integrity and engine/data restoration passed for 46 stopped snapshots,66 image records and mounted data. The organizer then executed exact-ID removal of all46 previous-event containers. All images,volumes,networks,bind data and SilverHill resources were preserved. No filesystem path was deleted. Private receipts remain on D:; older pending notes below are historical.

Read-only organizer output: zero containers;29G root filesystem,20G used,8.6G free. Docker reports100 image entries /11.61GB;overlay2 is about12G. /usr2.7G,/home2.3G,/opt501M,/var/log690M. Nested totals overlap. All images are labelled reclaimable because no containers exist,including required SilverHill images; do not globally prune or delete them by that label.

Four private repaired challenge candidates passed68 local acceptance checks,150 accelerated rounds each,six-tick history,restart,actual pinned CLI ticks0/1,malformed inputs and reference repairs. Unified patches were applied separately and their bytes matched the tested repaired servers. Both AMD64/ARM64 images built from existing pinned bases. Native ARM64/gVisor,pressure,full-duration reliability and final integration/capacity remain open. The original submissions and ZIP are unchanged; two nonworking intended mechanics were explicitly redesigned. No author material was published.

Private handoff: ChallengeHandoffs/20261110-2/START_HERE.md. Measured source is roughly6-7KiB,process RSS around28MiB,and sampled SQLite/WAL footprint under300KiB after accelerated rounds. These are executed local process/write-count samples,not whole-container/gVisor overhead or five-hour soak measurements. Keep disk minimization evidence-based.

Native lifecycle revision6 is prepared for a receipt-bound empty-original-container baseline. It verifies the original root-owned cleanup/backup journals,preserves exact retained-store guards,and permits only known snapshot-image listing changes. Seven cleanup,six rebase,five builder tests plus an actual local Linux/root bundle-install/isolated-CLI check pass. Old packages expecting46 originals must not be run. The new launcher's initial CRLF error stopped at shell line2 before any trial mutation; the generator/launcher are corrected to LF and regression-checked. Native mounting/timer/game acceptance is still pending.

Next: complete the already-authorized bounded native lifecycle trial,then prepare the full participant solve/submission/score/patch rehearsal. The four new candidates need their own native challenge acceptance before release. Preserve all current SilverHill files,images,configuration and team data.

# SilverHill technical reference

**IT risk assessment, 5 November:** distinguish destination allowlists and
container resource limits from network rate control. Final Azure migration,
per-device/team and aggregate traffic limits, campus-path enforcement, incident
response and provider/billing review remain acceptance gates. Tor carries TCP
and is not a drop-in transport for UDP WireGuard; Browser installation does not
route other applications. No Tor deployment or paid DDoS plan was authorized.
See the [risk matrix and Tor explanation](docs/IT_NETWORK_RISK_ASSESSMENT.md).

**Participant workspace implementation pending, 5 November:** common team SSH
workspace with only that team's editable challenge sources; application services
remain separate containers. Workspace access must survive application stops.
Broker-mediated start/stop now have disabled-by-default offline implementation;
live validation is pending. Retain target identity, storage/network validation,
resource limits and locks. Proposed startup grace and tie-break
rules remain unfinalized. Existing access practice does not certify the complete
scored challenge flow. See the [workspace plan](docs/PARTICIPANT_WORKSPACE_PLAN.md)
for design, safety boundaries and acceptance checks.

**Participant practice, 4 November:** one Windows participant completed VPN,
challenge SSH, source editing, restart and source reset in a fresh bounded Sydney
session. Independent final verification found the exact frozen starter source
and retained data marker. The TCP_NODELAY relay fix was deployed, but no latency
improvement was measured. Cleanup had no errors, removed the VPN namespace and
two temporary access rules, preserved ten originals and host filter/module state,
and ended with console-verified EC2 **Stopped**. This used locally delivered
participant files; final HTTPS check-in, concurrent friends and final game
acceptance remain open. [Practice evidence](infra/evidence/participant-practice-20261104-summary.json).

**Upgrade deferred, 3 November:** organizer wants to test the participant
workflow with friends on 4 November 2026 IST before considering the Paid Plan /
advanced-feature change. Keep the account and region unchanged until that test
and the subsequent billing review. Use a fresh bounded Sydney session to check
concurrent real-device VPN/SSH, relay latency and restart/source-reset evidence;
Sydney results do not establish Mumbai latency. Before any later activation,
verify remaining credit/expiry, eligible usage and current resources, and review
billing exposure, independent shutdown and access/resource controls. Advanced
activation removes project spend limits; delayed budget notifications are not
an absolute spending cap. No upgrade, cloud launch or reminder was performed.

**Mumbai access gate and team-only check-in, 3 November:** read-only console
inspection confirms that this project is assigned to Sydney; Mumbai requires a
Paid Plan upgrade and advanced-feature activation. Activation is irreversible
and removes project spend limits. No upgrade, activation or destination resource
was created. [Migration gate](docs/MUMBAI_MIGRATION.md). The on-site workflow now
uses only Unstop team IDs/names: one private team download link, six reserved VPN
slots and one shared SSH key per team; no member forms/key collection. Local
package/download/Windows-key checks pass; current infrastructure suite: **99 tests**.
Final roster packages, QR cards and HTTPS deployment remain pending.
[Team-only onboarding](docs/PARTICIPANT_ONBOARDING.md).

**Interactive latency follow-up, 3 November:** participant reports delayed
keystrokes and command output after the shell opens. Successful connectivity
does not certify terminal usability. The relay now enables `TCP_NODELAY` on both
TCP legs while preserving the Unix-socket path. A local real-TCP byte-exchange
regression passes; current suite: **94 tests**. This change has not been deployed
or measured over the real VPN. Sydney distance, packet loss/jitter, relay/PTY
handling and container throttling remain candidate contributors. Next bounded
run must measure the network baseline and interactive echo/output separately.
AWS was not started for this local change.

**Real participant VPN checkpoint, 3 November:** one actual Windows device
authenticated through public WireGuard and reached its own and opponent real
challenge services. Host management was blocked against a listening positive
control; assigned-team SSH, wrong-team key rejection and command-injection refusal
passed. The user confirmed interactive UID 1000 access, source editing and
source/data retention after restart. Manual source reset is **still pending**:
the final read-only source check differed from the frozen starter and the
participant reset invocation/output was not captured. No reset bug is established.
Two bounded sessions cleaned up without errors, removed their VPN namespaces,
restored filter/module state and preserved all ten originals. EC2 **Stopped**
and removal of the temporary IP-scoped UDP rule were independently verified;
original SSH ingress is preserved. Local suite: **93 passing tests**.
[Evidence and limits](infra/evidence/participant-vpn-20261103-summary.json).

**Participant test scope correction, 3 November:** the temporary two-team
management session used an organiser SSH tunnel and was closed early when the
user requested the actual attendee experience. It certifies setup/cleanup only;
no manual participant actions or real-device VPN are marked passed. Two setup
attempts safely refused an overlong timer and a mismatched temporary storage
path; both ended stopped. The corrected session cleaned up without errors,
restored filter/module state and preserved all ten originals; EC2 Stopped was
independently verified. Public VPN ingress and the complete attendee path remain
undeployed. [Sanitized session record](infra/evidence/manual-session-20261103-summary.json).

**Latest real-service checkpoint, 3 November:** seven gVisor integration
checkpoints passed, including production storage/guard-first startup, two real
SSH accounts, 15 pinned checker CLI runs, SSH patch/restart and broker source
reset with retained data/history. The raw run remains FAILED: a disposable app
stopped during disk-pressure probing and cleanup exec masked the initial error.
Cause and pressure recovery remain unresolved. Both short AWS sessions cleaned
up without errors, preserved the ten originals/filter/module state and ended
with EC2 Stopped independently verified. No third cloud run, deadline extension,
new server, public listener or billing change. All unreleased challenge material
stays private. Local infrastructure suite: 89 passing tests. See
[evidence and limits](infra/evidence/real-service-gvisor-20261103-analysis.md).


**Author guide location, 3 November 2026:** moved the Markdown guide and its
shareable PDF into `challenges/`. Updated referring links and PDF builder paths;
file contents are unchanged. No infrastructure runtime changes.

Last updated: 3 November 2026 (IST). Current decision rationale: [decisions.md](decisions.md).

**Latest pre-challenge checkpoint, 2 November:** 85 local tests pass. Explicit
owned-bridge boot preparation and guarded actual reboot/storage startup passed
within a raw failed run (13 recorded checkpoints; wrong DNS positive-control
namespace). A fresh focused DNS run passed six checks without repeating reboot.
A final private access/submission batch passed 18: actual agent/X11/Unix-socket/TUN
refusals, unavailable requested-runtime refusal, real FAUST flag response cases
and exactly two legitimate captures. All cleanup error lists empty; original ten
containers preserved/recovered and EC2 Stopped independently verified. No new
server/public ingress/billing upgrade. Preserve all failed statuses and immutable
bundle/report hashes. See [boot/DNS evidence](infra/evidence/guarded-boot-dns-20261102-analysis.md),
[protocol evidence](infra/evidence/prechallenge-batch-20261102-analysis.md) and
[current handoff](docs/PRE_CHALLENGE_HANDOFF.md). Start author integration next;
real devices/roster, final routes/services, full scale/duration, venue and actual
billing/invoice reconciliation remain gates.

## Image import identity

`infra/image_identity.py` validates a loaded image against trusted frozen archive
metadata: classic configuration digest or OCI index digest, exact rootfs layer
identities, amd64, UID/GID 1000 and no implicit volumes. A mutable tag may select
an image for inspection; it is never the accepted deployment identity. Four tests
in `infra/tests/test_challenge_image.py` cover the import compatibility/refusals.
Service-specific pilot source, checker/image payloads, raw reports and next-run
diagnostics are private. The public evidence is a sanitized summary, with the
private raw report's verified SHA256 recorded for provenance.

## Scope and maintenance

Document new files, components, interfaces, operations and validation as they are introduced. Update existing entries rather than duplicate them. Mark proposed work explicitly. Record exact tested versions and evidence limitations; never include passwords, private keys, `.env` contents or captured flag tokens.

This reference describes the AWS development deployment. The October architecture handoff (private historical notes) is historical. Commands below assume the current AWS paths and are not final event automation.

## Added in the pre-challenge batch

- `network_guard.Guard.prepare()` validates empty owned network identity and
  explicitly opted-in bridge preparation before guard restoration. New workspace
  specs set `prepare_owned_bridge: true`; legacy manual mode stays available.
- `startup.Project.start()` attaches storage, prepares/verifies the guard, then
  starts apps; running apps are verified without changing preparation.
- `pilot/run_guarded_reboot.py` extends the proven two-phase reboot runner via
  optional hooks; immutable bundle protected by absolute shutdown deadline.
- `pilot/dns_probe.py` and `dns_containment.py` provide bounded nonrecursive
  `.invalid` controls, both network-stack references and exact-name escape counts.
  `run_dns_pilot.py` is the separate focused test, not a reboot repeat.
- `pilot/access_edges.py` and `run_access_pilot.py --edge-access` exercise actual
  private SSH mechanisms without installing runtime or restarting Docker.
- `pilot/run_submission_probe.py` exercises actual FAUST TCP handling with a fresh
  isolated RAM PostgreSQL database; no original data/flags used.
- `pilot/run_prechallenge_batch.py` checks cleanup/original containers before the
  next stage, then publishes one checksummed report. Its source-only builder
  freezes 15 files; finite child/outer/session deadlines remain independent.
- `tests/test_guarded_boot.py`, protected startup ordering and submission framing
  tests bring the local suite to 85. Live reports remain separate from mock tests.

## Current deployment

**Earlier network checkpoint:** `network_guard.py` adds owned bridge-only IPv4
game/checker allowlists, host INPUT restriction and IPv6 drop hooks, with exact
network/endpoint/rule/priority verification. New workspace output includes
`network-spec.json` and guard-required policy/state. Startup verifies/restores
fully absent chains on an empty prepared bridge before Compose; partial state
refuses repair. Broker checks the guard before any access. App DNS upstream must
be container loopback. This earlier run did not instrument DNS; the latest
checkpoint above records the focused follow-up.

The first pilot refused missing `br_netfilter` before changing rules. Corrected
fresh pilot temporarily loaded that module, kept globals off, enabled only its
owned bridge, and restored the original module/settings and normalized IPv4/IPv6
filter snapshots. Nineteen live checks passed in 15.14 seconds, no cleanup errors,
ten originals preserved; checksum stream/SSH exit 0 and final poweroff succeeded.
EC2 Stopped verified. Local suite: 73 tests. See
[network guard operations](infra/NETWORK_GUARD.md) and
[reports/limitations](infra/evidence/network-isolation-20261102-analysis.md).
At that stage guarded boot/DNS were open; their follow-up is above. Final checker
routing, actual devices and real-service integration still remain open.

**Earlier access/recovery checkpoint, 2 November:** 64 offline tests pass. Broker
reset helpers use target-derived names, ownership/image labels, separate create
and attached start, confirmed removal by ID before app restart, SIGTERM cleanup
and next-operation recovery after SIGKILL. Duplicate/read-only app volume mappings
are refused. The four actual unsafe-container cases, failed-helper/locking and
signal recovery passed in attempt 2 (18 checkpoints; overall failed due to an
overly exact timeout-message assertion). Focused attempt 3 passed 12 checkpoints,
measured timeout 60.868 seconds, normal reset restored starter and all three data
markers remained. All cleanup errors empty; ten originals preserved.
EC2 Stopped independently verified after all attempts, including the final tail.

`pilot/access_faults.py`, the runner's `--fault-access`/`--fault-tail` modes,
local recovery/preparation tests and [pilot instructions](infra/pilot/ACCESS_FAULTS.md)
record this scope. Each fresh archive is immutable; report framing/checksum and
final shutdown use one SSH connection. Attempts 1/2 retain failure statuses;
attempt 3 report and SSH exit pass. See the
[analysis](infra/evidence/access-faults-20261102-analysis.md) and lifecycle records.
No new server, runtime install, Docker reconfiguration or public ingress.
Final network/real-device access, missing-runtime registration and compound
reset-plus-host-reboot failure remain unverified.

**Real host reboot and startup ordering, 2 November:**
`startup.py` and generated systemd templates validate the fixed project/storage
mapping, refuse unsafe automatic Docker restart/configuration and foreign volume
consumers, attach existing images before app startup, and retain running apps
when storage is valid. A fresh three-team actual reboot passed seven checkpoints
in 47.91 seconds; all source/data markers persisted and ten original containers
returned running. Owned test units/network/images cleaned up without errors.
EC2 Stopped independently verified. No new paid resource, runtime install or
Docker configuration change; the absolute poweroff deadline survived reboot.

Reporting limitation: short ordinary poweroff created PAM nologin; new SCP and
final SSH connections were rejected. The complete JSON was extracted from the
recorded verification stdout; separate file download/checksum verification did
not succeed. Provenance and lifecycle record this explicitly. EC2 Stop was used
without bypassing PAM. New checksum-framed existing-channel report capture passes
local tests but is not yet live-verified. Local suite now passes 52 tests.
Evidence: `infra/evidence/reboot-20261102-1-stdout-report.json` and
`infra/evidence/reboot-lifecycle-20261102.json`. Real-service/final-scale, abrupt
power-loss and full host-replacement recovery remain open.

**Disk-backed SSH completed, 2 November:** `infra/evidence/disk-access-20261102-1-report.json`
passes 19 checks and all six resets in 72.72 seconds with real bounded disk and
required broker verification. PTY access, direct/remote TCP rejection, changed
image refusal, missing-mount refusal and reattachment recovery passed. No errors;
ten original containers preserved; report copied and EC2 Stopped verified directly.
No runtime/package/Docker reconfiguration, new paid resource or public ingress.
S14 closes within the neutral loopback fixture; actual reboot and full event
integration remain open. Local suite now passes 43 tests. The organizer confirms
the author guide has been forwarded; actual challenge deliveries remain pending.

**Author contract prepared, 2 November:** `challenges/CHALLENGE_AUTHOR_GUIDE.md` and
`challenges/SilverHill_Challenge_Author_Guide.pdf` describe the source/data/runtime,
network, checker and delivery interfaces. `docs/build_challenge_author_guide.py`
renders the same Markdown into a nine-page PDF with a vector connection diagram.
Checked current generator schemas and FAUST revision
`4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39`; JSON/Python illustrations, actual manifest
parsing, PDF text bounds and all rendered pages were reviewed. Examples are not
built/tested services. No new infrastructure deployment or AWS session occurred.

**Disk pilot completed, 2 November:**
`infra/evidence/storage-pilot-20261102-1-report.json` passes all eight checks in
14.07 seconds. Six fully allocated 64-MiB filesystems each have 512 inodes; data
ENOSPC for every team left own source and neighbors writable. Team 1 inode
exhaustion created 499 empty probe files while blocks remained. Restart, source-only
reset, missing-mount refusal, state reload/remount and container recreation passed.
No operation/cleanup errors; ten original containers preserved. Operator managed
start/timer/test/report/shutdown using the existing signed-in browser and SSH key;
EC2 Stopped independently verified. S08–S13 closed, while live storage-aware SSH,
actual host reboot/boot activation and final volume scale remain open. No new
cloud resources, packages, Docker restart or public listener.

**Earlier local preparation, 2 November:** `infra/storage.py` plans and
provisions separate fully allocated ext4 image files for source/data, with finite
inodes/bytes, host reserves, a root-owned UUID journal and attach/detach/verify
commands. New workspace output includes `storage-plan.json` and required broker
storage verification. Broker loads the exact trusted module under isolated Python.
New app restart policy is `no` until storage-before-app boot recovery is validated.
Thirty-nine local tests pass, with privileged operations mocked. No Linux/AWS
provisioning has run. The three-team 384-MiB pilot is prepared for disk-full, inode,
restart/reset and remount tests; real reboot and SSH/disk integration remain open.
See [storage](infra/STORAGE.md), [pilot](infra/pilot/STORAGE_PILOT.md) and
[walkthrough](docs/operator_walkthrough.md). Organizer now delegates routine bounded
work and asks before significant spend/expansion; current server remains stopped.


**Corrected validation completed, 2 November:**
`infra/evidence/reset-validation-20261102-1-report.json` passes 13 checkpoints and
all six resets (three teams × two cycles) through authenticated SSH/gVisor.
Starter restored, edits removed, each data marker retained, logs accessible.
No operation/cleanup errors; ten original containers preserved. Organizer copied
the report and confirms EC2 Stopped. A08/A09/A16 are closed for the neutral fixture.
The 64-PID helper correction is now exercised end to end. Temporary 64 MiB RAM
storage does not prove disk quotas or host-reboot persistence; durable storage,
remaining isolation and final challenge capacity are next gates. The completed
approval does not authorize another AWS session.


**Public price/budget check, 2 November:** selected AWS rate codes are saved in
`infra/evidence/aws-price-check-20261102.json`; model assumptions/results are in
`docs/aws_budget.md`. Illustrative fleet compute+four IPv4 addresses USD 0.8957/h;
bounded USD 40.408 envelope includes stated development, ancillary and contingency
allowances. No live balance reconciliation or final capacity test occurred.

**Event context, 2 November:** organizer confirms 14 November 2026 and solo
infrastructure operation. `docs/orchestration_comparison.md` explains desired-state
scheduling, differences from fixed Compose placement, migration work, EKS cluster
fees and self-managed overhead. Current event recommendation remains Compose;
no Kubernetes implementation or new cloud activity occurred.

**Orchestration, 2 November:** Docker Compose manages containers on each host;
Kubernetes/EKS/Swarm are outside the current plan. Fixed placement, team access,
backup and monitoring use the repository tools. Cross-host routing, storage
durability and host-loss recovery remain open gates, not automatic Compose features.
The corrected reset validation is complete; its result above supersedes the
historical preparation and failed-run snapshots below. Another cloud session
requires a separate scoped approval.

**Earlier startup comparison and local correction, 2 November:** saved
`infra/evidence/reset-startup-20261102-1-report.json` records a helper failure at
32 PID slots with 20 limit events; both 64-slot cases restore source successfully,
one observing 34 slots. Final 32-slot case passes. This identifies an insufficient
startup ceiling with variable demand, while leaving the broader reset gate open.
Preserve the raw report's conservative mixed-result finding; interpretation is
in `infra/evidence/reset-startup-20261102-1-analysis.md`. Broker helper limit is
now 64 locally; no source/data/network/capability/memory changes. Twenty-two
offline tests pass, including failed-helper app-restart/data-boundary regression.
Fresh `--reset-validation` state/bundle/report names support two reset cycles for
three teams. Not yet deployed/run. Organizer confirms EC2 Stopped after successful
probe cleanup/report download; ten original containers preserved.

**Earlier second diagnostic, 2 November:** local second-diagnostic report
`infra/evidence/reset-diagnostic-20261102-1-report.json` shows seven prerequisites
passed, all three reset attempts failed in cycle 1, second cycle skipped. Helper
exit codes: team 1 = 2; teams 2/3 = 125 with gVisor StartRoot EOF. Application-state
OOMKilled=false is not helper OOM evidence. No cleanup errors; ten originals
preserved. Organizer confirms EC2 Stopped after report copy/shutdown. Root cause
remains unresolved. `probe_reset_startup.py` prepares a smaller four-case PID
comparison (32/64/64/32), keeping helper state/logs before removal and sampling
resource counters. Runtime/production broker are unchanged. Twenty-one offline
tests pass; probe is local-only and another AWS session is not approved.

**Focused reset diagnostic prepared, 2 November:** after organizer agreement,
`run_access_pilot.py --reset-diagnostic` uses a fresh fixed state directory and
report filename, requires existing runsc, and avoids package or Docker changes.
At most two reset cycles test three teams separately. A failure captures stdout/
stderr and app/helper metadata, checks remaining independent teams, and skips
the second cycle; timeout propagates into cleanup. Nineteen offline tests pass.
The original reset broker/helper and security restrictions are unchanged. No
remote follow-up execution yet. Instructions: `infra/pilot/RESET_DIAGNOSTIC.md`.

**First live access pilot, organizer-run, 2 November:** supplied console report
shows `status: failed`, seven passed checkpoints and no cleanup errors. Real
gVisor `release-20261026.0` (OCI spec 1.2.1), three app containers, authenticated
SSH/UID 1000, rejected malformed/cross-team management requests, editing and
restart/data retention ran successfully. Team 2's `reset-source probe` failed
because the helper exited 2; the actual error was lost by the runner's 500-character
stderr tail. Do not infer a specific runtime/filesystem cause or claim the reset
gate passed. All ten original running containers were preserved according to the
report. Host shutdown and local report download are awaiting organizer confirmation.
Local reporting now retains bounded stderr/stdout with both beginning and end,
plus per-team reset results. That reporting fix has not been tested remotely.
The downloaded `infra/evidence/access-pilot-report.json` was subsequently inspected
locally and matches those results. Sixteen offline tests pass, including a new
regression that preserves an error preceding a long Docker command. Instance
Stopped confirmation was subsequently supplied by organizer screenshots at about
14:46 IST on 2 November, also showing the successful report transfer and shutdown
command. No repeat test has been run. Keep the instance stopped.

**Resumed local preparation, 2 November:** organizer will perform AWS actions and
run guided commands. `infra/pilot/run_access_pilot.py` and `build_access_pilot.py`
prepare a manual three-team gVisor/SSH test; instructions are in
`infra/pilot/MANUAL_PILOT.md`. The builder packages current access scripts and a
checksum manifest without networking or keys. Fifteen offline checks pass. No
live run or remote changes occurred. The runner requires a pre-existing shutdown
schedule, uses temporary 64 MiB RAM storage and loopback SSH, checks functional
team access/restart/reset, and attempts scoped cleanup with a report. gVisor's
signed package/repository are intentionally retained; durable storage, hostile
network egress and full event validation remain pending.

**Overnight checkpoint, 2 November:** user requested continuing tomorrow. AWS console displayed `silverhill-dev` as Stopped; SSH to the former public address timed out. Do not restart it for housekeeping. Earlier temporary workloads/VPN were stopped before the host stopped. Local source, the final 50-team report and verified private backup remain saved. Next work is the still-unapproved bounded gVisor/SSH pilot in `infra/WORKSPACES.md`; no runtime/SSH/account installation occurred in the local preparation phase.

**Registration update, 2 November:** organizer reports about 70 teams / 144 people with variable team sizes. New local code supports 2..80 teams and 1..6 devices per team, including roster-based enrollment. These changes have not been uploaded/deployed. The completed 50-team synthetic test and 200 sequential VPN identities do not establish 70-team real-service capacity.

| Item | Current value / meaning |
| --- | --- |
| Provider / region | AWS EC2, Sydney `ap-southeast-2` |
| Instance | `silverhill-dev`, `m7i-flex.large`, 2 vCPUs / 8 GiB |
| Host OS / disk | Canonical Ubuntu Server 24.04 LTS x86-64; 30 GiB gp3 |
| Host login | `ubuntu`, SSH with a locally held `.pem` key |
| Project directory | `/home/ubuntu/ad-ctf/silverhill-dev` |
| Compose project name | `silverhill-dev`; must be passed explicitly because the archived YAML declares `faust-demo` |
| Game image | `ad-faust-demo:4d14451` |
| Source revision | `4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39` |
| Website | Server-loopback `127.0.0.1:9090`; laptop tunnel `localhost:19090` |
| Latest observed public DNS | `ec2-PUBLIC-IP.ap-southeast-2.compute.amazonaws.com`; changes after stop/start are possible |
| Current teams / service | Practice11, Practice12, Practice13; Practice Store (`practice-store`) |

The original college paths used `/home/iiitd/ad-ctf/faust-demo`. They are not current AWS paths. No college resources are part of the new design.

## Technology stack

| Technology | How we use it | Status / constraints |
| --- | --- | --- |
| EC2 On-Demand | Runs the Linux host | One development instance launched; event fleet unprovisioned |
| EBS gp3 | Persistent OS, configuration, Docker images and database volume | Persists across stop/start; remains billable while compute is stopped |
| AWS security group | Host network access, intended SSH from organizer's current IP | Recheck after client IP changes; no participant rules/VPN yet |
| Docker Engine 29.9.2 | Runs components in containers | Installed from Docker's official Ubuntu apt repository; hello-world passed |
| Docker Compose 5.6.1 | Combines YAML definitions into one project | Version reported by user output; use `sudo docker compose` |
| Python 3.13 | FAUST runtime, example service, checker and diagnostics | Inside saved image; participant REPL reported 3.13.17 |
| FAUST Gameserver | Controller, checking framework, submission and scoring | Three-team integration verified on AWS |
| Django 5.2 | Web app, admin UI, models and ORM diagnostics | Restored admin login verified |
| Gunicorn | Runs the Django WSGI app, two workers on port 8000 | Internal only |
| PostgreSQL 17 | Shared engine and web state; `postgres:17-bookworm` | Restored from custom-format dump |
| Nginx | Proxies web requests, serves collected static files | Saved `nginx:stable-alpine` image; host-loopback publish only |
| graypy / GELF | Checker diagnostic transport to a small UDP receiver | Not a full logging platform; chunked GELF omitted |
| Prometheus client | Private per-component metrics on port 9100 | No Prometheus or Grafana deployment |
| OpenSSH / PowerShell | Remote organizer shell, SCP transfer and local website tunnel | Windows laptop does not run Docker for this workflow |
| SHA-256 / tar / gzip | Integrity checks and archive packaging | Local and AWS checksum validation passed |
| WireGuard | Per-device keys, gateway namespace, per-team source translation | Implemented for isolated rehearsal; public/venue connectivity pending |
| SilverNotes | Proposed first real authenticated challenge | Not implemented |

No Redis queue, Kubernetes, managed RDS, AWS load balancer or managed AWS Client VPN is used by this development deployment. The protocol is direct TCP for Practice Store and submissions; the website uses HTTP inside the encrypted SSH tunnel.

## Current connections

```mermaid
flowchart TB
    L[Organizer laptop] -->|SSH and local forwarding| H[AWS Ubuntu host]
    H -->|127.0.0.1:9090| N[Nginx proxy]
    N -->|web:8000| W[Django / Gunicorn]
    W <--> D[(PostgreSQL)]
    CT[Controller] <--> D
    CK[Checker master] <--> D
    SU[Submission] <--> D
    CK -->|9999: SET / GET| T[Team11 / Team12 / Team13 services]
    CK -->|UDP 12201| LG[Private checker logs]
    T -->|Manual simulated participant submission| SU
```

The last arrow describes requests made from the participant Python session inside a team container; the toy service itself does not automatically submit flags.

| Network | Members / role |
| --- | --- |
| `silverhill-dev_backend` | Internal database, web and engine communication |
| `silverhill-dev_frontend` | Proxy-facing network; host port remains loopback-only |
| `silverhill-dev_game` | Internal `10.77.0.0/16`; toy targets, checker and submission |

| Address / port | Purpose |
| --- | --- |
| `10.77.11.2:9999` | Team 11 Practice Store |
| `10.77.12.2:9999` | Team 12 Practice Store |
| `10.77.13.2:9999` | Team 13 Practice Store |
| `10.77.0.10:6666` | Submission listener |
| `db:5432` | PostgreSQL; not host-published |
| Per-component `:9100` | Internal controller/checker/submission metrics |

## Deployment files on AWS

These files exist in the restored AWS project and in the backup archive; they are not all standalone files in this local workspace.

| File / path | Function and operational notes |
| --- | --- |
| `.env` | Database password, Django key and flag secret; keep mode 600, do not print or commit |
| `Dockerfile` | Builds from Python 3.13 slim-trixie, installs make/curl/unzip/ping/sudo, copies FAUST into `/opt/faust`, installs the Python package plus psycopg2-binary/Gunicorn/graypy, runs `make build`, records dependencies |
| `compose.yaml` | Base db/init/web/proxy, backend/frontend networks, pgdata/staticfiles volumes; declares `name: faust-demo`, overridden by CLI project name |
| `compose.override.yaml` | Adds team11/12/13 and fixed game addresses; non-root UID/GID 65534, read-only filesystem, dropped capabilities, no-new-privileges, 128 MiB / 64 PID limits |
| `compose.engine.yaml` | Defines controller, checker, submission and checkerlogs; private credentials, networking, limits, health checks and rotating logs |
| `config/demo_settings.py` | Django settings, database connection, `Asia/Kolkata`, allowed hosts localhost/127.0.0.1, static/data locations, dummy cache and console email |
| `config/initialize.py` | Sets practice site name/registration/landing page. Its old success text says rounds have not started without checking the counter; do not use that text as evidence. Avoid rerunning it over a restored DB unnecessarily |
| `config/nginx.conf` | Serves `/static/` from `/srv/static`; forwards other requests to `web:8000` and preserves Host/protocol headers |
| `config/practice_service.py` | Loads upstream example handler using runpy, adds a five-second connection timeout and threaded listener on `0.0.0.0:9999` |
| `config/checkerlogs.py` | Non-root UDP receiver on 12201; accepts plain/compressed GELF JSON, skips chunked messages; output can contain flags, so keep it private |
| `config/checker.sudoers` | Enables the checkermaster's required descriptor handling before running service-facing checker subprocesses as nobody; not participant sudo access |
| `config/watch_availability.py` | Historical diagnostic helper for detecting fresh DOWN / recovery status after a deliberate outage; inspect before reuse |
| `source/` | Pinned FAUST source copied into the built image; archived backup excludes `.git`, so `git` commands may not work in the restored tree |
| `source/AGENTS.md`, `source/project tooling.md` | Upstream operator development guidance; project tooling.md references AGENTS.md. Plain text, not running agents |
| `/opt/build-requirements.txt` (inside image) | Python dependency inventory captured when image was built |

The `init` one-off service normally runs migrations, collectstatic and initialize.py. During AWS restore we overrode it to run **collectstatic only**, preserving restored content and game state.

### Important FAUST source files inside `/opt/faust`

| File / directory | Function |
| --- | --- |
| `examples/checker/example_service.py` | In-memory key/value target; handles one newline-terminated command per connection |
| `examples/checker/example_checker.py` | Places flags with `SET tick flag`, tests invalid command handling and retrieves flags with `GET tick` |
| `src/ctf_gameserver/web/scoring/models.py` | Service, task, flag, check, capture, scoreboard, checker state and singleton GameControl models |
| `src/ctf_gameserver/web/registration/models.py` | Team records associated with users and network numbers |
| `src/ctf_gameserver/controller/controller.py` | Clock-driven orchestration of rounds and score calculations |
| `src/ctf_gameserver/controller/database.py` | Controller SQL for advancing rounds, creating tasks/flags and managing checking state |
| `src/ctf_gameserver/controller/scoring.py` | Score computation; accumulated records/late-game performance need representative testing |
| `src/ctf_gameserver/checker/master.py` | Schedules service-specific checker subprocesses; `--checkercount 1` is a master partition/count setting, not a guarantee of one subprocess at a time |
| `src/ctf_gameserver/checkerlib/lib.py` | Checker lifecycle, IPC and flag helpers; currently hardcodes five-tick historical lookback |
| `src/ctf_gameserver/submission/submission.py` | TCP submission protocol and response handling |
| `src/ctf_gameserver/lib/flag.py` | Flag encoding, MAC validation and embedded expiration timestamp verification |

## How a round and capture work

1. Controller advances the tick and creates database task/flag records.
2. Checker master launches the service's checker for a team.
3. Checker obtains its team's signed flag and places it through the application protocol; checks functionality and previous flags.
4. Status records are written to PostgreSQL.
5. A participant retrieves an opponent's flag through a vulnerability and submits it from their identified team network.
6. Submission verifies encoding, signature, expiry, ownership and duplicate rules; accepted captures are recorded.
7. Controller calculates the completed tick's scores; the website displays them.

`up` means the example checker's checks passed; its functional coverage is minimal. Healthy Docker status is process/endpoint readiness, not proof that flags were placed. `RECOVERING` after an in-memory restart can indicate missing historical flags even though the process is running.

### Flag-lifetime correction

The pinned model's **Currently unused** help text is stale. Current source inspection confirms that `checker/database.py` reads `valid_ticks`, `checker/master.py` assigns it to `flag_valid_ticks`, and flag generation uses `contest_start + (flag_valid_ticks + tick) * tick_duration`. With `valid_ticks=5` and 120-second rounds, expiration is the start of tick+5. `lib/flag.py` rejects expiration strictly earlier than the current UTC instant, so the exact expiration instant itself is accepted. A local boundary test of the pinned implementation verifies before/equal/after behaviour. Actual submission OLD rejection was also demonstrated previously. Freeze this value before play: changing it affects regenerated flag contents. Checker history remains separately hardcoded to current plus five prior ticks.

Flag IDs are published at `/competition/teams.json`, grouped under `flag_ids`, for completed ticks only. `teams_json` uses a 60-second page cache. There is no separate flag-ID URL in this pinned checkout.

## Manual participant exercise

For the current demo, an organizer enters Team 11's container as UID 65534 using `docker exec`. This provides source-network identity while VPN onboarding is unfinished; real participants must not receive host Docker privileges.

The user manually verified:

- `SET mytest hello` on Team 11 returned `OK`; `GET mytest` returned `hello`.
- The same GET on Team 12 returned `NODATA`, showing separate data stores.
- The checker source uses the tick number as the key, not the word `flag`.
- A GET for a Team 12 tick retrieved its flag without authentication.
- Submission of an expired flag returned `OLD`; a fresh round-10 flag returned `OK`.
- The scoreboard updated after scoring.

Submission response lines include the submitted token plus a status, so a real response need not equal the bare string `OK`. Relevant codes: OK accepted, OLD expired, DUP already submitted by that team, OWN own-team flag, INV invalid format/signature. Keep target and submission sockets separate, consume the submission welcome banner through its blank line, and close sockets/streams afterwards.

This establishes offense and engine integration. Defense is pending a real patchable challenge: authentication and ownership must exist so legitimate checker reads can survive the intended patch.

## Operations

### Compose selection

Use the explicit project name consistently. For engine operations combine all three files:

```bash
cd ~/ad-ctf/silverhill-dev
sudo docker compose --project-name silverhill-dev \
  -f compose.yaml -f compose.override.yaml -f compose.engine.yaml ps
```

`ps` only inspects state. `up` creates/starts the services selected after it and their dependencies; it does not automatically start every service in the file when explicit service names are supplied. Avoid `down -v`, prune or database resets during normal operation.

### SSH and website tunnel

In Windows PowerShell, replace `CURRENT_PUBLIC_DNS` with the AWS console value:

```powershell
ssh -i "$env:USERPROFILE\Downloads\silverhill-dev-key.pem" -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L 127.0.0.1:19090:127.0.0.1:9090 ubuntu@CURRENT_PUBLIC_DNS
```

Keep the terminal open; browse `http://localhost:19090/` and `/admin/`. Admin username is `admin`; password is not documented here. A new public address after stop/start does not imply a new host key; verify unexpected changes. A dropped SSH session did not stop the containers in the observed incident.

The private key originally failed Windows OpenSSH checks because another local group had access. Its file ACL was restricted to the user's account; no key contents were printed. Never share the key as a website-preview mechanism.

### Stop/start and session timer

Use EC2 **Stop**, not Terminate, with graceful OS shutdown. Compute stops billing when stopped; retained EBS storage remains billable. The auto-assigned public IP is released; an independently allocated Elastic IP would remain billable. No Elastic IP was allocated in this workflow.

On restart: get the current public DNS, reconnect, inspect `sudo docker ps`, and schedule a new timer if appropriate:

```bash
sudo shutdown -P +180 "SilverHill development session time limit"
sudo shutdown --show
```

Confirm EC2's OS-initiated shutdown behaviour is Stop before using this. Timer state does not substitute for inspecting AWS's actual Stopped state or billing. Commands to change/cancel a timer should be intentional and discussed, rather than silently extending runtime.

### Permissions and stdin lessons

- Restoring under `umask 077` made `config/practice_service.py` mode 600. Non-root team containers exited with Permission denied.
- Fixed that one non-secret script to 644, then explicitly restarted the containers to clear restart backoff/unhealthy state. All three became healthy.
- `config` was set to 755 and `config/checkerlogs.py` to 644 for non-root log access. `.env` remains 600 and the project directory restricted.
- Do not recursively make all files world-readable. Check mounted scripts and directory traversal rights according to the container's user.
- In pasted Bash heredocs, commands not meant to read script input use `</dev/null` and, where applicable, Compose `--interactive=false`. Python heredocs and dump restores intentionally retain bounded input.

## Backups and restoration

Local verified backup: `C:\Users\ORGANIZER\Downloads\silverhill-20261023T184146Z-egkZD9`.

AWS uploaded copy: `/home/ubuntu/silverhill-20261023T184146Z-egkZD9`.

| Backup file | Contents |
| --- | --- |
| `database.dump` | PostgreSQL custom-format snapshot |
| `config-and-source.tar.gz` | `.env`, Dockerfile, three Compose files, config and source |
| `images.tar.gz` | Exported FAUST app, PostgreSQL and Nginx images; approximately 281 MiB |
| `source-commit.txt` | Source revision record |
| `build-requirements.txt` | Python dependency versions |
| `image-ids.txt` | Saved image identifiers |
| `SHA256SUMS` | Integrity manifest for six other files |

All six checksums passed on the laptop and after SCP upload to AWS. The operator inspected archive configuration/source without printing `.env` contents. Backups contain credentials and require private handling.

AWS restore sequence used: fresh project directory; load exported images; start PostgreSQL; pg_restore into fresh database; check counts; collect static assets; start web/proxy; HTTP checks and browser login. Restored counts were teams=3, captures=1, flags=30, checks=30.

Pre-reset checkpoint: `/home/ubuntu/ad-ctf/backups/before-rehearsal-oLXTvSNm.dump`. Its archive listing was readable; it was not independently restored. The original October snapshot did pass an isolated database restore test. Current AWS game data has changed since these snapshots; a new backup is required to preserve the latest rehearsal.

## Local workspace file index

| Path | Purpose / status |
| --- | --- |
| `decisions.md` | Current choices, rationale, tradeoffs and pending decisions |
| `checked_test.md` | Living performed/planned test checklist, scope, evidence and failure history; update after each run |
| `tech.md` | This live technical/file/operations reference |
| `handover.md` | Author-facing event context, real-service/checker contract, persistence, deployment and acceptance evidence |
| `infra/README.md` | Infrastructure tool usage and validation limits |
| `infra/READINESS.md` | Current readiness gates and final inputs |
| `infra/generate.py` | Creates fresh isolated diagnostic projects, new secrets, pinned images, 2..50 teams and loopback proxy; refuses output reuse |
| `infra/templates/` | Non-secret settings, proxy, initialization, status/clock helpers, checker sudoers and upstream diagnostic wrapper |
| `infra/operate.py` | Restricted diagnostic status/stop, exported-snapshot backup, no-network exact-count restore verification |
| `infra/recover.py` | Private verified archive recovery into a fresh DB/web/static project; engine/targets remain stopped |
| `infra/monitor.py` | Bounded host/container/checker evidence, excluding raw application logs and flags |
| `infra/peers.py` | Private WireGuard /32 device configurations, preshared keys and public-key roster; no keys printed |
| `infra/gateway.py` | Gateway namespace, game bridge attachment, per-team NAT and namespace firewall; owns/checks its teardown record |
| `infra/vpn_lab.py` | Disposable real-WireGuard namespace authentication/isolation/spoofing test with cleanup |
| `infra/vpn_integration.py` | Two local generated peers exercise real Docker services and FAUST identity metrics |
| `infra/fault_test.py` | Bounded intentional outage/restart of the final synthetic team with guaranteed restart cleanup |
| `infra/expiry_check.py` | Installed FAUST master/expiry boundary test with synthetic inputs and mocked DB/clock |
| `infra/scoring_benchmark.py` | Actual migrated PostgreSQL schema and scoring over synthetic late-game capture data; removes scratch containers |
| `SilverHill_Architecture_and_Progress.md` | Detailed historical October prototype handoff; hosting status superseded |
| `research/README.md` | Original research index; contains historical no-cloud/no-live-test statements that are no longer current |
| `research/server_preflight.sh` | Read-only inventory helper originally for the college host |
| `research/next-step-services.sh` | Historical script creating the toy services/network and connectivity checks |
| `research/next-step-engine.sh` | Historical engine/log/sudoers provisioning and game-start script |
| `research/next-step-availability.sh` | Historical deliberate outage and recovery observation procedure |
| `research/next-step-backup.sh` | Historical source/database/images backup and isolated restore-check procedure |
| `research/cost_model.py` | Earlier DigitalOcean model; not the current AWS estimate |
| `research/sources/faust/` | Local upstream source used to inspect the pinned implementation; not a local running deployment |
| Other `research/sources/` repositories | Earlier ForcAD, FAUST deployment automation, saarCTF and EnoEngine comparison material; not deployed stack |

Historical scripts hardcode the old directory/project assumptions. Inspect and adapt them before reuse; do not run them blindly on AWS. References to missing old research artifacts are not proof those files currently exist.

## Validation and current session checkpoint

The October/earlier-November prototype evidence below was user-supplied. In the 1–2 November continuation, the operator independently connected to the AWS host and executed the isolated infrastructure tests documented below. Original `silverhill-dev` was inspected and preserved.

| Check | Result / scope |
| --- | --- |
| Docker installation / hello-world | Passed on AWS |
| Backup integrity locally and after upload | Six checksums passed |
| AWS database + website restoration | Counts verified; homepage, scoreboard and admin CSS HTTP 200 |
| Admin browser login through SSH | Passed |
| Team services after permission repair | All three healthy |
| Host stop/start persistence | DB/web and team containers resumed; actual EC2 Stopped state observed during break |
| Fresh practice reset | Round=-1; teams preserved=3; old practice results cleared |
| New controller/checker/submission startup | Healthy readiness reported |
| Fresh checker results | Teams 11/12/13 up in rounds 5, 6, 7 |
| Manual capture and expiry | OLD for an expired flag; OK for fresh opponent flag; scoreboard change confirmed |
| AWS deliberate outage/recovery retest | New isolated 50-team diagnostic: team 50 DOWN in tick 2, RECOVERING after restart in tick 3 |
| Real defensive patch / persistent challenge data | Pending |
| VPN local integration | Real generated peers reached Docker services and FAUST with distinct team identities; Internet/venue pending |
| Participant patch management / real-service full-scale load | Pending |

Latest scheduled rehearsal: 1 November 2026, 22:39:06–23:39:06 IST, 120-second rounds. Latest scheduled host shutdown: 2 November 2026, 01:23:28 IST. These are historical session timestamps, not a guarantee of current runtime state. Inspect host clock, GameControl and `shutdown --show` before resuming. Starting an engine with an expired schedule is not a fresh rehearsal.

### Independent infrastructure continuation, 1–2 November

**Paused by user on 2 November to limit usage.** Temporary test containers and the rehearsal VPN gateway were stopped; the original `silverhill-dev` was preserved. Fresh aligned project `silverhill-rehearsal-50c` was interrupted during tick 5: its saved snapshot contains 50 teams, 300 tasks/flags and 268 completed checks, so do not call this a completed aligned run. Snapshot: `/home/ubuntu/ad-ctf/silverhill-rehearsal-50c/backups/20261101T190552243735Z`. The earlier failed/partial runs and completed VPN, recovery and scoring evidence remain on the host. No public ingress, billing-plan change or new EC2 instance was made. Continue in small agreed steps; do not resume broad testing automatically.

Tool sources were uploaded to `/home/ubuntu/ad-ctf/silverhill-infra-20261101/infra`. New generated projects are separate from the original `silverhill-dev`, with private backend/database volumes and game subnet `10.78.0.0/16`. Website port 19091 is bound only to server loopback. The generator's image IDs match the already-loaded app/PostgreSQL/Nginx images, not mutable tags.

- `silverhill-rehearsal-3`: initialized fresh; 3/3 checks OK; transaction-consistent backup and isolated exact-count restore passed. Containers/networks removed after backup; named volumes retained.
- `silverhill-rehearsal-50`: first scaling attempt hit a checker OOM at the 768-MiB ceiling. Docker emitted an OOM event. Saved failed-state snapshot: 50 teams, 100 tasks/flags, zero completed status checks. Stopped/removed its containers and networks; backup/volumes retained.
- `silverhill-rehearsal-50b`: fresh 3-GiB checker allowance; scheduled 2 November **00:05:17–00:20:17 IST**, two-minute ticks. Initial 50/50 OK, no checker restart/OOM. Deliberate team-50 outage in tick 2 was detected; tick 3 showed RECOVERING. Final monitored totals and shutdown state are recorded with the local evidence.
- WireGuard isolated lab: ten checks passed, including authenticated handshakes, distinct per-team translation, allowed service traffic, blocked laptop/management/backend/unlisted-port traffic, spoof rejection and namespace cleanup.
- Actual gateway integration: seven checks passed; generated peers for teams 1 and 2 reached the real services and submission endpoint, and FAUST connection metrics incremented under the correct team numbers.
- Private peer directory: `/home/ubuntu/ad-ctf/silverhill-vpn-private-20261102`, 200 device configurations. Permissions restrict private contents; no bundles have been distributed. Kernel namespace `sh-gateway-50` is a rehearsal attachment, not a reboot-persistent public service. No cloud ingress, host firewall rule or host route was changed by this continuation.
- Expiration test: actual installed master generation path and verification accepted before/equal expiration, rejected after, and changed output when `valid_ticks` changed. Inputs/database/clock were synthetic; live game state was untouched.
- Synthetic end-game scoring benchmark: actual FAUST migrations/schema, 50 teams, one service, 150 ticks, 7,500 flags and **367,500 captures**. Scoring produced 50 correct aggregate rows in **0.479 seconds**, with about **143 MiB app peak RSS**. Seeding took 6.97 seconds. Temporary database/app containers were removed. This measures accumulated data volume only, not five hours of elapsed gameplay or real challenge capacity.

Current AWS console check: **Free plan**, **$120 remaining credits**, **32 applied Standard On-Demand vCPUs in Sydney**, 5 default and 2 utilized. Estimates can lag; no plan upgrade, quota change or new EC2 instance was made. The scheduled development shutdown remains 2 November 01:23:28 IST.

### Approved completed rehearsal, 2 November

After the earlier pause, the user approved one fresh bounded run. `silverhill-rehearsal-50d` ran **00:56:11–01:08:11 IST**: six 120-second rounds, 50 teams, one synthetic service. **All 300 tasks/flags/checks completed; every round had 50 OK results; zero missing checks, restarts or OOM events/kills.** Maximum/p95 checker duration: 10.415/10.262 seconds. Peak checker memory: 1,144,057,856 bytes (about 1.07 GiB). No captures were submitted in this checker/scheduling run.

Local redacted evidence: `infra/evidence/50d-final-report.json`. Remote snapshot: `/home/ubuntu/ad-ctf/silverhill-rehearsal-50d/backups/20261101T193853524403Z`. A private archive was saved under `C:\Users\ORGANIZER\Downloads\silverhill-infra-private-20261102`; all three backup manifest checksums passed locally. It includes the existing 200-device VPN bundle, with team 50/device 4 intentionally revoked.

`infra/run_bounded_rehearsal.sh` uses a cleanup trap. Direct inspection confirmed its temporary containers stopped and only the original `silverhill-dev` containers remained running. No new instance, billing change or shutdown extension occurred. Host shutdown remains **01:23:28 IST**. This passes the short synthetic diagnostic, not real-service capacity or the full five-hour rehearsal. Ask before another resource-heavy run.

## Sources and precision

Local container/access preparation is documented in `infra/WORKSPACES.md`. New files: `roster.py` (shared limits/validated actual device counts), `workspaces.py` (file-only container/policy preparation), `team_access.py` (root-owned per-team broker), `ssh_gate.py` (strict SSH command parser), `reset_source.py` (restore starter source without mounting app data), SSH/sudoers review templates, roster/service examples, and a neutral three-team fixture under `infra/pilot/`. `pilot/prepared/` contains the generated three-container plan, with access disabled and external storage/network prerequisites. It is not deployed.

Validation: `python -B -m unittest discover -s infra/tests -v` passed 13 tests. They check synthetic 70-team/144-device enrollment, 80-team bounds, six-device support, separate storage, identity/input/runtime/mount guards, disabled access, app-user shell command construction, source reset/data separation and restart rate limiting. Docker/key generation and privileged operations are mocked. Actual SSH/sudo/gVisor, disk limits, initial volume ownership, multi-host routing and host/metadata/backend isolation remain pending. No AWS call, deployment, real key creation or heavy test was performed in this local phase.

- The restored/pinned FAUST source and archived Compose/config files are the implementation reference.
- [FAUST documentation](https://ctf-gameserver.org/) explains the engine and networking assumptions.
- [Docker security](https://docs.docker.com/engine/security/) explains why shared daemon access is privileged.
- [AWS stop/start behaviour](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/how-ec2-instance-stop-start-works.html) explains persistence and remaining costs.
- [AWS project spend limits](https://docs.aws.amazon.com/accounts/latest/reference/create-spend-limit.html) are different from ordinary notification-only budgets.
- [AWS credit terms](https://aws.amazon.com/awscredits/) and [India tax information](https://aws.amazon.com/tax-help/india/) govern billing; do not infer zero payable tax from a positive credit balance.
- [AWS Sydney Linux compute feed](https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/Asia%20Pacific%20(Sydney)/Linux/index.json) supported the dated compute estimate; prices must be refreshed before a materially different deployment.

Public-source links are references, not evidence that the current account has a particular quota, credit balance or payment status.
## Local platform preparation, 5 November 2026

116 offline tests pass. `platform_images.py` freezes explicit native image roles;
`generate.py` and `workspaces.py` consume locks and refuse automatic pulls.
Storage-first startup checks native host/image identities before mutations.
`host_preflight.py` is read-only and does not contact cloud APIs. The old pilot
cannot install/register gVisor or restart Docker without an explicit opt-in.

`build_python_service.py` builds stdlib services from a bounded private release
context and a pinned architecture-specific official Python base. Separate amd64
and arm64 service images were built locally. The rebuilt amd64 image passed all
six two-copy checker/patch/persistence/container checkpoints; the original image
also passed six after Docker recovery. Both cleanup lists were empty and existing
running containers were preserved. ARM has not been executed; its build requires
no target execution and does not count as native gVisor evidence. ARM FAUST/control
stack artifacts and end-to-end scored integration remain unvalidated.

The broker now implements feature-gated start/stop with existing identity, guard,
storage and lock checks. Source reset remembers whether the service was running.
No deployed policy was changed. Common workspace was still unimplemented at this checkpoint.

## 6 November — source-only common workspace and local wiring results

`workspace_shell.py` generates and validates pinned UID1000, read-only, networkless
team shells mounting only their own service sources and a scoped control endpoint.
`workspace_control.py` binds team identity at the listener and accepts only six
named-service actions, with bounded input/output, workers and deadlines. The
production worker retains the existing broker's runtime/storage/network checks.
`workspace_client.py` supplies the participant `silverhill` command; `vi` is
included in separately pinned amd64/arm64 workspace images. Only amd64 was executed.

Bare SSH selects the common workspace when approved access is enabled. Generated
access flags remain false. `startup.py prepare` creates applications without
starting them; `workspace_boot.py` separately manages the shells. Reset pauses the
workspace while restoring source, records its exact container identity in a
root-owned journal, then resumes it. Offline recovery tests refuse changed or
uncertain identity. Native pause/reset and host-socket operation remain unverified;
the gVisor host-socket default requires explicit review before deployment.

Validation: **133 offline tests passed on Windows and Ubuntu WSL**. Both generated
Compose plans validate. A two-team/two-service runc fixture passed five checks for
source visibility/isolation, scoped controls, stopped-service workspace access,
restart/data persistence and prohibited host/Docker access. Its organizer adapter
is disposable and is not production gVisor/SSH acceptance.

A separate fresh local FAUST/SecretBin project passed five game-wiring checkpoints:
real checker IPC and engine flags, accepted team-mapped organizer diagnostic
submission, public offense-score increase and successful later checker/history
after the intended defensive patch. Six checks were observed: five UP and one
DOWN during the deliberate restart. The next complete round had both teams UP.
The flag was reconstructed by the organizer; no participant attack is claimed.

Successful trials have no cleanup errors and preserve nine original local
containers. Earlier failed trials remain private; one missed disposable sender
and its empty network were removed after exact ownership checks, with follow-up
evidence retained. [Sanitized evidence](infra/evidence/common-workspace-local-20261106.json).

Docker Desktop again failed on inaccessible local runtime socket paths. Renaming
only the two stale runtime directories after stopping failed Docker processes
restored the engine without deleting images/data or resetting WSL. This remains
a workaround, not a proven permanent fix. No cloud access or changes occurred.

Windows Docker failed on two inaccessible stale runtime sockets. Preserving the
exact runtime directories under timestamped sibling names allowed Desktop to
recreate them and start Engine 29.1.2. No factory reset, disk deletion or pruning.
See [local recovery](docs/LOCAL_DOCKER_RECOVERY.md),
[portability guide](docs/CLOUD_PORTABILITY.md) and
[evidence](infra/evidence/platform-preparation-20261105.json).

## 6 November — user-run Azure host preflight

The organizer supplied fresh SSH output: aarch64, two CPUs, 7.7 GiB RAM,
6.9 GiB available RAM and 9.6 GiB free on the 29-GiB root filesystem. Docker
server 27.5.1 responds to client 29.1.3 using negotiated API 1.47. Only runc
runtimes are registered; runsc and wg were not found by the command-path checks.
Five old containers remain active in that output: the RSA challenge, Nginx,
CTFd, Redis and MariaDB. Stopping these is explicitly authorized; no stop result
has yet been supplied. Preserve containers, images, volumes and existing files.
The current small machine is a pilot target, not verified event capacity.
No direct Azure access or host modification was performed by the local tooling.

The organizer then supplied successful stop output for all five named containers
and an empty `docker ps` table. This confirms no Docker containers running at that
checkpoint, not a VM shutdown or absence of non-container host services. No
container/image/volume deletion or Docker daemon restart was requested or reported.

## 6 November — ARM prerequisite installer prepared, execution pending

The organizer confirms kernel 6.11.0-1018-azure, cgroup v2/systemd and empty Docker
settings/default runc. Four legacy containers have always restart policies; the
old challenge uses unless-stopped. All five were already stopped by the organizer.
The guarded prerequisite installer backs up settings and suspends all old automatic
restart policies before installing signed release-channel gVisor and Ubuntu
WireGuard tools, then reloads Docker while retaining default runc. No global
host-socket permission is added. The six offline refusal tests pass on Windows and
Ubuntu WSL; the complete suite passes 139 tests on each. Native installation has
not been run or claimed successful. See infra/ARM_HOST_PREPARATION.md. No direct
Azure access was performed by the local tooling.

## 6 November — organizer-confirmed ARM prerequisite installation

Organizer-pasted SSH output confirms the installer completed on ARM64 Ubuntu:
runsc package 20261102.0 (release-20261102.0), WireGuard tools
1.0.20210914-1ubuntu4, runsc registered and default runc retained after Docker
reload. All 46 existing container IDs were preserved with zero running. Six
non-no automatic restart policies were suspended after their original settings
were saved under /var/backups/silverhill/arm-prerequisites-20261106T143522429774Z.
Only two new packages were installed; the output shows zero upgrades, a pending
kernel notice and deferred service restarts. No reboot occurred. VPN activation,
cloud rules and game creation remain untouched by this prerequisite step.

Prepared pilot/native_arm_smoke.sh for the next organizer-run step: pinned ARM64
BusyBox, explicit runsc, network none, UID1000/read-only/capability and resource
restrictions, bounded execution, unique-labelled fixture cleanup and original
container inventory comparison. Bash syntax validation passed locally; native
execution is pending. Logs go under ~/silverhill/reports. See sanitized evidence
infra/evidence/azure-arm-prerequisites-20261106.json. No direct cloud access was
performed by the local tooling.

## 6 November — native ARM64 gVisor basics passed

Organizer-supplied native smoke output reports Runtime=runsc, Network=none,
User=1000:1000, aarch64 execution, read-only root refusal and no Docker socket.
The unique temporary fixture was removed, and the original container-ID inventory
was preserved with all old containers stopped. Output is retained under the
organizer home at silverhill/reports/native-arm-smoke-bh1zGje8/output.log.
This passes basic native execution only, not real-service compatibility, shared
workspace/control sockets, reset recovery, VPN, participant solving or capacity.
Sanitized evidence: infra/evidence/azure-arm-smoke-20261106.json.

The previously prepared private real-service ARM64 archive was rehashed locally
and matches its frozen build report. Destination upload/load and image identity
verification are the next organizer-run step; no native application success is
claimed yet. No direct cloud access was performed by the local tooling.

## 6 November — real-service archive imported; destination identity check pending

Organizer output confirms the frozen ARM service archive checksum passed and
Docker loaded its versioned tag. The follow-up inspect command incorrectly used
the source store's manifest digest as a destination-local image ID and failed.
Local inspection verifies the archive's manifest and config digests separately;
its config is Linux/arm64/UID1000 with the expected eight rootfs layers. A private
identity-mapping report preserves these digests. Destination tag inspection and
comparison remain pending; do not erase image checks or alter the Docker store.
No application container was started by this upload/load step.

## 6 November — destination ARM service image identity verified

Organizer-pasted tag inspection reports the archive config digest as the loaded
image ID, with Linux/arm64, UID1000 and the same eight rootfs layers. This resolves
the previous manifest/config mismatch without weakening image checks or changing
Docker's store. Preserve the original failed inspect as historical evidence.
The imported image is not yet native application runtime acceptance.

Prepared --secretbin mode in pilot/native_arm_smoke.sh using the verified loaded
config ID. It starts one networkless bounded UID1000/runsc service with temporary
16-MiB data, tests health and synthetic own-account register/login/write/read,
then cleans up. This does not test persistent volumes, common workspace, source
reset, checker or VPN. Bash syntax and embedded Python parsing passed locally;
native application execution remains pending user output. Destination identity
is recorded in infra/evidence/azure-arm-image-import-20261106.json. No direct
cloud access was performed by the local tooling.

## 6 November — native ARM SecretBin application smoke passed

Organizer-supplied --secretbin output confirms the verified config image ran
under runsc/network none as UID1000, with read-only root and privileged=false.
Health, synthetic own-account registration/login/paste write/read and SQLite
access passed. The unique fixture was removed and the original stopped-container
inventory was preserved. Output lives under the organizer home at
silverhill/reports/native-arm-smoke-EliqqR7j/output.log. Data was size-bounded
16-MiB tmpfs and discarded at cleanup: this does not prove persistence, common
workspace/source reset, the author checker, VPN or event capacity.
Sanitized evidence: infra/evidence/azure-arm-service-smoke-20261106.json.

The separately built ARM64 workspace image was exported locally into a private
versioned artifact folder. Its archive checksum, manifest/config digest chain,
Linux/arm64/UID1000 and seven rootfs layers were verified from the archive.
Destination workspace image load and native runtime acceptance remain pending.
No cloud API or direct remote session was used by the local tooling.

## 7 November — native workspace image verified; bounded storage prepared locally

Organizer-supplied checksum/load/tag output matches the exported workspace archive
and its Linux/arm64/UID1000 destination config ID. This proves import/identity;
workspace execution and production controls/reset remain unverified there.
Prepared a two-team source/data storage bootstrap using the unchanged frozen
storage helper: four new 64-MiB ext4 image files, 256 MiB total, bounded inodes,
labelled source/data volumes and existing backing-disk reserve checks. It checks
the expected host/images, no running containers, helper checksum and absence of
old pilot state. It never overwrites existing files or formats a physical disk.
With --apply it installs root-owned helper/plan code under
/opt/silverhill-pilots/arm-workspace-20261107 and allocates storage under
/var/lib/silverhill-storage/azure-ws-pilot. No packages, runtime aliases, network
changes, accounts, boot units or containers are created. Partial failures remain
for review and may not be blindly rerun. Keep successful storage for the next
pilot stage; reboot reattachment and source/data persistence are not yet proven.

Four new bootstrap guard tests passed; the complete 143-test suite passed on
Windows and Ubuntu WSL. A private checksummed three-file transfer bundle is
prepared. Execution on Azure is pending organizer output; no direct cloud access
was used by the local tooling. See infra/pilot/ARM_WORKSPACE_STORAGE.md and
infra/evidence/azure-arm-workspace-image-20261107.json.

## 7 November — native bounded storage prepared; files/persistence pilot ready

Organizer output confirms four 64-MiB backing filesystems verified, each reporting
61,820,928 filesystem bytes, 60,456,960 available bytes and 4096 inodes (4085 free).
The backing-disk reserve is 3,008,482,508 bytes. All 46 original containers remain
preserved with zero running. State is /var/lib/silverhill-storage/azure-ws-pilot/state.json;
root-owned setup report is under /opt/silverhill-pilots/arm-workspace-20261107.
This passes allocation/identity only. Source/data persistence is not yet proven.
See infra/evidence/azure-arm-storage-20261107.json.

Prepared native_workspace_files.py for an organizer-run two-team fixture using
those volumes and verified images. It seeds exact frozen source, checks source-only
workspaces and own-account SQLite data, editing isolation, workspace availability
while apps stop, actual app replacement and source restoration with retained data.
The reset test stops both source writers and runs the frozen source-only helper
with explicitly limited root-inside-gVisor capabilities; live pause/RPC/SSH is not
claimed. Every active container is labelled, resource-limited and networkless;
main commands have independent seven-minute lifetimes, with a five-minute runner
deadline and exact owned-container cleanup. Existing storage and synthetic data
remain for later stages. Earlier reports are preserved; failure cleanup is reported.

Four new ownership/mount/construction/client-parsing tests pass; all 147 offline
tests pass on Windows and Ubuntu WSL. A private checksummed transfer bundle is
ready. No native execution of this runner or direct cloud session occurred here.
See infra/pilot/NATIVE_WORKSPACE_FILES.md. Production host-socket controls, live
reset-pause recovery, common SSH/VPN, author checker/game and event capacity remain open.

## 7 November — seven native workspace/files/persistence checks passed

Organizer output reports passed-files-and-persistence-only with all seven
checkpoints: distinct bounded source/data, native editor/client-help, matching-team
source sharing, workspace availability while its app stops, actual application
removal/recreation retaining source/login/paste, source-only restoration retaining
data and the other team, and retained filesystem identities with no observed OOM
or automatic restarts. Failures and cleanup_errors are empty. Original inventory
was preserved, zero containers remain running and the 256-MiB store is retained.
Private report: /opt/silverhill-pilots/arm-workspace-20261107/reports/native-files-3280ec96360da6da/report.json.

Reset stopped both source writers and lifecycle actions were organizer-operated;
production RPC/SSH/VPN/checker and live reset-pause acceptance remain unproven.
Sanitized evidence is infra/evidence/azure-arm-workspace-files-20261107.json.
The next gate is runtime/control transport inspection before any reviewed
workspace-only host-socket configuration. No direct cloud session was used by
the local tooling, and no runtime or network change was made in this continuation.

## 7 November — current runtime settings confirmed; help command corrected

Organizer-pasted Docker runtime JSON shows default runc and only one configured
entry: runsc at /usr/bin/runsc with no runtime arguments. No workspace runtime
alias exists yet. The earlier --help filter produced no host-UDS output; release
source cli/help.go explicitly directs operators to runsc flags for top-level
options, and cli/cli.go registers that command and config flags. The corrected
read-only flags inspection is pending destination output. No configuration,
container or network change was made. Workspace generation/validation and the
reviewed backed-up runtime installer must be updated together before enabling
native in-shell service controls.

## 7 November — workspace-only runtime and backed-up installer prepared

Organizer flag output confirms host-UDS none/open/create/all with default none.
The modern open option is selected for a separate runsc-workspace entry; the
application runsc entry remains /usr/bin/runsc without arguments and default runc
is preserved. New common-workspace generation/validation requires the separate
name. Startup/entry verify root-owned runtime config, exact profile arguments,
reviewed release-20261102.0 and loaded registration. Generated access flags remain
false; no existing deployed plan is rewritten by this local change.

The standalone workspace_runtime.py installer requires the reviewed ARM host,
expected existing settings and zero running containers. --apply saves original
bytes/proposal/report under /var/backups/silverhill, validates the JSON with dockerd,
serializes its config write, atomically replaces daemon.json and reloads Docker.
It verifies unchanged profiles/inventory and zero running containers. Failures
attempt exact-byte restoration/reload only if no other administrator has changed
the file. A concurrent writer is preserved and reported, not overwritten. No
packages, images, sockets, accounts, cloud rules, containers or daemon restart are
requested. Destination installation remains pending user output.

Nine added runtime/entry boundary and rollback cases bring the suite to 156 passing
tests on Windows and Ubuntu WSL. A separate local Linux atomic roundtrip preserved
exact bytes/mode and removed its temporary files. A Windows path-string issue was
caught offline and corrected before packaging; configuration data now keeps the
POSIX binary path independent of the preparation host. All validation is local;
no direct cloud session occurred. Actual host-socket connectivity, application
refusal, root broker operations/live reset-pause and SSH remain release gates.
See infra/WORKSPACE_RUNTIME.md.

## 7 November — native workspace runtime registered by organizer

Organizer-supplied checksum and installer output confirms runsc-workspace with
--host-uds=open, unchanged default runc/application runsc, all 46 original
containers preserved and zero running containers. Backup:
/var/backups/silverhill/workspace-runtime-20261106T195706627526Z. Status remains
registered-not-transport-tested. No direct Azure session occurred through local
tooling. Native socket transport, production worker actions/live reset-pause and
participant SSH/VPN/gameplay remain separate acceptance gates.
Evidence: infra/evidence/azure-arm-workspace-runtime-20261107.json.

## 7 November — native transport-only probe prepared

Prepared native_control_transport.py: two native runsc-workspace fixtures and
one ordinary-runsc comparison, network none, UID1000, read-only roots and one
assigned read-only socket mount each. No source/data volume is mounted. The
temporary host listener calls the frozen production parser/handler with a
synthetic status-only worker, not production service dispatch. It tests the
packaged client, assigned endpoint/team, malformed requests/recovery and ordinary
application socket refusal. No real service action or participant access is enabled.

The runner uses a 180-second alarm, 240-second guest idle lifetimes, guarded
label/name/image cleanup and socket inode/directory ownership checks. It preserves
original stopped inventory and retains a private report. No Docker config, cloud
network, package, user, image or bounded-store change is requested. Destination
execution remains pending organizer output.

Current validation: 163 tests pass on Linux; 162 pass and one Linux-only socket
case skips on Windows. The new real local Unix-socket case exercises both team
endpoints with half-closed bounded requests and rejects invalid inputs. A
pre-existing Windows oversized-request test exposed reset-on-unread-data behavior;
it now accepts that Windows rejection while still requiring no worker call and
thread termination. Production request handling was not changed.

## 7 November — first native transport probe failed before connect; retry prepared

Organizer output from native-transport-cc3e3662dbfd3cd5 reports zero checks and
PermissionError at the embedded client's unassigned nested socket path lookup.
pathlib.exists did not return false on that denial. Socket connect was never
reached, so this is not evidence that host-UDS transport works or fails. Cleanup
errors were empty, original inventory preserved, storage unchanged and zero
containers running. Preserve that report and the first archive.

Corrected only the foreign-path metadata test to treat PermissionError as
inaccessible. A visible foreign path still fails; assigned-socket errors remain
fatal in positive probes. No directory permissions, runtime settings or service
policy were broadened. New regressions execute the embedded client to prove both
denied-path recovery and strict own-connect failure. All 165 tests pass on Linux;
164 pass plus one Linux-only skip on Windows. Fresh revision-2 transfer bundle
is prepared, not destination-run. No direct cloud access occurred.

## 7 November — native socket connect denied; restrictive umask reproduced and corrected

Second native transport report native-transport-55ca9397c4f54c85 failed at the
assigned socket connect with EACCES, zero checks passed. Original inventory was
preserved, cleanup errors empty, storage unchanged and no containers left running.
The earlier foreign-path fix exposed the real connection failure; preserve both
failed reports/archives. Actual destination inode modes were not captured.

Code inspection found umask 077 filters mkdir(mode=0711) to root-only 0700.
Two Linux regressions reproduced that in both fixture and production listener
before the correction. Both now create new directories privately, then explicitly
chmod their team directory to 0711. Parent 0700 and UID1000 socket 0600 remain.
Workspace entry checks exact team-directory mode. No existing/deployed directory
is chmodded, no daemon/runtime configuration is changed, and production access
remains disabled. The native bundle includes the new frozen control helper hash.

A separate local Linux test ran a real UID1000 child connecting through a passed
directory FD: 0700 denied, explicit 0711 succeeded; private parent/socket modes
retained. All 167 offline tests pass on Linux; 164 pass with three Linux-only
skips on Windows. Failed-positive probes now also log guest-visible mode/owner
metadata without masking the original connect exception. Revision 3 is prepared,
not Azure-run. No direct cloud session occurred.

## 7 November — native workspace transport accepted, four checks passed

Organizer-supplied revision-3 output reports passed-transport-only with four
checks: both assigned workspaces/packaged clients reach their endpoints with
listener-bound team identity; malformed/unassigned requests are rejected and
listener recovers; ordinary application runsc cannot connect to the same host
socket; network-none/UID1000/read-only/resource/mount restrictions are retained.
Failures and cleanup errors are empty, original inventory preserved, no storage
modified, and zero containers remain running. Archive checksum matched. Private
report: /opt/silverhill-pilots/arm-workspace-20261107/reports/native-transport-3baae3f99d71186d/report.json.
Underlying report was not downloaded by local tooling; provenance is the supplied
stdout. Prior two failures stay retained.

This is production request handling with synthetic status workers only. It does
not accept production daemon dispatch/rate limits, actual service mutations, live
reset/pause recovery, common SSH, VPN, flags/gameplay, reboot or event capacity.
B13/C15 are closed within transport scope; B11/B16/B17 retain service-control
acceptance gates. No code was changed or tests rerun for this documentation record.
No direct cloud session, new resource, fixture rerun or cloud configuration change.

Next preparation must verify the native reset helper's execution identity before
real broker reset. Current team_access.reset_operation uses policy reset_image
without an explicit --user override, while the imported SecretBin/workspace images
default to UID1000. Do not assume those are root-default reset helpers. Use a
reviewed native helper image/execution contract and trusted root-owned worker
installation before the next bounded service-control test.

## 7 November — real native service-worker and clean-reset pilot prepared

Prepared native_service_controls.py for the existing two-team 256-MiB pilot.
A strict manifest freezes seven helper sources. Preflight refuses wrong host,
architecture/runtime/image/store identity, running containers, existing canonical
containers or existing /opt/silverhill, client, RPC and lock paths. Apply builds
a config-only native root-default helper from the loaded immutable app image:
no RUN/COPY/ADD, pull or new filesystem layers; 90-second fixed entrypoint
supervisor, unique image label, root default, exact layers and UID0 execution
are required. The new helper image/tag is retained and reported. The broker's
existing root-default image contract is preserved instead of relaxing it.

Temporary root-controlled code/config starts the actual production daemon and
its real subprocess workers. Both source-only workspaces and applications use
network none; fixture policy disables network guard only in that no-routing
scope. No SSH accounts, sudo access, VPN, cloud rules, daemon settings, boot
service, provider resource, VM resize or shutdown is requested.

The pilot calls actual status/start/restart/logs/stop controls, checks matching
source edits and own-account/paste persistence, stopped-app workspace availability,
then brokered source reset with observed live pause, cleared journal/unpause,
frozen source and both teams' retained data. It observes real per-team request
spacing and the 15-second mutation cooldown without editing lock timestamps.
Root subprocess workers now add -B to avoid unmanaged bytecode artifacts in
the temporary code tree; prior transport archives remain frozen unchanged.

Runner alarm eight minutes; app/workspace invocations ten minutes; reset helper
90 seconds; real worker has its existing 95-second bound. Cleanup drains the
daemon, removes identified reset writers before apps/workspaces, verifies original
inventory/storage and zero running containers, and deletes only recorded unchanged
code/config paths. Extra or altered files are preserved and reported. Reports,
storage/synthetic data and the config-only helper image remain. Individual
commands are bounded; exceptional drain/cleanup can extend beyond the run alarm.

All 177 tests pass on Linux; 174 pass and three Linux-only tests skip on Windows.
Ten new tests exercise policy/reset-image/manifest/ownership/cleanup/order/seed-
bytes/request-spacing/wrong-host boundaries. Destination execution is pending.
No native service-control, interruption-recovery, rate-rejection, real SSH/VPN,
network guard, engine or event-capacity acceptance is claimed. No cloud session
was opened by local tooling. Guide: infra/pilot/NATIVE_SERVICE_CONTROLS.md.

## 7 November — service-control attempt stopped at supervisor; exact invocation fixed

Organizer-supplied native-service-controls-0348f7fec1299eac report failed with
zero checks at root-probe start. The metadata-only image built with no added
filesystem layers, but its Python -c entrypoint forwarded an extra descriptive
label as the executable. FileNotFoundError named silverhill-reset-supervisor.
Cleanup errors were empty, originals preserved, zero containers running and
temporary configuration removed. The failure preceded source seeding and service
creation. Retain its archive/report and failed helper image
sha256:f0537a68384a24f418360710886d5bc0ed021ae509f9003a097ed7d3eb659309;
it is not an accepted reset helper. Native UID0 execution remains unverified.

Two new tests execute the actual configured supervisor invocation rather than
comparing metadata alone. Both reproduced the pre-fix failure. Removing the
extra label leaves Python -c argv[1:] beginning at the real child command.
Successful argument delivery (including spaces/literal punctuation) and child
exit-status propagation now pass with real local subprocesses. Timeout, root
contract, source-only reset, permissions, storage, worker and cleanup guards
are unchanged. All 179 tests pass on Linux; 176 pass and three Linux-only tests
skip on Windows. Fresh revision-2 archive is prepared, not Azure-run. No direct
cloud session or deletion of previous images/state was performed.

## 7 November — six native functional checks passed; controller cleanup failed

Organizer report native-service-controls-5e490b34d4634a79 passes all six checks,
including actual root-default helper execution, real controller/workers, service
start/restart/logs/stop, stopped-app workspace availability, matching source edits,
retained account/paste data and live reset pause/resume with recovered journal.
There were no operation failures. Overall status is failed-cleanup: daemon drain
timed out. Originals were preserved and zero containers remained running;
temporary code/client/socket/lock configuration was intentionally retained.
The valid config-only helper image is
sha256:ef8b7b8b6fe9000b5aa2f1182e08dc4d62a8cf65993e68ffbc18f89504f29327.
Do not relabel the combined run as passed or repeat completed service operations.

The old daemon handler raised InterruptedError and ignored subsequent SIGTERM.
Python's real selector consumes InterruptedError and returns no events, so the
serve loop continued. Both idle and active-request real Linux subprocess/signal
regressions reproduced the timeout before the fix. Daemon signals now set an
explicit stop flag, stop accepting and drain existing requests. Repeated SIGTERM
is idempotent; actual worker interruption handling remains the broker handler.
Both native local signal tests now exit cleanly and remove sockets. All 188 tests
pass on Linux; 182 pass and six Linux-only tests skip on Windows. No patched
controller code has been installed on Azure by local tooling.

Prepared recover_service_control_state.py for only the failed attempt. A contract
freezes the original v2 archive runner/helpers, exact policy and frozen source.
Recovery requires the original failed-cleanup report, owner markers, file hashes/
permissions/inodes, recognized stale sockets, no canonical controller/worker PIDs
and zero running containers. It backs up verified regular temporary files,
rechecks before removal, then deletes only captured files/empty directories.
Images, bounded source/data volumes, original stopped inventory, old reports and
backups stay intact. The client parent is retained because its creation identity
was not persisted. Changed/unknown/active state refuses cleanup. Six new recovery
tests cover contract targeting, changed/replaced-file preservation, exact PID
matching, original report/runner and real active-versus-stale Unix sockets.
Native recovery and targeted native graceful-stop acceptance remain pending.
No direct cloud session, container workload, image build or provider mutation was
performed by local tooling. Guide: infra/pilot/SERVICE_CONTROL_RECOVERY.md.

## 7 November — failure-policy audit and reset restart gate

User requested visibly failing critical behavior rather than hardcoded substitutes
or silent fallback. Reviewed reset, controller shutdown and recovery paths.
Current failed-cleanup status and changed/active-state recovery refusals remain
explicit. Documented policy in docs/FAILURE_BEHAVIOR.md. Selected legacy Docker
build backend is an explicit diagnostic setting; its failure still fails.

Found one recovery behavior to tighten: reset_operation's finally block restarted
a previously running app even if the reset helper errored or timed out. The error
already propagated, but serving potentially partial source was unnecessary.
Add reset_completed only after checked helper success, then allow restart only
if prior state was running and helper cleanup also succeeded. Error/timeout/
interruption keeps an already-stopped app stopped; the original error propagates.
No image, capability, source/data mount, runtime or cleanup ownership guard changed.

New regressions reproduced the old restart behavior for helper error and timeout.
Three new tests cover error/timeout refusal, uncertain cleanup and successful
prior-state restoration. Two older tests deliberately expected restart after
failure; their expectations/names now enforce the stricter policy. Old checkpoint
documentation is annotated rather than relabelled. All 191 tests pass on Linux;
185 pass and six Linux-only tests skip on Windows. Native reset-fault acceptance
remains pending. No cloud session or deployed-file modification occurred. The
queued recovery archive is byte-for-byte unchanged and still targets the frozen
old failed attempt; it must not be rebuilt with the new broker hashes.

## 7 November — targeted native cleanup recovery completed

Organizer-supplied recovery output reports recovered-temporary-state-only for
attempt 5e490b34d4634a79. All 25 verified temporary entries were backed up and
removed; cleanup_errors is empty. All 46 original containers remain preserved
and stopped, zero containers run, and bounded source/data volumes and images
were untouched. No controller, worker or container was started, stopped or
deleted by recovery. The empty Docker client parent and original failed report
remain; the private recovery backup checksum is recorded in public evidence.

Recorded output provenance in
infra/evidence/azure-arm-service-control-recovery-20261107-1.json and checked B23.
The original six-check pilot remains failed-cleanup historically; this separate
recovery does not prove graceful stop of the patched controller. That targeted
native check is next, without repeating completed application/reset operations.
Native reset-fault, SSH/VPN/network, gameplay and capacity gates stay open.
No direct cloud access or VM power change occurred. This checkpoint changes
only records; the prior 191 Linux passes / 185 Windows passes plus six skips
were not rerun or presented as new runtime evidence.

## 7 November — consolidate current checklist priorities

Added a current-priorities section at the top of checked_test.md: nine ordered
remaining gates, completion evidence and references to existing detailed IDs.
Keep historical results rather than treating overlapping IDs as independent
retests. Native controller stop is next; failure/reset limits, common SSH,
network/VPN, native game stack, participant game, final challenge acceptance,
capacity/recovery and release remain separate. Offline challenge/roster/rule
preparation may proceed alongside native checks. Each run must identify the gate,
bounds and cleanup result. This is a documentation change, not a new test pass
or cloud action.

## 7 November — prepare shutdown-only native controller acceptance

Prepared infra/pilot/native_control_shutdown.py for B21. It refuses wrong host/
architecture, changed helper hashes, existing canonical paths or a running/
changed original inventory. Docker commands are ps queries only. It copies
three public frozen infrastructure modules into a private root report directory
and runs real controller main/load_broker/selection/serve/handle with relocated
socket/policy paths and all participant/service access disabled. An entry marker
observes the in-flight request without replacing its behavior. Idle SIGTERM and
repeated SIGTERM while awaiting request EOF must exit zero and remove socket
roots; the request returns explicit disabled-access refusal, not synthetic success.

Each child has an independent default-terminating 8-second alarm, four CPU-seconds,
256-MiB address-space ceiling and 64-file limit. Only its own Popen child is
signalled on failure; residual runtime state is preserved and never relabelled a
pass. Driver work has a 60-second alarm; final Docker queries are separately
bounded. Reports/code snapshots remain private records rather than active config.
No game containers, images, volumes, Docker settings, VPN or cloud power changes.

Ten new tests include real local Linux/root controller processes, complete driver
reporting with Docker queries stubbed, visible broken-loop failure, independent
alarm termination without driver signals, disabled-policy and scope/refusal tests.
Full suite: 201 Linux/root passes; Windows 191 passes with 10 Linux/root skips.
Frozen package native-control-shutdown-20261107-1.tar.gz is 13288 bytes, SHA256
c574333ec51d062009fbb66460224e53b61cf6bff7ba54a2dfdff12dab897545.
Private operational artifact contains only driver plus the three public helpers.
Guide and sanitized preparation evidence recorded; B24 checked, B21 still open.
No direct Azure access occurred. Organizer execution/result is the next step.

## 7 November — native controller shutdown accepted

Organizer-supplied output for native-shutdown-dad6ecc35837 reports
passed-native-controller-shutdown. Idle SIGTERM exited zero in 1.057 seconds;
in-flight disabled-request/repeated-SIGTERM drain exited zero in 1.068 seconds.
Both removed their socket trees, exited without forced termination and had no
failures or cleanup errors. Frozen helper hashes match. All 46 original
containers remain preserved/stopped and zero containers run; no container or
service action occurred. Private VM report path is retained in sanitized evidence.

Closed B21 using infra/evidence/azure-arm-control-shutdown-20261107-1.json.
Kept the original service pilot failed-cleanup and separate successful recovery
unchanged. This establishes host-controller idle/request drain, not interrupted
real-service worker/reset recovery or SSH/VPN/gameplay. Next prepare targeted
reset-fault/interruption and request-limit acceptance. No direct Azure session,
VM power change or code mutation occurred while recording this result. The prior
201 Linux/root and 191 Windows passes plus 10 skips were not rerun for docs.

## 7 November — reset fault/request-limit preparation and explicit worker errors

Prepared infra/pilot/native_reset_faults.py and NATIVE_RESET_FAULTS.md for the
next organizer-run B17/B22 acceptance. Reuses the frozen existing pilot harness,
ARM app/workspace/root-reset images and four bounded filesystems; builds no image.
A declared diagnostic prefix before the exact frozen reset helper body appends
one bounded source comment, then injects error/wait. It never mounts application
data. Error, real attach timeout and TERM run through the production controller;
the hard-kill case directly launches an owned production worker with a private
log so inherited attach pipes cannot delay live-leftover recovery. PID command,
direct parent and start-time must match; pidfd pins signals with no PID fallback.
Record the owned attach client and require it to exit after helper recovery.

The next explicit reset must remove an identifiable leftover helper, recover
workspace pause/journal, restore source and retain stopped state; a separate
explicit start then re-logins/reads both teams' stored pastes. Neighbor source is
checked during each fault. Real 15-second mutation cooldown and one excess
same-team listener request are checked without timestamp edits or flooding.
Main work deadline 480s, controller independent alarm 420s, existing fixtures
600s, helper supervisor 90s; only pilot-owned state is removed. Unknown state or
failed cleanup stays failed. Native execution remains pending; no Azure session
or cloud/provider/VM change occurred while preparing the package.

Preparing SIGKILL coverage exposed blank failure messages from a worker that
exited without stderr. Bounded worker now supplies an explicit exit-status error
for empty failures and signal exits (even after partial output), preserving
existing error context and success. Three added tests include real local killed
workers. Fourteen native-fault preparation tests cover modified-source refusal,
mode/cleanup scope, exact worker identity, real pidfd signalling, actual local
production-listener excess rejection/recovery and live attach refusal.
Full suite: 218 Linux/root passes; Windows 204 passes plus 14 skips. The new
controller SHA256 is 7bf845cb4425aff27e833488cda9bf260ec0f8ca585b34c86aed5a0fa0b7feeb.
This message-only worker change does not alter the accepted daemon stop flag or
relabel native results. Current probe source pins follow the new revision;
accepted recovery/shutdown archives retain their original verified checksums.

Frozen native-reset-faults-20261107-1.tar.gz: 35777 bytes, SHA256
f338a6f6bfdb5822f8e1cdcf6f6be4bd806d6e2bcdc2d589a197628e31489118.
Ten exact archive members, no challenge source/solutions/credentials. Operational
private preparation.json retains member hashes. B25/B26 preparation checked;
B17 native faults stays open. Final host test and participant acceptance are not
claimed by local unit/process tests.

Additional discovered scope: record B27 separately for a killed RPC worker whose
Docker attach descendant keeps the response pipe open. The direct-owned-worker
KILL fixture deliberately avoids that pipe to verify immediate live-helper/pause
recovery; it cannot claim RPC descendant drain. The production response collector
retains its deadline, but native descendant exit/recovery acceptance is still open.
Keep this gate visible rather than treating a future B26 pass as complete coverage.

## 7 November — native reset faults and request limits accepted

Organizer-supplied output for native-reset-faults-2ba949e489dde453 reports
passed-native-reset-faults-and-cooldown. All six checks/four fault cases passed:
real mutation cooldown, one excess same-team request with listener recovery,
helper error, real attach timeout, TERM worker cleanup and direct-owned-worker
KILL live-leftover/pause recovery. Every failed app stayed stopped; explicit
reset/start restored source and both teams' login/paste data. The hard-kill case
observed live leftovers and verified the recorded attach client exited.

Failures/cleanup_errors are empty, original inventory is preserved, zero
containers run and temporary configuration is removed. Preflight confirmed 46
stopped originals. Bounded pilot storage and existing reset image retained;
image_builds=0. No SSH/VPN/network guard/game or event-scale acceptance is implied.
Parsed the supplied JSON and validated six checks, four modes and cleanup fields;
recorded provenance/private report path in
infra/evidence/azure-arm-reset-faults-20261107-1.json. Closed scoped B17/B11/A13,
updated B22/B26 and current priorities. Original failed-cleanup history unchanged.

B27 remains next: an RPC worker killed while an attach descendant retains its
response pipe is distinct from the passed directly owned-worker KILL case. The
RPC signal-exit message branch is still native-unverified; do not infer it from
this pass or rerun the completed package. Actual common SSH follows this gate.
No direct Azure session, cloud power/provider change or code edit occurred in
recording this result. The prior 218 Linux/root and 204 Windows passes plus 14
skips remain preparation evidence; no redundant test run for documentation.

## 7 November — RPC inherited-pipe fix and single-case B27 package

Reproduced B27 locally before fixing: killed/zero-exit workers with a surviving
stdout-holding descendant delayed the response 4.058/4.053 seconds in the bounded
fixture. Both prompt-response regressions failed. Collector now uses Linux
waitid WNOWAIT to observe exit without releasing child identity, drains bounded
buffered output, explicitly fails an inherited pipe, stops only its owned process
group before reaping, and refuses unavailable wait support/non-default SIGCHLD or
lost ownership. No poll()/wait() releases the leader before group signals. Existing
95-second operation / ten-second TERM grace remain. Normal 7000-byte output,
output bounds, signal/no-output context and unrelated processes are preserved.
Eight collector cases and three native-package guards added; full suite 229 passes
on local Linux/root. Windows: 210 passes and 19 Linux/root-specific skips.

Prepared native_rpc_pipe.py with a frozen reusable fault harness and B27-only
entry mode. Uses existing images/store, declares one bounded partial-source
fault, kills the exact controller-owned RPC worker via pidfd, requires explicit
status -9/inherited-pipe error within five seconds and attach-client exit, then
verifies stopped app/live helper/pause. Next explicit reset/start restores source,
both teams' stored data and pause state. Existing ownership cleanup restores
original inventory/zero running containers. No image build or network/provider
change; records VM CPU/RAM/root availability for later capacity planning.

Frozen native-rpc-pipe-20261107-1.tar.gz is 38757 bytes, SHA256
cf6357319f516e55d63366028d000286c868bbc81afdfe64a419f45ed503603b.
Controller SHA256 4ba9815bde6f9c6e4b0ae7749f7592a12dceef5d3ca29495e3d9769902aa8ce4.
Old accepted archives remain unchanged. Source probe pins/reusable harness follow
the new candidate; native acceptance remains B27, not inferred from local tests.
No direct Azure or Docker workload was executed by local tooling.

Organizer now reports 90 registered teams / 206 people and SecretBin as the only
finished challenge for today's deployment. Record full-roster planning, not an
assumed smaller offline turnout. B29 tracks raising the current distributed
80-team code limit; this is distinct from actual capacity/resource approval.
Today's immediate target is the full SecretBin participant flow after B27/common
SSH/VPN/game wiring. No claim that a two-team pilot is a 90-team event release.

## 7 November — native RPC-parent inherited-pipe acceptance passed

Organizer-supplied native-rpc-pipe-d4f23ca7e93fc193 output reports
passed-native-rpc-pipe-recovery, both checks passed. Worker SIGKILL produced
explicit status -9/pipe error in 0.059 seconds, owned attach exited, app stayed
stopped and live helper/workspace pause were observed. Next explicit reset/start
recovered helper/pause/source and both teams' data. Failures/cleanup_errors empty;
original inventory preserved, zero running containers and temporary config removed.
Preflight confirmed 46 stopped originals. No image built or prior fault suite repeated.

Closed B27 and moved priority to common SSH. Native hardware: 2 logical CPUs,
7916 MiB RAM, root available 9449226240 bytes. This is pilot capacity evidence,
not proof for 90 teams. Duplicate shell paste included adjacent )( and unmatched
closing ); syntax errors occurred around the successful test. Do not rerun.
The SSH connection then closed; no VM power-state claim is made. Recorded actual
report/provenance in infra/evidence/azure-arm-rpc-pipe-20261107-1.json. No direct
Azure session or code change occurred while recording this supplied result.

## 7 November � common SSH pilot prepared locally

Prepared frozen native-common-ssh-20261107-1.tar.gz (42393 bytes; SHA256
6b23868491e829ad9e6f85d154879ab46db91eb0c722914197ff73d196981e38).
Dedicated loopback SSH listener with independent 300-second deadline, fresh
key-only accounts/group, empty root-owned homes, forced gate and scoped sudo.
Four checks cover real default common terminal, authentication/command/forward
refusal, own-source edit with stopped-app workspace access, and source reset
retaining both teams data. Original reset bytes, no diagnostic fault prefix.
Owned identity/file guards remove temporary keys/accounts/rule and preserve
unknown changes. Direct broker disables helper bytecode to keep exact cleanup.

242 Linux/root tests pass; Windows 218 pass and 24 platform skips. Local Linux
has no sshd, so actual SSH acceptance remains pending on native VM. Single-line
launcher avoids duplicate multi-line paste; guide documents exact bounds and
expected report. Old archives retained unchanged; no Azure access performed.

## 7 November � 90-registration tooling and local Docker recovery

Raised team validation from 80 to 99 across roster, check-in packages/downloads,
broker, startup, bounded storage, common workspace and network endpoints.
Maximum paired volumes 396 and service destinations 198 support 99 teams with
two services; no change to runtime, network isolation or allocation reserves.
Five new end-to-end preparation cases cover 90 teams/206 synthetic devices,
99-team/two-service boundaries, team100 refusal, final submission source identity,
206 distinct VPN profiles and a real token-gated download of team090's archive.
540 reserved check-in slots are not reported as 206 active device assignments.
Full suite: 247 Linux/root passes; Windows 223 pass plus 24 platform skips.

Keep the installed two-team storage helper pin frozen. Candidate bundle storage
has one separate exact pin; no fallback or alternate-version acceptance. The
historical storage bootstrap explicitly refuses the newer helper. Existing
common-SSH archive v1 and all accepted archives remain byte-identical; they
retain their reviewed two-team versions, not a native 99-team certification.
Even minimum 64+64 MiB per team requires 11520 MiB for 90 single-service teams,
more than the measured 9449226240 free bytes before host reserve or game images.
Capacity checks reject it. No allocation or provider upgrade performed.

Local Docker Desktop 4.54.0 startup failed on stale Windows temporary sockets.
Moved only inspected socket directories to unique retained backups, without
resetting VHDX/images/volumes. Engine29.1.2 and a network-none UID1000/read-only
limited container passed. Normal Desktop restart reproduced the vendor fault.
A guarded local startup helper verifies an unresponsive engine/current socket
crash before process recovery, preserves unknown state, rotates only allowlisted
temporary endpoint directories and probes the engine with a bounded wait.
Actual helper startup and already-healthy no-op passed; 21 recovered containers,
36 images and three volumes preserved. Desktop Safe Start shortcut supplied;
normal vendor restart is still affected. No Azure/AWS access or cloud spend.

## 7 November � final roster and six-challenge planning correction

Organizer clarified 104 current teams / 233 people, planning for 110 teams while
registration closes. Final event has five to six challenges; SecretBin is only
the one finished today, not the final challenge count. Alumni confirms planned
64 GB final-day upgrade; vCPU count and disk size/type still need confirmation.
Do not infer capacity from current 2-CPU/8-GB two-team pilot.

Expanded input-only team IDs to 1..250, retaining IPv4 octet and three-digit
account identities. Standalone team regexes now allow three canonical digits
with explicit 250 ceiling; 251 refused. Service manifests and network endpoints
allow one through six services; seventh refused. At most 1500 endpoints and
3000 source/data volumes are representable, but explicit allocation budget and
absolute 160 GiB per-host provision cap remain unchanged. Old archives unchanged;
installed pilot storage pin remains separate from the new single candidate pin.

249 Linux/root tests pass; Windows 225 pass plus 24 skips. Synthetic 110-team/233-
device planning, three-digit workspace/SSH/VPN/submission identity and real
team110 token download pass. Six-service startup plan contains 660 applications,
110 source-only workspaces and 1320 bounded volumes. No event containers started.
Default source/data allocation alone 126720 MiB (123.75 GiB); a 128-GiB disk fails
the enforced reserve arithmetic. Memory limit sums are not usage measurements.

Documented possible AWS game/control/checker/database plus Azure team/SSH/VPN
placement. It is not deployed; requires encrypted private link, route isolation,
correct submission identity, latency/recovery checks and transfer-budget review.
Moving control services alone does not split Azure challenge load. A separate
team-host placement can do that but requires additional approved hardware and
routing validation. No Azure/AWS access, resource resize or spend performed.

## 7 November - native common SSH acceptance passed

Organizer supplied passed-native-common-ssh report0e2cecc08956b816, four checks,
empty failures/cleanup errors. Both actual key-authenticated default terminals
entered own UID1000 common source workspace; wrong-team key, host/injection/team
override/SFTP and forwarding requests rejected. Own edit, app stop/start with
workspace retained, and exact source reset preserving both teams data passed.
Temporary accounts/keys/sudo rule/listener/config removed; 46 stopped originals
preserved, zero running containers and bounded storage retained. No image built.
Closed only two-team loopback native SSH scope; final routed access/device/game
and six-service fleet acceptance remain open. Do not rerun passed package.

Direct automated key login was refused; no direct apply occurred. Organizer
executed via existing password login. Subsequent connection reset followed the
complete report; organizer enabled Cloudflare One, but cause is not verified.
No VM power-state inference. Record output provenance rather than claiming a
downloaded/authenticated private report.

## 8 November - ARM64 game artifact assembly and export

Repacked accepted FAUST 4d14451 public runtime, verifying 125 tracked files against
Git blobs; preserved existing public schema and frontend assets, no new schema
generated. Nineteen runtime dependencies keep existing versions; all 20 wheels
(including FAUST) hash locked. Python 3.13.17 / Django 5.2.18, PostgreSQL 17.11,
Nginx 1.30.6, sudo 1.9.16p2-3+deb13u2. Official ARM manifests pinned.

Default builder explicitly failed on ARM execution. A separate pinned official
BuildKit worker supplied build-time emulation with a one-CPU/1536-MiB cap; selected
default builder and global binfmt registration unchanged. Assembly then exposed
Windows-built wheel scripts with CRLF/0666 modes; Linux-built source-identical
FAUST wheel corrected packaging. No fallback to a different app/dependency.
Corrected image passed pip consistency, four command entrypoints, sudo, binary
password/database/image modules, schema/assets and executable checker checks.
Retain both failed logs and unused first candidate privately.

Config-only ARM reset image has no added filesystem layers/implicit volumes,
root default and a 90-second supervisor. Native execution remains open. Four-role
archive game-platform-arm64-20261108-1.tar is 278343168 bytes, SHA256
3df512080f9c6d8a51f1abd17fd548110c3f203b94c8f47c4314c7dc43845e58.
Archive configs/platform/layers verified; metadata records manifest/config IDs
for classic/containerd import differences. Target must freeze actual loaded IDs.
Temporary local builder/container/cache volume removed; 21 original containers
and states, original images and three volumes preserved. No cloud deployment or spend.
Native game stack, real flags/checkers/scoring and participant network remain
separate gates. Existing frozen native pilot archives/images untouched.

## 8 November - guarded ARM image import prepared

Prepared a four-role import-only stage with exact archive/metadata/helper hashes,
native ARM host checks, fresh tag/stage requirements and verified backing-disk
reserve. All 34 unique layers decompressed and diff-ID verified locally, totaling
828445184 bytes. Imports preserve original container states, image content and
named tags; freeze actual native image identities after profile verification.
Driver has a 240-second deadline, load client 180 seconds. Failure retains images
and report for review; no automatic retry/prune. No containers or network start.
Nine new guards tested: full suite 258 Linux/root passes; Windows 233 passes and
25 platform skips. Actual export/local profiles and launcher syntax validated.
User-run native report remains pending. B35 records preparation; B36 acceptance.

## 8 November - native import and private game wiring accepted

Organizer-run four-image import passed with exact native config-ID lock, archive
SHA256 3df512080f9c6d8a51f1abd17fd548110c3f203b94c8f47c4314c7dc43845e58,
all 46 stopped originals preserved and zero running containers. B36 records the
pasted terminal evidence, not a directly downloaded private report.

Prepared native_game_stack.py and frozen two-team wiring packages. Local
amd64/runc adapter passed six real engine/checker/submission/scoreboard/flag-ID/
patch-history checks and cleanup. Earlier host HTTP on an internal bridge and
Windows input encoding failures retained; fixture now queries actual participant
Nginx entirely on its private network and uses explicit UTF-8 subprocess I/O.
Fourteen added boundary tests; full suite 272 Linux/root passes, Windows 246
passes and 26 skips. No dependency changes to accepted game images.

Native revision 1 refused before fixtures: Ubuntu Docker 29.1.3 had no Compose
plugin. Revision 2 bundles official Compose 2.40.3 ARM64 after official checksum
and ELF verification, selected through a per-fixture root-owned CLI configuration.
No system package, daemon restart, global plugin configuration or legacy fallback.
Official x86 sibling passed plugin/version/daemon-read/config validation locally.

Organizer-run revision 2 report940fabe22fea passed all six checks, including new
native reset-supervisor execution, both actual SecretBin checker results, an OK
diagnostic engine-flag submission, capture/public leaderboard, completed-round
flag-ID feed and later legitimate/history checks after patch/restart. Empty
failures/cleanup errors; original containers/images preserved; zero running
containers. Two temporary internal bridges, no published ports, 896 MiB combined
RAM-volume ceiling, eight-minute main deadline and independent ten-minute cleanup.
Reports/code and verified tool retained privately; no shared-VM shutdown/reboot.

Four memory observations 38.05-40.57 MiB/128 MiB and 41-42 PID slots are samples,
not peaks or fleet measurements. Durable deployment storage, abrupt watchdog
recovery, production routed network/limits, real participant solve and final
110-team/six-challenge load acceptance remain open. Do not rerun passed pilots.
Source transfer for laptop editors remains W08, not implemented or enabled.


## 8 November - optional source transfer candidate and native failure

Added an opt-in transfer gate/root broker and copy-only standalone SFTP workspace
derivative. Preserve the accepted common SSH/core bytes and their frozen pilots.
Five actual local amd64/runc protocol checks passed; preparation suite: 284 Linux/
root passes, 255 Windows passes plus 29 platform skips. Native SFTP revision 1
failed before its first checkpoint with Connection closed. Its earlier vendor
query/common-shell step completed; actual protocol startup remains unverified.
Organizer supplied empty cleanup errors, original inventory/images preserved,
zero running containers and removed temporary accounts/keys/rule/configuration.
A later tail of the ERROR-level SSH log returned no text; no root cause claimed.

Prepared a separate bounded network-none startup diagnostic using the imported
image, without team storage, SSH accounts or listener changes. It sends a binary
SFTP INIT with stdin held open until the reply, captures stderr and removes only
its own labelled container. Local amd64/runc execution passed with original
container states preserved; native diagnostic remains pending. No Azure accessed
and no AWS resources started. See infra/pilot/NATIVE_WORKSPACE_TRANSFER.md.

Transfer processes share the workspace cap, but host SSH/sudo/broker/attach
processes are outside it. Actual transfer peaks and combined per-team shell plus
transfer admission remain pending; current candidate has two separate transfer
slots. No production transfer enablement or event capacity acceptance.


## 8 November - native SFTP startup isolated successfully

Organizer supplied sftp-startup-825754a7c03d26b2: native UID1000 server query and
real binary SFTP INIT returned a valid version reply under runsc-workspace.
No stderr/failures/cleanup errors; 46 originals preserved, zero running containers.
This rules out basic native protocol startup as the failure observed in the
full SSH pilot; it does not establish authenticated transfer acceptance.

Prepared a small image-reusing SSH handoff diagnostic with root-private broker
stderr/function/exception logs, verbose dedicated-listener/client logs, two
source-only workspaces and download-only requests. No app starts, source/data
writes, public ports, image imports or cloud settings change. Main deadline
120 seconds; existing guarded cleanup/lifetime limits retained. Two actual
Linux logging tests passed. Native handoff test pending; no Azure accessed.


## 8 November - focused SFTP handoff failed with clean removal

Organizer supplied native-sftp-handoff-71eec36a5c0c736d: SFTP exited 255 before
any passed checkpoint. The listener log records accepted team key authentication
and the configured forced-command entry for both the shell and transfer
connections. The broker diagnostic tail is empty. This does not identify the
root cause; full saved sftp-team1.stderr is the next read-only evidence needed.
No new pilot run or permission/runtime change is justified yet.

Cleanup errors empty; temporary SSH accounts/keys/rule/configuration removed;
46 original stopped containers and image inventory preserved; zero running
containers. No application starts or source/data writes. Native SFTP startup
remains passed in isolation; authenticated transfer acceptance remains open.


## 8 November - client tail confirms immediate handoff exit

Organizer supplied the focused SFTP client's final 100 stderr lines: key
authentication and subsystem request accepted, remote exit status 1, no remote
error text. Root broker diagnostic log remains empty; root cause unconfirmed.
OpenSSH 9.6 source shows subsystem stderr is discarded via ignore_fderr; a local
SSH reproduction observed the same behavior. Do not infer no error occurred.

The corrected disposable local fixture passed exact gate/sudo dispatch and real
SFTP download through a synthetic broker, not the real storage/runtime broker.
Initial fixture failures from Windows-rendered paths and absent system-Python
path were retained privately; no native result was relabelled. Local fixtures
removed, original states preserved; no new images committed or host packages
installed. No Azure access or AWS startup. Read native sudo audit next; do not
change production permissions or runtime based on these incomplete diagnostics.


## 8 November - OpenSSH trailing-space dispatch mismatch corrected locally

Supplied sudo audit contains ordinary workspace invocations but no transfer
helper invocation/denial in the failed-test windows. Source inspection found
OpenSSH 9.6 formats no-argument subsystem commands with a trailing ASCII space;
10.0 omits it. The exact-only gate rejected the older spelling before sudo.
A real local authenticated SSH/SFTP test emulated this formatted command through
a synthetic broker: old gate exit255/Connection closed, corrected exact-form
gate downloaded exact synthetic bytes. All local fixtures removed; originals
preserved. This is not native real-broker acceptance.

Accept only the existing commands and one explicit trailing-space spelling; no
generic trimming, argument acceptance, permission/runtime fallback or host SFTP.
Prepared native full-transfer revision2, 51,924 bytes, SHA256
fa0bad407a9651488d3ca06478e920f7ed4d4d5c0224222d880add792db3d52a.
Explicit exact-image reuse avoids another import/archive upload; strict image
identity/platform/layers/user/no-volumes guards apply. Keep revision1 frozen.
New client-result records and ordinary exec probes make errors visible; third
SFTP denial is checked separately from an ordinary exec's admission message,
because subsystem stderr is discarded. No native run performed by the agent.

Final correction verification: 287 Linux/root tests pass; Windows focused gate tests pass (six executed, three Linux-only skips). Actual local padded-command old/fixed SSH/SFTP comparison passed with synthetic broker; native revision 2 remains pending.


## 8 November - native source transfer accepted in the two-team loopback pilot

Organizer supplied complete report native-workspace-sftp-938c1d6f16aa872c:
passed-native-workspace-sftp, all seven checkpoints, empty failures/cleanup
errors and native_source_transfer_tested true. Authenticated source download/
upload/rename, modern SCP, protected paths/wrong keys/commands/forwarding, two
aggregate transfer slots with third refusal/recovery, own-only edit retention,
stopped-app source access and source reset retaining both teams data passed.
Gate SHA256 ad104aafdaee3757d2bca822c1a24e868f70f6dd93ffbf85501fb3391acec555
matches local reviewed source. No image imported or built. Original 46 stopped
containers/images and bounded storage preserved, zero running containers and
temporary accounts/keys/rule/configuration removed. The supplied report, not a
directly downloaded private file, is the evidence. No native run was performed
by the agent and no AWS resource was started.

W08 is closed within that native two-team scope. W09 separately retains active-
transfer/reset overlap; W10 retains combined shell/transfer admission and measured
peak guest/host connection overhead. Do not repeat accepted tests without a
relevant change. Next master gate is final private VPN/network access, followed
by real participant flag/submission/leaderboard/patch rehearsal. No native final
network, external participant, fleet or permanent production deployment claimed.


## 8 November - native network prerequisites and bounded trial prepared

Organizer-run preflight revision1 stopped after resolved multicall dispatch lost
iptables argv[0]. No settings/containers changed. Revision2 preserves named
command aliases, records resolved targets separately, and passed native checks.
Actual Docker ServerVersion is 27.5.1; earlier 29.1.3 was CLI output. Native ARM
runsc, nft-compatible iptables and first DOCKER-USER rule verified; 46 stopped
originals preserved, no named namespaces or proposed range collisions. Available
memory 7,676,973,056 bytes; Docker backing disk free 7,960,174,592 bytes. Module
br_netfilter absent; all six old bridges' call flags zero. Not packet/VPN proof.

Added explicit participant scoreboard/submission destinations shared by gateway
and guard configuration, allowed only from exact translated team identities.
Applications keep the challenge-only chain; unknown roles, metadata/host/team
addresses, wrong ports and changed installed mappings are refused. Defaults
without optional control endpoints retain legacy rules. Native packet behavior
and final participant-only proxy/container mapping remain pending.

Prepared native-network-trial-20261108-1, 24,656 bytes, SHA256
b36a7237038d672d8fd34e1f8ad31739509025f61b262edf3a5bb78c0974831d.
Five synthetic bounded native listeners (640MiB total ceilings), two post-VPN
identity namespaces, live positive controls, app-versus-participant allow/deny,
source spoof restriction and missing-rule broker refusal. Temporary module and
owned bridge hooks only; four-minute main/six-minute systemd cleanup; exact
original filter/module/container/image checks. No public VPN, cloud rules,
reboot, host shutdown, source/data volumes or image import. Approval pending.

Participant generator gains explicit --source-transfer with --common-workspace,
for newly generated local-editor/SFTP/SCP instructions only. Eight package tests
pass, including no generation on incompatible entry. A real executable symlink
regression verifies the preflight correction. Full Linux/root suite: 304 pass.
No native packet test or direct Azure session was performed by the agent.


## 8 November - native network rule-order failure and recovery preparation

Trial-4b2e0fd95915 is failed-cleanup, not network acceptance. Three setup/positive
control checks passed. Native iptables serializes source before interface; exact
comparison generated interface first. Both verification and cleanup rejected it.
Follow-up shows zero running containers, all original bridge/global flags zero
and retained owned rules/bridge/module. Watchdog report absent at inspection;
original container IDs/images require saved baseline comparison during recovery.

Guard now renders source first, retains strict rule/order/hook checks and names
the failing tool/chain. Ten new tests replay native IPv4/IPv6 listings, reproduce
old failure, accept the correction and refuse weakened/missing/foreign state.
All 314 Linux/root tests passed in 34.074 seconds; focused Windows tests pass.
No actual local Docker packet run and no direct Azure access by the agent.

Prepared exact empty-network recovery verifies root/frozen source ownership,
recorded bridge ID/labels/IPAM/rules, inactive processes, absent namespace/veths,
46 stopped originals, images and unchanged old flags. It saves private snapshots
and original report, retires only the original timer, removes only owned chains
and empty bridge, unloads the previously absent module and compares all saved
baselines. No container actions, image changes, public rules or VM power actions.
Native recovery remains pending, and must pass before a fresh packet trial.

Recovery native-network-recovery-20261108-1: 8,498 bytes, archive SHA256
e88fa8e26a90d44af83b1fe1de50a58ac7cbfe57f3a0f0c7d0d4b15a071958df.
Fresh trial native-network-trial-20261108-2: 25,079 bytes, archive SHA256
4e4867a3796b86e7a072937551850aefd8aa5dc006b6142402b69995fa8276bb.
No old frozen delivery is overwritten; neither new package is native-accepted.


## 8 November - native network cleanup recovery accepted

Organizer supplied complete recovered-owned-network-only report with no failures:
trial-4b2e0fd95915/recovery-a73a9030e617/report.json. Exact empty network/rules,
inactive processes, saved originals and old flags passed preflight. Cleanup timer
retired; owned rules/bridge removed; exact original filter/module state restored.
All 46 original stopped containers and original images preserved; zero running.
No containers started/stopped/deleted, images/public access/host power unchanged.
Original failed report retained; packet_test_passed and vpn_tested remain false.
N20 recovery closed; N19 corrected private packet acceptance still open.
Revision2 frozen package verified against reviewed sources before handoff; same
four-minute main/six-minute cleanup and five capped fixtures, no public ports.


## 8 November - nine native network checks passed; encrypted trial prepared

Organizer report /opt/silverhill-pilots/arm-network-20261108/trial-df048f8343c8/report.json
is passed-native-network-trial, nine checks, empty failures/cleanup errors.
Declared opponent paths work; live host/backend/API/unlisted/control/UDP targets
are denied from apps; simulated participant identities reach declared control
roles; non-root source/raw-socket spoofing fails; actual broker refuses missing
rules. Original filter/module state and container/image inventories restored;
zero running containers. Metadata TCP did not connect; no HTTP was requested.
N19 closes only controlled native packets, not encrypted/external participants.

Read-only WireGuard inspection: tools v1.0.20210914; installed loadable module
for kernel6.11.0-1018-azure, inactive; no UDP51820 listener. Prepared and explicitly
approved native-wireguard-trial-20261108-1, 22,580 bytes, archive SHA256
d5036490e91be9838326328f15e6782be0c3e039e3b671784aa745bdbffa3c04.
Four private namespaces, two ephemeral exact-/32 peers, three fixed UID1000
listeners with 96MiB address-space caps. Actual production layout/filter renderer
plus one documented private-underlay UDP exception, because socket birthplace
differs from production. Six checkpoint groups: live positives; team NAT and
private SSH-port routing; forbidden paths; key-bound spoof rejection; exact
handshakes; live revocation. No actual SSH/platform/gateway lifecycle acceptance.

Three-minute main/four-minute independent cleanup. Only owned PID/namespace/key
state and newly loaded planned dependencies may be retired; busy/foreign state
refuses. No container actions, public UDP, Azure cloud rule or VM power changes.
All 327 local Linux/root tests passed in33.452s; 13 new prep cases include real
local non-root listener/probe and PID retirement. Local WSL lacks WG/iptables,
so no local encrypted packet success is claimed. Native result pending.


## 8 November - encrypted positive-control failure reproduced and corrected

Organizer report crypto-9f899074304f: failed at generic Encrypted positive control
failed, zero checks, empty cleanup errors. All original containers/images/filter/
bridge/planned-module state restored, zero running containers, keys retired.
Read-only svc/gw/c2 listener stderr files empty. No manual recovery needed.

Privately extracted seven official Ubuntu packages (654kB downloaded) in local
WSL, without installing/upgrading packages. Disposable mount/network contexts
with private /run reproduced the original driver: c1 reaches seven live witnesses
but c2 laptop 10.79.2.1:4444 times out; c2 handshake/transfer counters stay zero.
The server has not learned the silent roaming peer endpoint. Corrected sequence
first makes both exact-key peers reach own service with expected source, then
tests all positive controls. Six real local encrypted groups pass, including
team NAT, forbidden destinations, wrong-key source spoofing, exact handshakes and
live revocation. Local harness substitutes inventory/module activation and does
not exercise native main/watchdog/Azure lifecycle. Private helpers retire owned
processes/namespaces/keys. Kernel6.6.87.2 WSL differs from Azure6.11 ARM.

Added target/socket-specific failures and a four-second, credential-free snapshot
of peer handshake/transfer counters and routes before cleanup; keys hashed, no
private WG dump/showconf. Original failure remains authoritative if diagnostics
fail. Three regressions cover sequencing, explicit errors and secret-free reads.
All 330 Linux/root tests passed in33.135s; 16 focused tests, Windows4/Linux0skips.

Frozen native-wireguard-trial-20261108-2: 23,479 bytes; archive SHA256
4a9a0350bf68fcbb507b74fd2d86bb2e43bcb9a95c97913c16ca4f5ffa5d1c94.
Driver SHA256 fea6b6e5a4054f39bcc4b940dbb1725c2c75d6c9026d610b4587ecb91e88c5e1.
No permission widening or deadline/resource changes. Native revision2 pending;
old archive/report/preparation evidence retained. No direct Azure action by agent.


## 8 November - six native encrypted groups accepted

Organizer report /opt/silverhill-pilots/arm-network-20261108/crypto-684260c113f0/report.json
is passed-native-private-wireguard: six checks, empty failures/cleanup errors,
two authenticated peers. Both peers initiate before live positives; distinct
team NAT and private SSH-port source work; backend/unlisted/other-device paths
blocked; wrong-key source spoof rejected; kernel handshakes match exact keys;
live revocation blocks only selected peer. Production rule renderer exercised.

Original containers/images preserved, zero running, exact original filter/bridge
and planned kernel module state restored, keys retired. No public ports, host
routes, containers, source/data mounts, actual SSH/platform, IPv6 or traffic
limits exercised; production gateway lifecycle and persistent revocation false.
N21 closes only native isolated encrypted scope. N22 combines actual gateway
lifecycle/transport, relay/common SSH/SFTP and participant platform next.
No direct Azure session or provider changes performed by the agent.


8 November 2026 - Gateway lifecycle preparation (not native acceptance)
Use explicit private transport placement for a real Gateway.start/stop check.
Record namespace inode and host-veth ifindex; refuse changed ownership. Default
host-born public transport remains explicit and unchanged. Local kernel tunnels,
real relay bytes and observed gateway/interface retirement pass. A bounded wait
requires actual kernel retirement; it never treats an inspection error as success.
The native package uses a disposable mount/network context under one 180-second
systemd service, group termination and ExecStopPost key/module cleanup. It starts
no containers and opens no public ports. Native execution still needs separate
Azure approval. N22 stays open; SSH/SFTP/game and external-device integration are
not established by this component. All 349 Linux/root tests pass.
See infra/pilot/NATIVE_GATEWAY_LIFECYCLE.md and checked_test.md N22a.


8 November - native gateway lifecycle accepted (N22a)
Organizer-approved lifecycle-80f007a2f948 passed all three real gateway/private
transport/relay/shutdown checks. Failures and cleanup errors are empty; original
inventory, host network state and planned kernel modules restored; keys retired.
No actual SSH/platform or Docker guard exercised by this component. N22 remains
open for the combined encrypted SSH/SFTP/checker/submission/scoreboard path.
Evidence: infra/evidence/azure-arm-gateway-lifecycle-20261108-1.json.


8 November - combined participant rehearsal prepared, native execution pending
The new two-peer private composition joins actual gateway, source-only common
SSH/SFTP workspaces, installed silverhill control-client RPC, matching bounded
SecretBin sources/data and real controller/checker/submission/public scoreboard.
It tests an organizer diagnostic engine flag, not an intended participant solve.
All 362 local Linux/root tests pass; actual private input composition/pins match.
Eight-minute worker maximum; independent systemd group stop and ExecStopPost
cleanup have separate three-minute bounds. No image downloads/builds or public
ports/cloud rules/VM power changes. Preserve all 46 originals and existing team
filesystems. Source edits are preserved on failure; never silently reset them.
Azure execution and combined cleanup remain unverified and require new approval.
Current package: native-participant-stack-20261108-3, 124366 bytes.
See infra/pilot/NATIVE_PARTICIPANT_STACK.md and checked_test.md N22.


8 November - combined revision3 stopped before service launch
Preflight passed; the parent state validator rejected the game helper's actual
ID/name/state inventory because it incorrectly expected ID/state. Reproduced with
the actual producer; no service launch call occurred. The native terminal path
stopped before fixture creation, accounts, networking or module activation.
Prepared root-private files remain; post-failure inventory is not independently
read and this is not a cleanup/game pass. Original failed archive retained.
Revision4 requires the exact three-column contract and unique original IDs/names;
reject old/active/duplicate shapes and keep all ownership checks. It records
pre-worker validation failures explicitly. All 365 Linux/root tests pass.
Same already approved test scope, images, policies and deadlines; no renewed
approval needed for the corrected retry. Native retry remains pending.
See infra/evidence/azure-arm-participant-stack-20261108-3.json and
infra/pilot/NATIVE_PARTICIPANT_STACK.md.


8 November - combined revision4 account-helper file limit failure
Native preflight passed; useradd died with SIGXFSZ under the unit's inherited
2 MiB RLIMIT_FSIZE. Exact native target file was not traced. Native report has
empty cleanup errors: originals/images preserved, zero running, network restored,
keys retired and temporary access removed. Keep the failed run and archive.
Revision5 explicitly uses unlimited FSIZE for trusted host orchestration and
checks the inherited limits before mutations. A small process-wide output cap
must not constrain host account-management database/log writes. Host diagnostic
files no longer have the 2 MiB ceiling; all guest CPU/memory/PID/disk and Docker
log-rotation limits, worker lifetime, stop/cleanup grace and images stay unchanged.
Real Linux synthetic UID-indexed sparse writes reproduce SIGXFSZ under the old
cap and succeed without it; no host account or log files touched. All 367 local
Linux/root tests pass. Same approved rehearsal scope; native retry pending.
See infra/evidence/azure-arm-participant-stack-20261108-4.json and
infra/pilot/NATIVE_PARTICIPANT_STACK.md.


9 November - combined revision5 partial result and revision6 retry
The organizer-pasted native result passed four groups: encrypted SSH/SFTP,
source edit/stop/start, real checker flags and diagnostic capture/scoreboard/feed.
Patched-app restart then refused changed network guard hook priority. Cleanup
passed, originals/images and networking restored, zero running containers,
keys retired and temporary access removed. This is not complete acceptance.
Later backend-bridge creation after guard installation is a plausible cause;
exact native table/parent/actor was not captured. Create/verify both internal
bridges first and let Compose attach only; keep strict hooks and refuse drift.
Add per-phase verification and private bounded hook snapshots before cleanup.
Revision6 explicitly backs up/restores only the failed run's two known source
edits; verify old frozen driver/result/cleanup and exact per-team bytes, refuse
unknown edits/files/links, run source helpers at UID1000 and never mount data.
Backups are flushed before modification. No silent reset or guard repair.
All 375 local Linux/root tests pass; actual isolated-kernel hook ordering and
UID1000 temp-file restoration components pass within stated limits. The kernel
test substitutes topology/preflight and has no Docker daemon. Native revision6
is pending; retain N22 open. Same approval, deadlines, images, guest limits and
public access. See infra/pilot/NATIVE_PARTICIPANT_STACK.md and revision5 evidence.


9 November - combined native revision6 acceptance
Organizer-pasted complete report participant-6644634cf68d passes all seven
groups: known-source backup/recovery, encrypted common SSH/SFTP and wrong-key
rejection, own-source edit/stop/start, actual controller/checker flags,
diagnostic accepted capture/scoreboard/feed, defensive patch/history and both
source resets retaining data/bounded storage. Six strict guard checkpoints pass.
Empty failures and cleanup errors; original 46 containers/images preserved,
zero running containers, networking restored, keys retired and access removed.
Mark N22 complete for private two-peer/one-challenge scope only. The change to
create both bridges before guard installation works in this composition; the
previous drift actor/chain was not captured and remains unproven.
External participant connectivity/intended solve, traffic/connection budgets,
durable revocation/storage/recovery and final event capacity remain open.
Resource lines are samples, not peaks. No Azure operations were made to record
this result. See infra/evidence/azure-arm-participant-stack-20261108-6.json.


9 November - manual laptop rehearsal prepared after native integration pass
User approved temporary UDP 51820 on the existing VM restricted to the current
laptop public IPv4. User operates the Azure rule and terminal; no direct cloud
operation was made in preparation. Prepare a timed Team1/SecretBin workspace
with synthetic Team2, real paused game until explicit begin, fresh pinned SSH
and per-device VPN material, local-editor transfers and a submission-only client.
No solve, reference-patch application, diagnostic signing or automatic capture.
One 20-minute practice window after readiness; 25-minute overall systemd worker,
three-minute stop/cleanup grace, existing guest limits. Manual source edits/data
are retained; no silent resets. Same scoped independent cleanup checks original
46 stopped containers/images/network and keys; changed state refuses deletion.
Own host UDP rules allow the selected IPv4 /32 and deny IPv6 to the VPN port.
Cloud NSG rule removal remains explicitly manual. Participant credentials stay
private; only Team1 material is exported. Historical accepted archives untouched.
All 382 Linux/root tests pass; isolated kernel UDP ingress and packaged Windows
key-permission/submission TCP components pass. Eleven-role input composition and
shell syntax pass. New mode and external laptop use remain unrun and unchecked.
See docs/LAPTOP_WALKTHROUGH.md, infra/pilot/NATIVE_LAPTOP_SESSION.md and N23.

Final manual-package validation: 383 Linux/root tests and eight focused Windows
tests pass. The packaged Windows key ACL helper and TCP submission replies were
executed on synthetic local fixtures. Close the VPN transport before removing
its single-IP host restriction; uncertain gateway ownership retains restrictions.
Final archive and acceptance limits are in the laptop preparation evidence.


9 November - manual revision1 web failure, clean end and revision2 correction
The actual laptop completed a WireGuard handshake and reached the participant
web endpoint, but homepage returned HTTP 500. Native web log directly reports
its old 540-second supervisor timeout. Exact generated configuration also has
540-second database/proxy and other service caps. Database expiry causing the
earlier 500 is plausible but unproven; no original application traceback exists.
The worker missed the web failure and reported an ordinary ended session; this
is a failed rehearsal, not a pass. Game/scoring never began. Organizer finish
and cleanup passed: originals/images/network preserved/restored, zero running,
keys/access retired, old laptop tunnel inactive. Source/data retained.
Revision2 strictly rewrites only the nine expected finite fixture deadlines to
1500 seconds at the actual pre-systemd launch boundary. Unknown wrappers refuse;
CPU/memory/PID/disk/image policies and 20-minute/25-minute outer bounds unchanged.
Check real homepage/scoreboard HTML plus JSON before readiness and periodically;
assert running/healthy trusted platform roles while allowing team application
downtime to remain a game outcome. Fail visibly and clean up, never auto-restart
or serve a substitute success page. Log Django request errors with DEBUG off and
retain bounded private diagnostics. All 388 local Linux/root and 13 focused
Windows tests pass. No new Azure changes, image build or corrected native pass.
See infra/evidence/azure-arm-laptop-session-20261109-1.json and N23 retry guide.


## 9 November 2026 - External basic flow and local archive

Native laptop session revision2 ended by session timer. Actual Windows VPN/common SSH/source download/start/health/scoreboard were observed; game reached tick11 with zero captures. Recorded result: infra/evidence/azure-arm-laptop-session-20261109-2.json. Retain false participant/full-device acceptance fields and scope manual observations separately. Cleanup: no errors, zero running containers, originals/images/network restored, keys/access retired. Cloud UDP rule removal confirmed by organizer; final client tunnel deactivation confirmation pending. Local archive moved 20 reviewed entries (39 files / 44717572 bytes), every checksum verified, protected dependencies/current code unchanged. Manifest remains private; no Docker or Azure changes.


9 November 2026 - Server staging organization: organizer inventory shows zero running containers and no reported mounts into SilverHill staging. Prepared exact-hash archive for 11 superseded upload entries only; current uploads, extracted setup, reports, images and bounded storage retained. Before moving, verify actual 46 originals, mounts, process/service references and file hashes; afterward verify inventory and retained files. Twelve local Linux filesystem/refusal checks pass with temporary files and simulated inspection. Native archive execution pending; no direct Azure access or server changes by preparation. See MA03 and server-staging-archive-preparation-20261109.json.


10 November 2026 - Server archive attempt refused before moves: generic 128 MiB snapshot bound also covered retained 265.4 MiB platform image archive. Organizer confirms archive directory absent. Preserve failure; revision2 keeps exact 11-entry move plan and candidate size bound, allows only known retained platform archive at frozen 278343168 bytes/SHA-256, verifies it before/after, and names offending paths. Unknown/changed large files still refuse. Seventeen local Linux checks pass, including a full temporary-file move with large retained image; native retry pending. No direct Azure access. See MA03 and server-staging-archive-retry-preparation-20261110.json.


10 November 2026 - Server staging archive completed with separate verification. Revision2 moved all 11 reviewed entries and verified all per-file hashes plus retained staging/setup/reports, then its raw full-inspect comparison stopped. Native follow-up: 11/11 moved, sources absent/destinations present, 46 containers/zero running; repeated inspect differs only in Mounts order and matches after sorting Mounts. IDs/names/states and image tags/IDs match saved laptop baseline. Raw pre-move full inspect was not persisted; retain failed manifest status planned and failed attempt. Separate evidence server-staging-archive-20261110.json closes scoped file organization, not arbitrary full configuration equality. No rerun/delete/Docker/cloud/storage/power operations required; current packages, setup, reports and storage retained.


10 November 2026 - Local Docker recovery and private authoring: normal CLI launch repeated stale dockerInference endpoint failure; reviewed existing Safe Start helper recovered engine, healthy no-op passed, 21 saved container identities/36 earlier images/3 volumes preserved. Pre-build identities also retained after own bounded probes and image builds. Private challenge build wrapper now calls safe start. Additional private challenge draft has service/checker/protocol/patch/proof/images/author bundle; 20 Linux localhost checks pass, Windows baseline 15 pass/1 POSIX skip plus four focused checks, actual amd64 runc smoke passed. ARM64 executable ELF inspected, native ARM64/gVisor/scored integration pending. No cloud operations; no public challenge sources or solutions.


10 November 2026 - Added infra/rehearsal_prepare.py (offline validated source/checker/storage/timing input bundle; access disabled) and optional infra/participant_theme.py + participant_ui assets. Existing default generation/native pilots preserved. New theme exact-routes public JSON; non-root proxy uses two workers; no external frontend dependencies. Validation: 55 relevant Python tests executed (54 pass, 1 skip), 3 JS groups, 9 actual local Nginx checkpoints and browser search/narrow-layout/visible-503 checks. Own fixture removed and original local Docker identities preserved. Prepared 768 MiB storage allocation and 4080-second deadline are plans, not installed native resources or accepted capacity. See docs/NEXT_REHEARSAL_PREPARATION.md and sanitized infra/evidence/local-rehearsal-preparation-20261110.json.


10 November 2026 - Terminal UI integration: independent home/scoreboard/guide HTML assets, shared local CSS/JS, /guide/ exact proxy route, board-only polling and existing FAUST data contract. Native laptop preparation opts into hashed theme assets via a restricted participant_ui/ bundle prefix; copied public assets normalized to directories 0755/files 0644 without relaxing private originals. Validation: Windows 75 pass/6 skips, Linux permission/theme 4 pass, JS 4 groups, Nginx 10 checkpoints, actual local engine round/two-team feed plus browser guide/search/stale-state checks. All owned fixtures removed. Private native-laptop-terminal-20261110-2 (50 members, 153025 bytes) prepared, not native-executed. See docs/TERMINAL_PARTICIPANT_UI.md.


10 November 2026 - Scoreboard correction: exact participant proxy route passes upstream HTML through with a single Nginx sub_filter stylesheet link; no body/JS injection. Exact original public static dependencies and same-origin icon fonts allowed; broad static/admin/config routes blocked. Custom scoreboard HTML/render/poll logic removed. 39 focused Python tests (34 pass/5 skips), 2 JS groups, 12 real Nginx checkpoints and a real local FAUST two-team checker round pass. HTML equality and original local Docker identities verified after cleanup. New private native-laptop-terminal-20261110-4: 50 members, 151433 bytes, archive SHA256 90deef7558d05dc9877ce973d5643eb084ff5d7eb56706320a96e2a7af4f610a; no native/cloud execution.


10 November 2026 - Added rehearsal_stack.py offline combined builder, rehearsal_host.py host/module snapshot helpers, and native_multi_service.py operator-run private adapter. Native scope: exact loaded images/Compose tool, 46 stopped originals, fresh 768 MiB bounded disks, two private encrypted peers, loopback SSH/SFTP, brokered per-service operations and history checks; transient systemd RuntimeMaxSec/ExecStopPost plus independent unit stop timer; no cloud/public/power/Docker-restart operations. First native execution pending approval. Explicit local runc/RAM fixture passes actual two-service FAUST rounds and source-restart/history/isolation; FAUST alphabetical feed ordering verified. Focused Windows 83 pass/5 skips; new Linux 9 pass including mocked scheduling/real POSIX journal. Private revision2 frozen; approved theme bytes match prior accepted design package. See docs/MULTI_SERVICE_REHEARSAL.md and sanitized infra/evidence/local-two-service-stack-20261110.json.

10 November 2026 - Final native revision3 adds trusted-parent and inode checks for newly created files; conflicting existing files are preserved and uncertain creation stays an error. New Linux 10-test suite passes; combined Windows set is 83 pass/6 platform skips. Private revision3 supersedes unexecuted revisions1/2; no native/cloud run.

10 November 2026 - Native revision3 failed before worker creation because IPAM.Config was None for a no-subnet network. Added explicit docker_subnets parser and regression covering built-in host/null, dual-stack subnets, collisions and malformed/missing metadata on ordinary drivers. Windows suite 9 pass/2 POSIX skips, Linux 11 pass, real local Docker 14 networks/12 subnets parsed. Fresh private revision4 is 84406 bytes/50 members; actual native retry pending. No direct cloud access or resource-scope increase.


10 November 2026 - Added install_modes for declared checker0755 paths; other files remain0644, private stage0700 and env0600. Linux reproduces permission denial with old0644 and both actual frozen checkers reach CLI after correction. Explicit --reuse-from builder descriptor freezes old project/lock/storage-plan; native read-only validation requires clean prior report, original inventories, exact store plan and UUID/mount/volume identity plus no consumers. Reuse calls no provision/format/reseed and source helper mounts RO. Failure diagnostics capture bounded status/role/log tails privately before cleanup; original error preserved. Windows focused20 tests:15 pass/5 skips; Linux20 pass. Frozen private native revision5 prepared, not executed;0 new MiB,768 retained, same900/130/130/1080-second limits. See docs/MULTI_SERVICE_REHEARSAL.md and infra/evidence/native-multi-checker-exec-20261110.json.


10 November 2026 - Organiser supplied final native revision5 report: passed-native-private-multi-service, seven checkpoints, all four team/service targets status 0 in ticks 0/1, no cleanup errors, original inventory/network preserved and keys retired. Exact retained 768 MiB store reused, 0 MiB additional allocation. Close only MULTI05/MULTI09 scoped private acceptance. Current host not independently re-audited. External participant solve/capture/leaderboard/patch, final challenges, verified hardware/full-load capacity, sizing and event deployment/operations remain open; READY01-READY05 summarize the release gates. No cloud access or infrastructure changes performed for this record update.


Preparation-day priority - User has one focused preparation day before graded work. Consolidated remaining release work into docs/EVENT_RELEASE_CHECKLIST.md (R01-R09), linked from checked_test.md. Preserve accepted native baseline and theme; prioritize confirmed inputs, event manifest, final challenges, participant distribution, containment, real player flow, final-host capacity/soak, recovery and release. No new feature/redesign/cloud-split work without a measured blocker. Hardware and missing challenge deliveries remain explicit dependencies; no new Azure access authorized by this documentation update.


Timeline clarification: event 14 November 12-5 pm; scaling and final hardware acceptance planned 13 November. Next 2-3 hours target offline event deployment/manifest, participant/operator handoff and focused validation with accepted services; not a promise to close final-host load, five-hour soak or missing challenge gates. docs/EVENT_TIMELINE.md tracks T01-T21; T01 records confirmed inputs and explicit unknowns in EVENT_SPECIFICATION.md. R01-R09 remain acceptance criteria. No cloud access, spending or destructive cleanup performed.


Event preparation increment: new offline event_prepare.py reuses existing guarded workspaces/storage generator for 50/104-team candidates with two real private services. Explicit five-hour timezone-aware schedule, fixed workspace deadline, declared disk budget and frozen checker/source manifest; no Docker/cloud/credential operations. Seven new tests: Windows6 pass/1 skip, Linux7 pass. Old Windows rehearsal suite15 pass/5 skips. Actual roster/device counts and tick/grace values are unconfirmed; candidates clearly labelled draft. T02 remains partial until persistent platform/database and native lifecycle are integrated and accepted. See docs/EVENT_INPUT_BUILDER.md.


Event platform increment: event_stack.py assembles actual platform/checkers and unchanged approved participant theme, external persistent volume contracts, fixed schedule and fresh-only initializer. Real local two-team event platform passes UI/checker/history and both reference patch source/restart flows, with database-service scoring-history retention. Explicit runc/RAM adapter; no native persistence/reboot/load claim. Three separate private author patch tests pass intended-flaw blocking/legitimate history. Nine event Linux tests pass; Windows8 pass/1 skip. Final private50/104-team candidates frozen separately; no Azure access or allocation. Native bounded platform provisioning, guarded lifecycle and independent event-stop timer remain open. No extra startup chores or scoring changes introduced.


Native lifecycle increment: event_install.py, event_runtime.py and separate platform_storage.py implemented; no cloud calls. Explicit provision/initialize/start/status/stop, guard/storage verification, bundle binding, fixed persistent stop timer and non-destructive stop. Linux21 tests pass; Windows20 pass/1 skip; isolated root installer/CLI exercised. Repeated DB ownership test caught Docker populate chown; nocopy plus child PGDATA now retains filesystem root UID1000, with real local patch/checker/history/DB restart passing and cleanup preserving originals. Supplied current Azure snapshot2 CPUs/7916 MiB RAM/7309 available/6.0G disk free/no running containers or UDP51820. Do not allocate8-GiB platform default there; proposed512+64-MiB trial requires verified retained team storage and fresh scoped approval. Actual native mounts/systemd/access integration and participant play remain open.


10 November 2026 - Prepared private native event lifecycle trial revision4. It reuses accepted teams3/4 store (768 MiB) and explicitly budgets576 MiB new persistent platform disk (512 DB +64 static); no Azure allocation/access performed. Frozen fixture clone, exact helper-version checks, source/store identities, actual isolated production runtime, six-minute fixed platform timer and independent15-minute worker cap with bounded cleanup. Local26 Linux tests pass; Windows25 pass/one POSIX skip. Exact package root installer, checksum verification, checker modes and isolated CLI pass;45 Python files compile. Both Compose configurations parse with an explicitly bound validation deadline; missing deadline refuses. P01 prepared; P02 native mounts/timer/history/cleanup require approval/execution. R02/EVT07 and external participant/capacity/reboot gates remain open. See native-event-lifecycle-preparation-20261110.json.


10 November 2026 - Organizer authorizes backup of46 old stopped containers to D: and verified removal before the native trial. Supplied audit:20 original image IDs,15.5 MiB writable layers,372 MiB overlapping-parent CTFd data;60 Docker images total11.59 GB. Prepared backup-only SSH streaming helper with local password prompt/known-host verification, private root journal, stopped-container snapshots, source inspections, mounted-data coverage and sender/receiver/image-layer integrity checks. Local11 Linux tests pass (Windows10 plus1 skip); real local save/load/recreate/proof-file recovery passes without starting restored container. Preserve failed local format tests and explicit source/export ID mapping. No VM backup or deletion performed by agent; actual restore acceptance precedes deletion. Current native trial must be rebound to a verified post-removal baseline, not bypassed. See docs/LEGACY_CONTAINER_BACKUP.md.


10 November 2026 - First real old-container backup failed decoding initial inventory at byte196608; local session remains empty and client had not invoked snapshots. Reproduced an early-SSH-exit-status truncation bug, corrected stdout handling to read actual EOF and drain stderr, added private malformed-output retention and explicit inventory-only checked resume of the existing journal. Resume refuses snapshots/pending work/streams or a different state. Windows15 tests pass/one Linux skip, Linux14 pass/two optional Paramiko skips; two actual loopback SSH early-status metadata/stream tests pass on Windows. Updated D: helper; no remote recovery/deletion executed. Preserve failed session and require actual backup and restore checks before removing originals.


10 November 2026 - Actual old-container backup integrity verified locally on D:. Both sender hashes/byte counts match (images1999359950 bytes, data159246600). All66 raw config hashes equal source IDs; filesystem layer and data-root/gzip checks pass. Five Docker inspections expand empty/false defaults; accepted only with exact source-config hash proof, with nondefault changes/ambiguous IDs still refusing. Private receipt and SHA256SUMS written; no retransmission or VM deletion. Actual46-container engine restoration remains pending. Safe Start recovered the stopped local Docker engine; no old applications started or actual backup images imported yet. User questioned disk sizing: current64+128 MiB/team/service is physically preallocated, not measured usage;256 GiB remains conservative planning, not mandatory. Record measured quota minimisation before any live change. No VM quota/resize changes.
