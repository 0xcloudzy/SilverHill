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

## Smaller storage profile and fresh session — 11 November 2026

Use explicit version 2 journaled team storage for new preparations: 2 MiB source
and 4 MiB data per service, with 1024-byte blocks, 1024 inodes and a verified
1 MiB journal. Existing version 1 stores remain readable and are not converted.
Ten teams/six services reserve 360 MiB plus 576 MiB shared platform: 936 MiB.
This replaces the new-allocation 8+8 profile after local source and 180-round
per-service data workload/recovery checks. Final-roster/five-hour pressure is
still open; full-disk HTTP reads can fail and recover after space is released.

The organizer requested another 60-minute disposable run. Fresh package
self-rehearsal-60-20261111-10 is running from 11 November 23:15:53 IST to
12 November 00:15:53 IST; all 60 apps were started before scoring. Actual laptop
VPN/SSH and protocol README download passed. Start apps during unscored preparation,
connect fresh participant credentials, then explicitly start the hour. Retain resource,
individual filesystem and final-score reports before automatic scoped deletion.
Keep the independent public website and retained friends data unchanged.
See docs/REHEARSAL_2_4_MIB_11_NOVEMBER.md for the current commands and scope.

## Public website and smaller rehearsal storage — 11 November 2026

Keep the public website independent from game containers and rehearsal cleanup,
running until the organizer stops it. Hide rankings before the official event,
publish native scores during play and retain an immutable final board afterward.
Remove scoreboard navigation/login and the homepage footer guide link. The
official event must be linked explicitly; rehearsal dates are rejected.

Use 8 MiB source + 8 MiB data with 1024 inodes as the next measured rehearsal
candidate. Preserve old stores and frozen packages. Local filesystem pressure
checks passed, but native combined-workload and final-event capacity acceptance
remain required. Diagnose participant timeouts through code/config and a bounded
zero-byte connection check; do not execute or author an attack for this review.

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

# SilverHill decision log

**Participant accountability report, 5 November:** a two-page IT report was
prepared locally, including a proposed individual acknowledgement linked to
existing registration and assigned VPN identities. It has not been sent or
approved. A shared team SSH key does not establish individual attribution;
personal credentials remain an option if that level of evidence is required.
Any indemnity, cost-recovery or liability allocation requires authorized
institutional review; no automatic transfer of college liability is claimed.
No new collection workflow, logging deployment or credentials were created.

**IT network risk review, 5 November:** IT raised denial-of-service and billing
responsibility concerns. Earlier isolation/resource pilots are not complete
flood protection or final Azure acceptance. Per-team traffic limits and campus
controls remain pending. Tor was suggested for discussion; it has not been
selected or deployed and does not establish DoS immunity or remove liability.
Agree campus restrictions, provider activity scope, billing ownership and
incident authority before event release. See the
[IT risk assessment](docs/IT_NETWORK_RISK_ASSESSMENT.md).

**Participant workspace direction, 5 November:** provide one restricted common
SSH workspace for each team's challenge sources, retaining isolated application
containers and controlled service startup. Current service-specific SSH does not
yet implement this. Proposed initially stopped services and a common unscored
setup period (suggested ten minutes) need final rules confirmation. SLA uses
periodic checks; manual startup does not prevent ties. Tie-break policy remains
open. The requested complete rehearsal includes real engine flags, opponent
capture, accepted submission, leaderboard update and a valid defensive patch.
Bring these details up during implementation and rehearsal planning. See the
[workspace plan](docs/PARTICIPANT_WORKSPACE_PLAN.md).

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

Last updated: 3 November 2026 (IST).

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

**Earlier network decision:** add a dedicated bridge guard before new team
services start, retaining intended challenge TCP and host checking while dropping
other service-origin destinations. Generated policies require verified rules and
local-only DNS upstream; exact network/rule/hook drift refuses access/startup.
Corrected live run passed 19 checkpoints in 15.14 seconds, no cleanup errors;
original filter/module state restored, ten originals preserved, EC2 Stopped
independently verified. Local suite: 73 passing tests. First attempt refused the
missing bridge-filtering module before rule changes and remains failed.
Host module/per-bridge boot preparation is explicit; do not silently rewrite
global settings. Final routes/devices, guarded actual reboot and dynamic DNS
remain open. [Evidence and scope](infra/evidence/network-isolation-20261102-analysis.md).

**Earlier reset-recovery checkpoint:** reset-failure recovery now uses identifiable helpers,
verified removal before app restart and recovery on the next locked operation
after a hard-killed broker. Actual unsafe-container refusals, failed-helper,
locking and SIGTERM/SIGKILL checks passed within attempt 2's 18 checkpoints;
that report remains failed at a timeout-text assertion. Focused attempt 3 passed
12 checkpoints including measured timeout cleanup and normal reset afterward.
All cleanups report no errors, ten originals preserved. Live framed/checksummed
report capture and same-connection final poweroff worked. Local suite: 64 tests.
See [fault analysis](infra/evidence/access-faults-20261102-analysis.md).
EC2 Stopped independently verified after every attempt, including the final tail.
Real-service/final-scale, broader isolation and recovery remain open.
Deployment uses Compose per host; no Kubernetes/EKS
cluster is planned. Real challenges, final isolation/storage/networking and the
full event rehearsal remain pending. Ask before further resource-heavy sessions,
new paid resources, runtime extensions or billing changes. Routine bounded work
is now delegated as recorded in the latest operating-scope entry below.

**Overnight pause, requested 2 November:** continue tomorrow. AWS console showed `silverhill-dev` stopped at the pause check; do not start it for cleanup. Local 80-team/variable-device/container-access preparation is saved and its 13 offline tests passed. The proposed up-to-20-minute gVisor/SSH pilot has NOT been approved or executed. Request approval before that resource-consuming step; retain the disk, source and private backups.

**Resumed, 2 November:** organizer wants progress explanations and will operate AWS/run the guided commands themselves. operator has not started compute or installed anything remotely. A source-only manual three-team pilot runner and guide are prepared locally; 15 offline tests pass. A future guided run schedules shutdown first and uses bounded RAM storage, a loopback-only test SSH listener, and the official signed gVisor package. Runtime/repository installation remains after the disposable test; test accounts/keys/containers are cleaned up. Live execution and its result remain pending. See `infra/pilot/MANUAL_PILOT.md`.

**First live access pilot, 2 November (supersedes pending status above):** organizer started the existing instance and ran the guided test with a 15-minute shutdown timer. Supplied console output reports seven successful checkpoints: gVisor registration, three containers, real SSH/UID 1000 access, rejected management requests, source/data writes, restart retention and rate limiting. Overall status is **failed**: team 2's reset helper exited 2. The runner retained only the final 500 characters of SSH stderr, so the underlying cause is unknown. Cleanup reported no errors and all ten originally running containers remained running. gVisor `release-20261026.0` stays installed. Preserve the report and stop the instance; shutdown confirmation is pending. Fix error reporting locally before considering a separately approved retry. No runtime extension or repeat test is authorized.

This is the current decision record. Read [tech.md](tech.md) for components, files, operations and validation. The older architecture handoff (private historical notes) describes the October college-server prototype; its hosting status has been superseded.

The first access-pilot report has now been downloaded to `infra/evidence/access-pilot-report.json` and inspected locally: failed, seven checkpoints passed, zero reported cleanup errors, original containers preserved. Organizer screenshots subsequently confirm the report transfer and `silverhill-dev` **Stopped**, about 14:46 IST on 2 November. Error-reporting regression coverage brings the offline suite to 16 passing tests; the reset failure itself is unresolved. Keep the instance stopped until a separately approved test is ready.

## How to maintain this record

**Reset recovery decision, 2 November:** create the stopped, named helper before
starting its source writer; stop the app before starting the helper. Remove only
the verified helper ID and confirm absence before app restart. Unknown ownership,
daemon failure or uncertain cleanup refuses recovery. Handle SIGTERM through
cleanup; retain SIGKILL leftovers for the next locked restart/reset. Keep global
serialization, per-target cooldown and helper gVisor/PID/memory limits. A failed
reset can leave partial source; retrying successfully restores the starter while
data remains unmounted. Boot during an interrupted reset is not yet exercised.
Do not change runtime registration or weaken restrictions just to test absence.
The earlier reboot transfer limitation below is historical; S18 now passes live
on the subsequent fault runs. Preserve all failed raw reports and their scope.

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

**Disk-backed SSH completed, 2 November:** [report](infra/evidence/disk-access-20261102-1-report.json)
passes 19 checks and all six resets in 72.72 seconds with real bounded disk and
required broker verification. PTY access, direct/remote TCP rejection, changed
image refusal, missing-mount refusal and reattachment recovery passed. No errors;
ten original containers preserved; report copied and EC2 Stopped verified directly.
No runtime/package/Docker reconfiguration, new paid resource or public ingress.
S14 closes within the neutral loopback fixture; actual reboot and full event
integration remain open. Local suite now passes 43 tests. The organizer confirms
the author guide has been forwarded; actual challenge deliveries remain pending.

**Author-facing compatibility contract, 2 November:** organizer requested a file
to forward to challenge authors before further infrastructure work. Added
`challenges/CHALLENGE_AUTHOR_GUIDE.md` and a nine-page PDF with target connections,
current one-container/one-port model, application UID 1000, separate editable source
and persistent data, gVisor/limits, fair repair/checker requirements, pinned FAUST
API, release packaging and measured-resource/acceptance handoff. Exact ports and
multi-host/public routing still need registration; diagnostic rules are not a
general service-port policy. No actual challenge was authored or deployed. Keep
author solutions/checkers private and participant starter material separate.
The PDF and examples were validated locally; AWS stayed stopped.

**Autonomous disk pilot completed, 2 November:** organizer explicitly asked the
operator to start the server too. Existing authenticated browser access worked;
no new credentials or access grants were created. Started the existing instance,
verified its known SSH host key, scheduled ten-minute poweroff, ran the prepared
five-minute-bounded disk test, copied the report and requested immediate shutdown.
AWS console independently confirmed Stopped. [Report](infra/evidence/storage-pilot-20261102-1-report.json):
eight checks passed in 14.07 seconds, no operation/cleanup errors, ten originals
preserved. Source/data survived restart/reset/remount; block/inode limits held
without blocking neighboring teams. S08–S13 pass; S14/S15/F05 remain open.
No packages, Docker restart, new paid resource or ingress change. Next work is
storage-aware SSH integration and actual reboot/boot ordering; prepare locally
with compute stopped and retain the bounded-budget operating agreement.


**Delegated routine work and storage preparation, 2 November:** organizer asks the
operator to handle implementation/tests/docs/GitHub, asking only for significant
AWS spending or expanding scope, and explain completed work afterward. No new
account credentials are requested. AWS CLI has no configured login; after local
preparation the organizer will start the existing instance and provide its new
public IP. Existing SSH credentials can then be used for bounded testing and shutdown.

Prepared `infra/storage.py`: separate fully allocated ext4 source/data images,
finite block/inode bounds, host-space reserve, no overwrite/reformat on retry,
root-owned journal and real mount/image/UUID/Docker verification. New workspace
policies require storage verification before access; app automatic restart is
intentionally disabled until boot recovery is implemented and tested. Defaults
64-MiB source/128-MiB data/4,096 inodes are provisional. This loop-filesystem backend
needs live and scale evaluation; it is not final event storage approval.

Thirty-nine local tests pass. A five-minute / ten-minute shutdown pilot is prepared
for three neutral teams using 384 MiB on the existing disk, no new cloud resources,
installs, Docker restart or ingress. Live disk/remount checks and actual host reboot
remain unchecked. See `infra/STORAGE.md`, `infra/pilot/STORAGE_PILOT.md` and the
walkthrough `docs/operator_walkthrough.md`. No AWS work occurred in preparation.


**Corrected validation completed, 2 November:**
[report](infra/evidence/reset-validation-20261102-1-report.json) records all six
resets across three teams/two cycles passing, starter restored, edits removed,
data retained and logs accessible. All 13 checkpoints passed; no operation/cleanup
errors, ten original containers preserved. Organizer saved the report and confirms
Stopped. A08/A09/A16 are closed within this scope; prior failures remain history.
Next: bounded durable storage and remaining isolation/access gates. No new AWS
session, runtime extension or repeat is authorized by the completed approval.


**AWS envelope refreshed, 2 November:** public AWS Sydney Linux rates confirm
m7i-flex.large USD 0.1197/hour and m7i.xlarge USD 0.252/hour. Proposed four-host
illustration totals USD 0.8757/hour compute, or 0.8957 with four public IPv4
addresses. Twenty fleet-hours + twenty small development-host hours + USD 10
ancillary allowance + USD 10 contingency total USD 40.408 before actual credits/
tax treatment. This is within nominal USD 120, conditional on remaining credit,
eligibility and real-service sizing. Do not interpret it as measured capacity or
spend authorization. Full 12-day continuous fleet exceeds USD 120. See
`docs/aws_budget.md`; no account/cloud changes were made.

**Event date and operator capacity, 2 November:** organizer confirms event on
14 November 2026 and no teammate available to operate Kubernetes. Retain Compose
for the event based on the remaining 12-day preparation/rehearsal window, not an
assertion that Kubernetes adds no value. Kubernetes supplies centralized scheduling
and workload replacement; current fixed placement does not provide those features.
Managed EKS adds cluster-hour fees; self-managed Kubernetes still consumes resources
and operator time. Comparison is in `docs/orchestration_comparison.md`. No cloud
or cluster change approved or performed by this discussion.

**Orchestration clarification, 2 November:** use Docker Compose per host with
fixed team/service placement and existing organizer tools. No Kubernetes/EKS or
Swarm rollout. Compose provides local container lifecycle, not automatic cross-host
failover; final routing, storage limits and host recovery must be implemented and
tested explicitly. Reconsider orchestration only for a demonstrated requirement
and an approved operational/resource budget.

**Corrected-broker validation approved, 2 November:** organizer agreed to one
three-team/two-reset-cycle verification using the existing instance, with a
three-minute command limit and ten-minute shutdown timer. Organizer operates
AWS/commands; no new instance, runtime install or Docker restart. Actual result
pending; no retries/extensions authorized by this approval.

**Startup comparison result and local correction, 2 November:** downloaded report
records one 32-slot failure with `pids.events max 20`, followed by two 64-slot
successes (one reaching 34 slots), then a 32-slot success. This confirms pressure
at the old ceiling during a failure, not deterministic failure at 32 or proof all
earlier EOFs share a cause. Preserve the automated mixed-result finding. Corrected
the trusted reset helper's local PID ceiling to 64; other isolation/resource
settings stay unchanged. Twenty-two offline tests pass. Ten original containers
were preserved, no cleanup errors, organizer confirms Stopped. Fresh three-team/
two-cycle access validation is prepared; another AWS run needs approval.

**Startup comparison approved, 2 November:** organizer agreed to the prepared
four-case 32/64 PID experiment on the existing instance: three-minute test command,
ten-minute shutdown timer, manual organizer execution and shutdown afterward.
No packages, Docker reconfiguration or production-limit changes. Results pending;
approval does not authorize retries or timer extensions.

**Second live reset diagnostic, 2 November:** organizer ran the fresh fixture and
saved `infra/evidence/reset-diagnostic-20261102-1-report.json`. Seven prerequisite
checkpoints passed; all three resets failed in cycle 1. Team 1 helper exited 2;
teams 2/3 failed during gVisor StartRoot with EOF (Docker exit 125). No second cycle
was attempted. Apps were running afterward; no cleanup errors; ten originals
preserved. Organizer issued shutdown and confirmed Stopped. Missing `/var/empty`
and deprecated `--time` warnings also appear; neither establishes the reset cause.
A 32-PID helper ceiling versus 64 for working app containers is a hypothesis only.
Prepared a separate four-case startup comparison with retained helper state/logs,
fixed memory/CPU and no production changes. Twenty-one offline checks pass.
Another AWS run needs explicit approval; no further cloud activity performed.

**Guided follow-up agreed, 2 November:** after the checklist update, organizer said
to proceed. Prepared a fresh reset diagnostic: three teams, at most two reset
cycles, six-minute test command, 15-minute shutdown timer on the same instance.
It requires the installed runtime and makes no package/Docker reconfiguration.
Full bounded error capture and per-team outcomes are ready; 19 offline tests pass.
Organizer still operates AWS and runs commands. No repeat remote execution yet;
keep the original failure/report and do not treat diagnostics as a reset fix.

Maintain [checked_test.md](checked_test.md), requested by the organizer, as the
living test checklist. Update results/evidence after each run; distinguish local
checks, historical failures and live readiness gates. Current next work is durable
storage and remaining isolation/access tests; AWS remains stopped.

When a new decision is made, record its status, reason, tradeoffs and what would make us reconsider it. Update an existing entry when refining the same choice. Preserve superseded choices as history instead of silently rewriting them as though they never happened. Update tech.md in the same work session when files, components, commands or validation change. Never copy passwords, private keys, flag secrets or live flag values into either document.

Status meanings: **adopted** = current direction; **verified** = supported by supplied execution output or inspection; **proposed** = not yet implemented or accepted as final; **pending** = unresolved. A successful prototype is not event-capacity evidence.

## D01 — Event scope and budget: adopted

- SilverHill is an in-person, five-hour attack–defence CTF. Latest organizer registration update, 2 November: about **70 teams and 144 people**, with variable team sizes including solo teams and larger groups. This supersedes the original 40–50 teams of four assumption. Team count drives separate service copies/checker work; registered device count drives VPN enrollment.
- Event date is **14 November 2026**, confirmed by the organizer on 2 November.
  The organizer will operate infrastructure alone. Venue connectivity, final
  service count and remaining participant access details still need confirmation.
- The user reports college reimbursement up to ₹5,000 and intends to handle payment. Minimise cash expenditure and use eligible AWS credits first. ₹5,000 is a ceiling, not a target or an AWS-enforced account limit.
- Earlier ₹15,000 infrastructure approval drafts and 72-hour hosting estimates were superseded by a ₹5,000 proposal based on limited runtime, credits and contingency. Do not confuse an older event proposal's overall budget with this infrastructure budget.

## D02 — AWS replaces college hosting: adopted and deployed for development

The college has prohibited use of its servers for the event. The previous college server is therefore excluded from development and production dependencies. DigitalOcean remains an earlier evaluated alternative, not an active provider.

AWS was chosen because an account and promotional credit offer are available, and Linux/Docker/PostgreSQL permit a portable deployment. A local backup was found, so migration did not require further college-server access.

**Limit:** the AWS development instance is not the final event topology. Payment activation, approved quotas, regional availability and measured workload capacity are separate questions.

## D03 — FAUST Gameserver: adopted, small-scale flow verified

Use FAUST CTF Gameserver at revision `4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39`, packaged as `ad-faust-demo:4d14451`.

Reason: it provides the controller, checker framework, source-network-based submissions, team models and scoreboards, and we demonstrated integration. ForcAD was an earlier candidate; its college checkout and virtual environment were removed during the original switch. No current ForcAD deployment is part of SilverHill.

Reconsider only for a concrete unmet requirement or demonstrated failure. Avoid changing engines merely because a different README appears attractive.

## D04 — Containers and exported images: adopted

Run Docker on the AWS Ubuntu server. The organizer's Windows laptop supplies SSH, browser access and local files; it does not need a Docker daemon for the current workflow.

Restore exported images instead of resolving dependencies and rebuilding unnecessarily. One image is reused for web, game components and the toy services. This simplifies the demo but does not define the final challenge image strategy.

The source revision is pinned; upstream image tags and an unpinned rebuild can change. Preserve image IDs and freeze dependency/image versions before the event.

## D05 — One small AWS development host first: adopted and verified

Current instance: `silverhill-dev`, Ubuntu Server 24.04 LTS x86-64, `m7i-flex.large` (2 vCPUs / 8 GiB), Sydney `ap-southeast-2`, 30 GiB gp3 root disk. Docker Engine 29.9.2 and Compose 5.6.1 were installed according to supplied output.

Reason: sufficient for the observed three-team prototype, low hourly cost, and within the last observed five-vCPU Standard On-Demand quota. No conclusion about 50-team performance follows from this.

M7i-flex has a baseline/burst performance model. Do not treat its allocated vCPUs as proof of sustained event throughput.

## D06 — Event allocation: proposed; quota verified, representative load pending

Budget illustration: one 4-vCPU/16-GiB game-control host, two 4-vCPU/16-GiB challenge hosts, and one 2-vCPU/8-GiB VPN gateway. This totals 14 simultaneous vCPUs; a 16-vCPU quota was proposed to leave limited headroom. Stop the separate development host during that deployment where possible.

Reason: separate game control from attacker-facing applications, distribute team copies and budget predictable short-term On-Demand usage. These machines have NOT been provisioned and this capacity has NOT been proven.

On 2 November, the live Sydney Service Quotas console showed **32 applied Standard On-Demand vCPUs**, 5 default and 2 utilized. This supersedes the previously observed five-vCPU applied-quota assumption. No further quota increase or paid-plan upgrade was performed. The proposed 14-vCPU fleet fits that quota numerically; availability, Free-plan service eligibility and actual workload capacity remain separate checks.

The previous four-vCPU/two-host layout is a constrained fallback candidate for lightweight services, not the selected production guarantee. Final topology follows real challenge CPU/RAM/storage, checker latency, submission/scoring load and venue tests. Unrestricted team VMs need their own measured allocation and budget.

## D07 — Runtime and cost controls: adopted

Use On-Demand resources, stop idle compute, and use a timed OS shutdown for development sessions. Confirm EC2 instance-initiated shutdown behaviour is **Stop**, not Terminate. A shutdown timer must be re-established after restart; it is not a durable billing cap.

Current estimates checked 1 November 2026: Sydney Linux `m7i-flex.large` $0.1197/hour; `m7i.xlarge` $0.252/hour. Proposed full allocation is $0.8757/hour; 20 hours is about $17.51 compute, plus separate development time and non-compute charges.

Latest approval email used rounded allowances: $20 compute, $10 storage/network/backups, $10 contingency = $40 before credits/tax. ₹100/USD is a conservative planning conversion, not a live exchange-rate quote. Adding an 18% tax reserve gives ₹4,720, rounded to a ₹5,000 ceiling. Extra development or rehearsal must remain within the total envelope. Hours are accumulated active runtime, not a promise that all development takes 20 hours.

Credit balance, expiry and eligibility must be rechecked before the event. The initial signup balance was $100; the 2 November live check in D08 confirms an additional $20 award. Completion/award of all remaining activities is unverified. Credits cannot be assumed to cover applicable taxes or transfer to an institutional account.

## D08 — Billing safeguards: adopted; plan/payment state pending reconfirmation

The live AWS Billing page on 2 November confirms **Free plan**, 177 days remaining through 26 April 2027, $0 amount due and **$120 credits remaining**. Credits comprise the $100 signup credit plus a verified $20 budget-activity award. The page warns that usage estimates can lag roughly 24 hours. No upgrade or billing-setting change was performed. The remaining activity awards are unverified. Paid access does not guarantee quota increases.

The user configured a $5 monthly actual-cost email budget excluding Credit, with 50%, 80% and 100% thresholds and no budget actions. Configuration was inspected; the creation confirmation should be rechecked. Alerts are not automatic shutdowns and can lag.

If upgrading, review the new-experience project spend limit and payment settings before launching a larger deployment. Spend limits apply monthly to pre-tax costs before credits, with a minimum of at least $20; they are not a lifetime credit-balance cap. Cancelling UPI AutoPay is not a safe cost control: incurred invoices remain payable.

User authorises inexpensive development and reports a ₹5,000 reimbursement ceiling; materially larger/new spending or a billing-plan change still needs explanation and agreement. Do not activate Advanced features casually: it affects eligibility to earn further activity credits.

## D09 — Private website access first: adopted and verified

Bind Nginx to server `127.0.0.1:9090`; access via an SSH tunnel to laptop `127.0.0.1:19090`. Allow host SSH only from the organizer's current public IP. No public website, domain or HTTPS endpoint has been configured.

Reason: development access without exposing the admin site or challenge infrastructure. Friend preview was deferred. A future public participant site needs HTTPS and restricted organizer administration.

## D10 — WireGuard participant network: adopted for rehearsal, public rollout pending

Plan an encrypted private competition network with one peer identity per participant device, grouped by team. Use split routing for game traffic. Enforce destination permissions and anti-spoofing separately from VPN authentication. Participant laptops, organizer management and database access are outside the attack scope.

FAUST submission maps the connection source to a team. Rehearsal assigns device addresses `10.79.<team>.<device>/32` and translates each team's traffic to its own `10.78.<team>.254`; the gateway enforces the authenticated peer's exact /32 before translation. Real WireGuard tests against Docker services and FAUST confirmed distinct identities for test teams 1 and 2. An isolated policy lab verified blocked laptop, management, backend and spoofed-source access. 200 private device configurations were generated for 50 teams of four; they have not been distributed. The Internet endpoint, cloud/host ingress and venue connectivity remain unconfigured/untested. Checker traffic must not be exempted from application functionality through an IP allowlist.

## D11 — Team containers and application-user access: adopted direction; local implementation, deployment pending

The user accepted the container direction and asked to implement it: organizer-hosted team service containers, application-user access to own source/logs and bounded restart/source-reset operations, equal per-team resource allowances. Plan for 70 active teams with headroom toward 80 and enroll actual devices. Runtime isolation and real-service compatibility remain unverified; this is not a provisioned fleet.

The local preparation adds 80-team/six-device bounds, variable roster enrollment, gVisor-required per-team container plans and a forced-command SSH broker. Identity comes from the authenticated team account through sudo; participants cannot select a different team/container/path. Policies start disabled, volumes/networks require explicit organizer setup, and no images are pulled automatically. Thirteen local tests pass using mocked Docker/key generation and a synthetic 70-team/144-device distribution. No new real keys, cloud resources or server accounts were created by this phase. Real SSH/sudo/gVisor, bounded persistent storage and network isolation still require an approved pilot. The actual registration distribution is not yet available.

Evaluate organizer-hosted team containers with restricted own-service patch/restart/log/rollback access. Each team gets separate service data and the same initial vulnerable release. Participants receive no AWS project membership, shared-host administrator account, Docker socket or game-engine credentials.

Reason: a possible fit for the resource envelope. Limit: containers share the host kernel and need a tested isolation design; resource limits alone are insufficient. A patching interface is additional engineering and is not supplied by the current demo. Even source patches are executable untrusted code.

If unrestricted Linux root is required, reevaluate isolated VMs and their quota/cost requirements. Do not present that format as already available. gVisor or nested virtualization were researched options, not deployed components.

## D12 — Practice Store remains a diagnostic: adopted

The example accepts unauthenticated `SET key value` and `GET key`, stores data in memory, and uses tick numbers as flag keys. It proves flag/checker/submission integration and supports introductory manual learning.

There is no fair ownership/authentication repair under its existing checker protocol: the checker and attacker issue the same unauthenticated GET for the same key. Blocking GET, deleting data or allowlisting the checker is not the intended defensive exercise.

The user's defense question is part of planned validation, not a diversion. It correctly exposed that a working capture demo is not yet a patchable challenge.

## D13 — First real challenge direction: proposed

SilverNotes was proposed: authenticated users, private notes, an intentional missing ownership check, and a checker using its own account to store/retrieve flags. It has not been implemented or frozen as a final challenge.

Acceptance: exploit works on another team's unpatched copy; an ownership patch blocks it; own-note operations and checker access still work; restart/deploy retains existing data and required flags. Deliver source, intended exploit, intended patch and checker. The checker tests legitimate behaviour without depending on the vulnerable implementation detail.

## D14 — Recovery and clean rehearsals: adopted, partially verified

Keep checksummed source/config, database and image backups. The October isolated database restore passed; the November AWS restore recovered three teams, one capture, 30 flags and 30 checks, with website HTTP checks and manual admin login passing. A local copy is present in Downloads.

Before resetting the AWS practice results, a new database checkpoint was taken. The reset removed captures, computed scores, checker state, tasks and cascading flags/checks while preserving users, teams and services. Set current_tick=-1 and clear start/end only while engine processes are stopped.

The current AWS rehearsal successfully generated fresh checks, accepted a manual capture and updated the scoreboard. Do not rerun restore/reset scripts during a live game. Later work still includes a repeatable full recovery procedure for final topology and persistent real challenge data.

## D15 — Teach the workflow and maintain evidence: adopted

Explain each command's purpose, execution location and success signal. The user wants to perform participant requests and submissions manually rather than receive an automatic solve. Distinguish organizer setup from participant permissions: `docker exec` is the current simulated workstation entry, not the final participant onboarding method.

Earlier runtime claims came from user-supplied output/screenshots. The 1–2 November continuation independently inspected the AWS host and administered only new, isolated rehearsal projects and test networking. Do not store private keys, `.env` contents, raw flag values or passwords in docs.

## D16 — Challenge authorship: adopted

The latest turns in **Research CTF game server stack** asked to leave challenge implementation to the organizer/another author and continue infrastructure. That takes precedence over the earlier plan to build SilverNotes in this chat. `handover.md` now supplies the requested author context and checker/deployment acceptance contract. No real vulnerable challenge was created in this continuation.

## D17 — Reproducible isolated diagnostics: implemented; bounded runtime evidence

`infra/` generates fresh FAUST deployments with new secrets, image IDs pinned to the running development host, separate project/database/volumes/network and server-loopback website port 19091. It refuses output-directory reuse and game-clock resets. It uses the existing upstream example as a synthetic diagnostic, not an event challenge. The original three-team AWS practice project is preserved.

The first 50-team attempt exhausted a 768-MiB checker container when FAUST launched its early-tick batches together. It was stopped and backed up, not relabelled successful. A fresh run uses a 3-GiB checker ceiling; its first measured batch completed 50/50 OK checks, no restart/OOM kill and approximately 1-GiB peak checker memory. This is evidence about the diagnostic only; do not extrapolate to real challenges or a five-hour event. Monitoring and fault/recovery evidence belong in `tech.md` as results complete.

## D18 — Recovery snapshots and network lifecycle: implemented for rehearsal

The new backup tool exports a PostgreSQL transaction snapshot, records row counts from that same snapshot and dumps against it. Isolated restores use a no-network PostgreSQL container and compare exact counts. Configuration archives include private credentials and require private off-host storage. The image IDs are recorded; a current exported image bundle is still required for recovery onto a fresh machine.

The existing private October image bundle supplies the unchanged pinned IDs. A new current-state database/config/VPN backup was copied into an access-restricted Downloads folder outside OneDrive, and its three manifest entries were reverified locally. A separate new project restored the actual database, webpage and static assets with exact row counts and HTTP 200; engine workers and challenge data were deliberately outside that restore trial.

Gateway routing/NAT/firewall live in a dedicated namespace, following WireGuard's original-namespace UDP-socket design. No host firewall or route was changed by the gateway tests. Namespace creation is not boot persistence: stop the gateway before removing its game network, and explicitly recreate it after a reboot/network recreation. Do not announce participant access until real-device ingress, revocation, restart and venue tests pass.

All 200 generated device identities passed a sequential service/submission test. One unused test device (team 50/device 4) was revoked persistently; it remained rejected after restarting the gateway, while active test devices still passed. This does not prove concurrent external-device load.

## D19 — Complete rounds and participant website boundary: adopted and tested

A 15-minute diagnostic with 120-second ticks ended halfway through the eighth tick, leaving ten scheduled tasks without results. Its 390/400 result is preserved as a partial-final-round test, not a fully successful run. The scheduling helper now rejects durations that are not exact multiples of the tick length. Reset/reuse guards were executed and confirmed to leave clock/configuration/secrets unchanged. A fresh round-aligned run is recorded in `tech.md`.

The generated deployment now has a private participant proxy at `10.78.0.20:8080`, permitting only public scoreboard/status/team-ID/home/static reads, stripping cookies and rejecting organizer/auth/internal paths and writes. Eleven route checks and a real WireGuard test passed. The organizer website remains separately loopback-bound. This is the existing FAUST participant view; the final SilverHill presentation and actual participant management workflow remain pending.

## Next steps and readiness gates

1. Receive and test real patchable services/checkers from the challenge author using `handover.md`.
2. Verify restart/deployment preserves flags and legitimate data.
3. Implement and test team management isolation and VPN/source-team mapping.
4. Keep the verified Free-plan/$120-credit/32-vCPU checkpoint current and measure the final fleet against the cost envelope.
5. Rehearse representative 40–50-team load, including late-game scoring and submissions, for a full event-length run.
6. Verify final-environment failure detection, recovery, off-host backups, venue connectivity and participant instructions.
7. Freeze release versions and rules; add the original SilverHill participant design after core behaviour is stable.

## Decision history

- 23–24 October: replaced the initial ForcAD experiment with the pinned FAUST prototype; demonstrated small-scale flow, failure detection and backup/restore.
- 1 November: college hosting ruled out; AWS-only direction adopted, local backup recovered and restored on AWS.
- 1 November: shortened runtime/cost proposal to a ₹5,000 ceiling; stop/start and manual participant exercise demonstrated.
- 1 November: defense discussion established Practice Store's protocol limitation; proposed a real authenticated service with an ownership flaw.
- 1 November: decisions.md and tech.md established as living project records.
- 1–2 November: retrieved the latest research-chat instructions; created the author handover and continued infrastructure independently on AWS. Added isolated deployment/recovery tooling, WireGuard peer generation/policy tests, real FAUST VPN identity tests and a synthetic late-game scoring benchmark. Preserved the first failed 50-team run and corrected its checker memory allowance in a fresh run.
## 5 November — local AWS-to-Azure compatibility and access boundary

The organizer corrected the migration direction to AWS -> Azure and requires
permission before any further Azure access. Continue local preparation; do not
reuse the earlier blanket AWS-session delegation for Azure. Preserve the alumnus's
existing workloads and obtain separate approval before any service/network/paid
change. No Azure or AWS account access occurred during this preparation.

Support explicit amd64/arm64 image locks and same-platform generation/startup.
Do not erase architecture checks or substitute emulation for native acceptance.
Keep historical image IDs and failed reports; make separate artifacts for rebuilt
services. Implement participant start/stop behind the trusted broker, disabled
until approved validation. Resetting stopped services must leave them stopped.
Common workspace, scored game, native ARM runtime and final capacity are still
open. See [portability guide](docs/CLOUD_PORTABILITY.md).

## 6 November — common workspaces and local game wiring

Implement one source-only common workspace per team, with applications remaining
separate isolated containers. Sources appear under `/workspace/challenges/`;
application data is not mounted in the shell. Keep start/stop/restart/reset/status/logs
behind a team-bound, bounded command service, never a participant Docker socket or
host shell. Prepare-only startup permits applications to remain stopped while the
workspace is available; freeze the final setup/scoring rules before release.

Local evidence: 133 offline tests pass on Windows and Ubuntu WSL. A neutral runc
workspace trial and a separate real-service game-wiring diagnostic each passed
five checkpoints. The latter used an organizer-reconstructed engine flag, not a
participant solve. It retained one DOWN check during a deliberate patch/restart,
then both teams passed the next round with flag history intact. Earlier failures
and targeted cleanup evidence remain recorded.

Native ARM/gVisor, production control worker/socket transport, pause/reset recovery,
real common-shell SSH and the participant solve remain release gates. gVisor's
host-socket policy needs a reviewed workspace-only solution; do not broaden the
application runtime globally. New access flags remain disabled. See
[common workspace](docs/COMMON_WORKSPACE.md) and the maintained test checklist.

The organizer permits stopping the previous year's Azure containers during an
approved deployment, preserving their images and data. Ask before any Azure
access; this does not authorize deletion, VM resize/deallocation or Docker restart.
No Azure or AWS access occurred during this local work.

## 6 November — organize VM files by purpose

Keep organizer staging under ~/silverhill/setup, ~/silverhill/artifacts and
~/silverhill/reports with owner-only access. Future deployment code/policies stay
root-owned under /opt/silverhill; settings backups use /var/backups/silverhill and
volatile broker state uses /run/silverhill-access and /run/silverhill-control.
Do not create the production path early or move/reuse the old club workloads.
The first prerequisite script was uploaded to the home directory; moving it into
setup before execution is pending user-run output. Use these named folders for
future uploads rather than leaving loose files in the home directory.

## 7 November — native file/persistence milestone and next control boundary

The native two-team files/persistence pilot passed its seven checks and cleanup.
Retain its bounded store and reports. Do not equate organizer operations or
control-client help with participant in-shell controls, SSH or full gameplay.

Before enabling common-shell controls, inspect the current runtime entry and
release-matched host-UDS support. Plan a separately reviewed workspace-only runtime
entry for the mounted team-specific control socket; application runsc restrictions
and default runc must remain unchanged. Update workspace generation/validation
with any runtime distinction before native acceptance. No such runtime entry or
production policy has been installed by this decision; new access remains disabled.

## 7 November — implement separate workspace control runtime, deployment pending

Keep application runsc without extra host-socket permissions. Use a distinct
runsc-workspace name with exactly --host-uds=open for source-only workspace
containers exposing the assigned control endpoint. Generator/runtime validation
now enforce the distinction, with root-owned config/binary/loaded-registration
checks at startup and entry. New participant access remains disabled.

Only the prepared backed-up installer may introduce the reviewed entry in the
next organizer-run step; it validates/reloads and conditionally restores exact
original bytes on failure. Another administrator's changes are preserved for
review. This source change is not evidence of destination registration or working
controls. Native transport, production broker/live reset-pause, SSH/VPN and real
participant gameplay still need separate acceptance.

## 7 November — runtime registration accepted within its reported scope

Record the organizer-run runtime setup as passed: preserved defaults and the 46
stopped originals, with no running containers. Next use isolated, source/data-free
transport fixtures and synthetic status replies before any production service
control test. Registration does not establish actual socket connectivity or
authorize participant access. Preserve the private configuration backup.

## 7 November — establish control directory permissions independently of umask

Keep global umask 077 and private parent/socket permissions. Newly created
root-owned per-team control directories must explicitly become 0711, granting
traversal without participant listing/write; startup/entry must refuse other
modes. Each workspace receives only its own read-only endpoint mount. This fixes
a reproduced directory-creation bug without enabling socket creation, widening
application runsc, or claiming native transport acceptance. Preserve both failed
probe records; require a new destination pass before production service controls.

## 7 November — accept native transport only; advance to real worker controls

Organizer-run revision 3 passes the four native host-socket transport checks with
synthetic status replies, clean removal, unchanged storage and original inventory.
Close transport-specific gates without relabelling either previous failure. Keep
production service actions/live reset-pause, actual common-shell SSH/VPN and full
participant gameplay open. Prepare the real worker and native reset-helper
contract next; do not repeat the completed transport probe to claim those gates.

## 7 November — preserve reset-image contract for the real-worker native pilot

Use a distinct config-only root-default ARM helper image with a bounded fixed
supervisor and the app image's unchanged filesystem layers. Applications and
workspaces remain UID1000. Keep the trusted reset operation source-only with
its existing required capabilities; do not relax the platform lock's root-default
helper requirement or change application runtime permissions. Retain the helper
image identity for review. Real controls run only through a fresh temporary
installation in a network-none fixture, then remove owned code/config/containers.
This is prepared tooling; actual clean native controls and later interrupted-
reset/SSH/VPN/game acceptance remain pending independent runs.

## 7 November — verify executable supervisor arguments, retain failed native evidence

Do not accept image metadata as root-helper execution proof. The first native
service-control attempt failed before service checks and is retained as failed.
Correct the supervisor's extra argument and require actual local child invocation
and nonzero-exit tests before a fresh native attempt. Keep the 90-second deadline
and existing confinement/cleanup contract. Preserve the old image/report/archive
for review; B16/B17 remain open pending the real native checks.

## 7 November — preserve functional result, recover shutdown state separately

Keep the six actual native service-control/clean-reset checks as observed passes,
but preserve overall failed-cleanup. Do not repeat that workload just to clean
up. Replace daemon exception-based stop with an idempotent stop event; retain
worker interruption behavior. Verify real process/signal behavior rather than
mocking selector exceptions. Target recovery only at the known failed attempt,
with frozen ownership/content, no active process/container, backup and identity
rechecks; do not stop arbitrary processes or delete unknown/changed state.
Source/data volumes, image/report history and original inventory stay intact.
Persistent deployment waits for native recovery and graceful-stop acceptance.

## 7 November — explicit failure instead of hidden substitutes

Critical security/identity/data/flags/scoring/resource decisions must stop and
report failure or uncertainty instead of inventing values or weakening checks.
Partial functional passes must not hide failed cleanup. Alternatives must be
explicit, documented, bounded and tested; no silent runtime/guard downgrade.
Readiness retries cannot turn failure into fabricated success.

Audit found reset_operation propagated helper failures but its finally block
attempted app restart even after failure. Change that older recovery policy:
after the app is stopped, restart only on confirmed reset completion and
successful helper cleanup; otherwise keep it stopped and propagate the error.
A previously stopped app stays stopped. Explicit later operator action is
separate from automatic recovery. Native failure acceptance remains open.
Preserve all historical reports and the supplied frozen recovery archive.

## 7 November — accept recovery separately from native controller shutdown

Record the organizer-run targeted recovery as passed, preserving the original
failed-cleanup report and backup. Source/data, images and all 46 stopped club
containers remain untouched. Do not rerun the completed recovery or six
functional service operations. Next validate only native graceful shutdown of
the corrected controller before persistent deployment; keep reset-fault and
full participant acceptance separate. Historical stop-event wording refers to
the corrected daemon's lock-free boolean stop flag.

## 7 November — one master checklist with current priorities

Use checked_test.md as the master test/release checklist, with a concise current
order above the dated evidence history. Consolidate overlapping references;
close gates only with evidence at their required scope. Do not repeat completed
work without a relevant change or unresolved concern. Keep local preparation,
native acceptance and participant gameplay distinct. Add newly discovered work
before proceeding and retain failures alongside subsequent recovery.

## 7 November — native shutdown check without repeating service workloads

Validate the corrected controller using disabled access and two short host-Python
processes, real production signal/selector/request behavior and an independent
child deadline. Relocate diagnostic sockets/policy only; retain trust checks.
Do not start application/workspace containers or invoke service workers to prove
this stop-flag correction. Native result closes only the host-controller shutdown
gate; reset-fault/rate-limit, real worker, SSH/VPN and gameplay acceptance retain
their own scope. Keep failures explicit and preserve unknown/residual state.

## 7 November — close native controller stop gate with scoped evidence

Accept B21 from organizer-run normal idle/in-flight disabled-request exits and
socket cleanup, preserving all original stopped containers. Do not rerun the
completed shutdown, transport or clean service-control workloads. Keep native
real-worker reset failure/interruption and request-limit acceptance as the next
gate. While the organizer is away, continue local preparation and documentation;
no direct Azure access or provider mutation is authorized by that continuation.

## 7 November — explicit reset fault injection, scoped interruption and recovery

Keep expected fault injection confined to the temporary two-team pilot helper:
a frozen diagnostic prefix plus exact original reset body, never event behavior
or a guessed fallback. Verify partial-source failure stays stopped, then perform
explicit reset/start recovery. Use real cooldowns and one excess harmless request;
do not flood, alter timestamps, or repeat ordinary checks without a fault-related
reason. Reuse existing verified images rather than building or downloading more.

Native interruption targets require exact command, direct-parent and start-time
identity plus pidfd; no arbitrary PID signalling fallback. The hard-kill fixture
owns its directly launched production worker and private log, observes the live
leftover helper/pause, then verifies production recovery and attach-client exit.
Preserve private reports/original inventory and mark any cleanup uncertainty failed.

Empty or signal-terminated worker failure output must identify the actual exit
status and retain context. This local change does not invalidate the accepted
shutdown path or silently update Azure. Preserve old archives and native reports;
require new fault acceptance before claiming the later revision is target-tested.

## 7 November — accept native fault scope, retain B27 separately

Accept the six native reset-fault/request-limit checks and complete cleanup from
organizer output. Close only their documented scope, including direct-owned-worker
KILL/helper/pause recovery. Keep B27 RPC-parent inherited-pipe deadline, descendant
exit and recovery acceptance open; no participant SSH/VPN/game/capacity claim.
Do not repeat passed fault/transport/ordinary service/shutdown workloads without
new relevant changes. Preserve original failed reports and immutable archives.

## 7 November — finish B27 with one targeted case, retain wait identity

Detect worker exit separately from response-pipe EOF. Do not reap a Popen leader
before stopping its owned process group; retain waitable identity with WNOWAIT
and fail on missing/changed ownership. An exited zero-status leader with an
inherited pipe is still an incomplete operation, not fabricated success. Preserve
bounded buffered context and normal responses. Require real local descendant,
output/deadline and unrelated-process regressions, then one native RPC KILL/
recovery case; do not repeat completed fault modes or shutdown merely for cleanup.

Today uses SecretBin only; plan event capacity for all 90 teams / 206 registrants.
Raise the existing 80-team validation limit as B29 before full provisioning, with
appropriate compatibility checks for frozen pilot storage. A code limit change
must not be represented as measured CPU/RAM/disk capacity. No provider resize,
additional resource purchase or direct Azure access is implied by these inputs.

## 7 November — accept B27 and advance to actual common SSH

Accept the separately supplied native RPC-pipe/recovery result with complete
cleanup; close item 2 for the two-team pilot. Preserve surrounding paste errors
without reclassifying the successful run or asking for a redundant rerun. Item 3
is actual restricted common-shell SSH; final VPN/game flow and 90-team capacity
remain separate. An SSH disconnection is not evidence of a VM power change.

## 7 November � validate common SSH independently of routed access

Use a dedicated loopback-only SSH pilot with fresh key-only identities and a
five-minute listener deadline. Preserve normal SSH, cloud firewall and VPN.
Require actual authenticated common shells and brokered edit/stop/start/reset
results before closing item 3; preparation tests alone do not close it. Preserve
old archives and original club workloads. Use a single-line launcher to reduce
paste mistakes. External-device VPN/game and event capacity remain separate.

## 7 November � support full registrations without assuming capacity

Support 99 consecutive internal team IDs, covering all 90 registrations while
retaining current two-digit network identity and three-digit account naming.
Keep explicit volume/endpoint ceilings, participant/device validation and host
reserve checks. Local generation and package tests are not a live fleet load
test. Require disk/resources approval and native measured capacity before full
provisioning; never assume lower attendance or silently shrink limits.

Retain frozen installed pilot helpers and old archives; separately pin new
candidate bundle bytes. No automatic old/new fallback. Native common-SSH v1
remains the prepared two-team version. Keep Docker recovery local and reversible;
use the guarded startup helper instead of factory reset or data deletion.

## 7 November � plan final event for 110 teams and six challenges

Distinguish today's one finished challenge from the final 5-6 challenge event.
Use 110 teams/233 people for planning, not assumed turnout.64 GB RAM is a planned
upgrade, not verified final capacity; confirm CPU and disk and test the full
service mix. Support three-digit IDs with input ceiling 250 and six services,
without raising allocation budgets or silently weakening isolation.

Consider separate AWS control/game services only after link/budget review.
They relieve some Azure work but do not divide its challenge-container load.
Do not enable a new cloud resource or inter-cloud network from this proposal.
Keep final capacity and complete participant game gates open.

## 7 November - accept scoped common SSH, advance to private network/game

Accept four native common-SSH checks with complete cleanup from organizer output.
Close only the two-team/one-service loopback gate. Preserve frozen archive and
report; no redundant rerun or VM power-state claim from later SSH disconnect.
Keep final participant-device VPN, guarded networking and scored game separate.
Disconnect other device tunnels during event VPN tests to avoid route/DNS changes.

## 8 November - freeze ARM artifacts without claiming target acceptance

Keep application versions and accepted FAUST source/schema/assets stable while
changing architecture. Hash-lock native wheels and build public script wheels
on Linux. Preserve explicit build failures; do not hide them behind architecture
or version fallbacks. Build-time emulation proves assembly only, not target
performance or native game correctness. Remove only the owned local builder.
Preserve original images and native pilot versions; freeze actual loaded target
IDs after verified import instead of assuming Docker stores expose identical IDs.

## 8 November - verify native import before game startup

Keep ARM import distinct from service execution: import only the four frozen
roles, preserve all originals and record target-native immutable IDs. Refuse
insufficient disk, old target tags, unknown identities or existing stage state.
Do not conceal a failed or disconnected import with automatic retry or cleanup.
Source/game integration remains a separate native acceptance gate.

Record the leader-only SSH suggestion as a capacity option, not a decided rule.
Reducing terminal count does not reduce challenge/checker count. Per-device VPN
and aggregate per-team shell limits are separate controls; current MaxSessions
is not a per-team total. Provide and test source transfer before local-edit
workflow, because the accepted SSH pilot rejects SFTP/SCP.

## 8 November - accept native game wiring within its observed scope

Accept B36 native image import and B38 six-check native game wiring from complete
organizer-supplied output. Preserve the revision-1 missing-Compose failure and
both frozen packages. A private verified Compose tool is explicit, not an engine
upgrade or hidden fallback. Retain the original shared machine and stopped club
workloads. Never repeat the accepted pilot merely to obtain a cleaner narrative.

Close private native engine/checker/flag-ID/diagnostic scoring/patch-history only.
An organizer-reconstructed flag is not a participant attack. Temporary RAM-volume
restart retention is not durable deployment or reboot acceptance. Do not use four
memory snapshots as peak usage or a final capacity guarantee. Keep final private
network, actual participant workflow, durable recovery and six-service fleet gates.

Support local source editing through a reviewed team-only transfer mechanism;
mandatory vi is not the intended final experience. Current SCP/SFTP rejection
remains unchanged until the new path is implemented, tested and deliberately
enabled. Keep source-only mounts, UID1000, bounded storage, reset coordination
and no host/Docker/data access; update negative acceptance tests to the new scope.


## 8 November - retain source-transfer failure and isolate startup

Keep W08 open. Local protocol success does not override the native connection
closure, even though cleanup passed and the old common-shell flow worked.
Preserve the failed package/report and imported candidate image; do not blindly
repeat its fresh-image import. An empty SSH error log is not evidence that the
broker or runtime succeeded. Isolate actual server protocol startup in a small
network-none fixture before changing permissions, runtime or full pilot code.
No host SFTP server, alternate-runtime fallback or relaxed isolation is enabled.

Laptop editing remains the intended workflow. Memory overhead must be measured
including host connection processes, and a combined connection budget remains
separate work. Do not assume lazy creation eliminates the cost of simultaneously
scored challenge services, or treat registration no-shows as capacity headroom.


## 8 November - separate native SFTP startup from SSH handoff

Accept only native server query/INIT startup from the supplied clean report.
Do not blame or replace gVisor: the same candidate server starts under the
required workspace runtime. Keep the original SSH/SFTP failure and W08 open.
Next isolate authenticated handoff with private error capture and existing
verified images; do not repeat game/reset tests or relax access restrictions.


## 8 November - inspect client handoff failure before changing access

Keep the failed focused handoff visible alongside the passed native server INIT.
Accepted SSH keys and forced-command startup do not establish broker execution
or authenticated SFTP. An empty broker log leaves pre-entry/dispatch failures
open; inspect the already-saved full client stderr instead of repeating the
fixture or relaxing permissions. Preserve clean-removal evidence separately.


## 8 November - distinguish missing error visibility from a successful broker

Accepted subsystem plus exit 1 still fails W08. The client's missing error text
is explained by OpenSSH's subsystem stderr handling, not proof that sudo or the
broker succeeded. Check existing native sudo audit before another fixture; if
needed, use an ordinary SSH exec probe to the same exact gate/identity checks so
pre-broker errors are visible. Keep native isolation/authentication unchanged.


## 8 November - accept only the documented subsystem formatting variants

Correct the pre-sudo gate to recognize OpenSSH's two argument-free spellings,
with or without one final ASCII space. Keep arguments, other whitespace and
injected commands rejected. Source comparison plus a local authenticated
old-versus-fixed reproduction supports the cause; native real-broker transfer
still requires the corrected full pilot. Do not relabel the failed reports.
Use an explicitly requested verified-image reuse mode, never an automatic
import/runtime fallback. Preserve prior cloud workload, images and pilot storage.


## 8 November - accept native SSH/SFTP/modern-SCP within the tested scope

Accept the complete seven-check revision-2 source-transfer report and clean
removal. Keep original failures and diagnostics as history. The matching fixed
gate is now native-validated through the actual broker and ARM/gVisor image;
no fallback or relaxed team/runtime/storage boundaries were needed.

Close W08 for two-team native source transfer; split active-transfer/reset
overlap and combined connection/memory acceptance into W09/W10. Opt-in policy
and final VPN/external-device deployment remain distinct. Preserve the report's
inherited native_common_ssh_tested false flag instead of changing raw evidence;
its first checkpoint and the earlier dedicated common-SSH report state exactly
what was exercised. Resume final private-network preparation next, with provider
access/network changes still subject to the organizer's existing approval limits.


## 8 November - stage shared-host network changes after read-only inspection

Accept native prerequisite inspection only; it does not close network/VPN
acceptance. Preserve the multicall diagnostic failure and corrected result.
Use the actual daemon version, preserve existing bridge behavior and original
workloads, and require explicit approval for temporary br_netfilter/filter
changes. Use independent fixture cleanup; never reuse AWS host shutdown on
this shared Azure VM. Refuse ambiguous cleanup instead of flushing policies.

Allow only named participant-only scoreboard/submission endpoints from exact
gateway team sources, while applications retain challenge-only access. Do not
open admin/backend addresses to fix participant routing. Test real packets,
final proxy identity/HTTP paths, encrypted peer mapping and traffic limits before
release. Source-transfer instructions may be generated explicitly after the
accepted native transfer gate, without implying permanent deployment.


## 8 November - recover failed native network trial before retry

Preserve trial-4b2e0fd95915 as failed-cleanup, not network acceptance. Render
source before interface to match iptables output; keep exact rule contents,
order and hook-priority checks. No ignored failure or widened permission.

Recover only the verified empty owned network, comparing saved original
46-container/image/filter/module baselines. Keep the original report and old
frozen deliveries. Never flush host policy, restart Docker or stop the shared
VM. Native recovery must pass before revision2 trial. Read-only follow-up shows
zero running containers and unchanged old bridge flags, not full restoration.
Native preflight/trial gates N18/N19 replace the duplicate new N16/N17 labels;
historical DNS N16 stays unchanged. Ten new tests and all 314 Linux tests pass.


## 8 November - accept scoped native network recovery only

Accept organizer-run recovery-a73a9030e617 as exact original-state restoration
(N20). All 46 originals stopped/preserved, images and filter/module state
restored, zero running containers, no workload/public-access/power actions.
Keep original trial failed; N19 remains open for corrected revision2 packets.
Continue the same approved bounded private trial without broadening its scope.


## 8 November - accept native packet scope and stage encrypted peers

Accept revision2 trial-df048f8343c8 (N19): nine native controlled bridge checks,
empty failures/cleanup, original inventories and filter/module state restored.
Do not repeat the unchanged bridge/recovery trials. Encrypted/public VPN, real
platform/SSH sessions, traffic limits, IPv6 packets and fleet remain separate.

Prepare and accept organizer approval for isolated native WireGuard trial N21.
Installed module exists but is inactive; host UDP51820 has no listener. Load only
the installed kernel dependency plan and use private temporary namespaces. No
public UDP, Docker workload, cloud rule, persistent boot or VM power changes.
Keep lab's production-renderer proof distinct from actual gateway lifecycle,
SSH authentication and participant platform. Native crypto result is pending.


## 8 November - fix encrypted trial sequencing without weakening policy

Keep native crypto-9f899074304f failed: no positive checkpoint passed, but all
cleanup/original-state/key-retirement checks passed. The generic error omitted
its destination and listener stderr was empty. Do not infer VPN acceptance.

A local real-kernel reproduction of the original source reaches seven witnesses
but cannot reach the silent second peer. Initiate both authenticated own-service
paths before testing cross-peer positives. The correction passes all six real
local encrypted groups; firewall/key/source boundaries are unchanged. Ship a
fresh revision2 in the same approved scope; keep N21 open pending Azure result.
Preserve failures and add bounded credential-free diagnostics before cleanup.


## 8 November - accept native isolated encrypted peer checks

Accept organizer-run crypto-684260c113f0 (N21), six groups with empty failures/
cleanup errors and complete original-state/key retirement. Preserve the first
failed report. No need to repeat the standalone bridge/encrypted checkpoints.

N22 is the next combined gate: actual gateway lifecycle/transport, relay into
common SSH/SFTP, actual participant HTTP proxy/submission and checker identity.
Keep isolated synthetic probes distinct from real SSH/platform and external
participant acceptance; traffic limits, persistent revocation and fleet stay open.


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


## 9 November 2026 - Artifact organization and paused laptop rehearsal

Keep failed reports and frozen packages as history. Archive only exact reviewed obsolete staging entries with original paths and SHA-256 manifests; preserve current builders, package dependencies, native tools, bounded storage and shared workloads. Local archive: 20 entries / 39 files, all hashes verified; no deletion and no Downloads/server changes. Server archive awaits inventory and dependency review. External basic laptop flow worked but intended capture, accepted submission/offense change and external defensive patch remain open. Access keys retired and fixture removed; temporary Azure UDP rule removal confirmed by organizer.


9 November 2026 - Server staging organization: organizer inventory shows zero running containers and no reported mounts into SilverHill staging. Prepared exact-hash archive for 11 superseded upload entries only; current uploads, extracted setup, reports, images and bounded storage retained. Before moving, verify actual 46 originals, mounts, process/service references and file hashes; afterward verify inventory and retained files. Twelve local Linux filesystem/refusal checks pass with temporary files and simulated inspection. Native archive execution pending; no direct Azure access or server changes by preparation. See MA03 and server-staging-archive-preparation-20261109.json.


10 November 2026 - Server archive attempt refused before moves: generic 128 MiB snapshot bound also covered retained 265.4 MiB platform image archive. Organizer confirms archive directory absent. Preserve failure; revision2 keeps exact 11-entry move plan and candidate size bound, allows only known retained platform archive at frozen 278343168 bytes/SHA-256, verifies it before/after, and names offending paths. Unknown/changed large files still refuse. Seventeen local Linux checks pass, including a full temporary-file move with large retained image; native retry pending. No direct Azure access. See MA03 and server-staging-archive-retry-preparation-20261110.json.


10 November 2026 - Server staging archive completed with separate verification. Revision2 moved all 11 reviewed entries and verified all per-file hashes plus retained staging/setup/reports, then its raw full-inspect comparison stopped. Native follow-up: 11/11 moved, sources absent/destinations present, 46 containers/zero running; repeated inspect differs only in Mounts order and matches after sorting Mounts. IDs/names/states and image tags/IDs match saved laptop baseline. Raw pre-move full inspect was not persisted; retain failed manifest status planned and failed attempt. Separate evidence server-staging-archive-20261110.json closes scoped file organization, not arbitrary full configuration equality. No rerun/delete/Docker/cloud/storage/power operations required; current packages, setup, reports and storage retained.


10 November 2026 - Local Docker recovery and private authoring: normal CLI launch repeated stale dockerInference endpoint failure; reviewed existing Safe Start helper recovered engine, healthy no-op passed, 21 saved container identities/36 earlier images/3 volumes preserved. Pre-build identities also retained after own bounded probes and image builds. Private challenge build wrapper now calls safe start. Additional private challenge draft has service/checker/protocol/patch/proof/images/author bundle; 20 Linux localhost checks pass, Windows baseline 15 pass/1 POSIX skip plus four focused checks, actual amd64 runc smoke passed. ARM64 executable ELF inspected, native ARM64/gVisor/scored integration pending. No cloud operations; no public challenge sources or solutions.


10 November 2026 - Local-only preparation while organizer is away: preserve accepted single-service native packages. Use a separate offline two-challenge review plan and fresh teams 3/4 rather than reusing teams 1/2 disks. Planned session: 3600 seconds play, 300 setup, 180 cleanup; no watchdog installed. Multi-service native runner/cleanup remains pending. Participant theme is opt-in, read-only and uses backend scores with explicit feed failures; no fabricated fallback. No Azure/AWS operations authorized or performed for this work. See docs/NEXT_REHEARSAL_PREPARATION.md.


10 November 2026 - Organizer selected the minimal Terminal direction. Build the approved silver/green wordmark, faint silver waves and shorter/wider fading hex; use the supplied quote without attribution and remove the old subtitle. Match the scoreboard and add a separate participant guide. Preserve scoring, exact public route restrictions and existing native images/timers. New private Terminal trial package is prepared; cloud deployment requires separate permission.


10 November 2026 - User requires the original scoreboard structure and no extra copy. Restore the engine-rendered FAUST scoreboard, retain native service columns/totals/navigation/scripts, and inject only a CSS stylesheet. Silver headings and subtle silver wave lines distinguish SilverHill. Home and Guide remain separate approved pages. Earlier custom scoreboard implementation is superseded. No cloud access.


10 November 2026 - Include the approved Terminal Home/Guide and CSS-only original FAUST scoreboard in the new two-service rehearsal. Use fresh teams 3/4 and separate per-service checkers/source/data, preserving accepted pilot teams 1/2. Source-only organiser ZIPs include private writeups/patches/checkers but exclude images, build caches, databases and credentials; keep them outside the public repository. Native shared-host changes still require scoped permission; local unit/runc success is not native or event-capacity acceptance.

10 November 2026 - Organiser permits the bounded two-service native test with the current provisional 768 MiB storage plan. Keep storage minimisation/review open: 64 MiB source and 128 MiB data are generic planning defaults, not measured challenge requirements. This does not approve final event/fleet quotas. Execute through the organiser terminal using the already frozen private revision3; do not change its code or deadlines.

10 November 2026 - Preserve revision3 preflight failure and extracted setup. Do not modify or blindly rerun that package. The image import is valid. Revision4 only corrects null IPAM parsing for built-in host/null drivers; retain refusal for unknown/missing ordinary network subnets and existing collision checks. Same prior approval, provisional disk allocation and deadlines; no new permission scope is needed for this correction.


10 November 2026 - Native two-service revision4 passed four setup/access/startup/theme checkpoints but failed the complete checker-round gate; final organiser report records clean preservation/cleanup. Keep MULTI05 open. Correct directly executed checker modes from0644 to0755 and retain bounded private failure diagnostics. Revision5 must explicitly reuse only the prior verified768 MiB store, allocate0 additional MiB, refuse changed source or uncertain ownership, and never format/reseed existing disks. Same approved private scope/deadlines; external solve and SIZE01/capacity gates remain open.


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
