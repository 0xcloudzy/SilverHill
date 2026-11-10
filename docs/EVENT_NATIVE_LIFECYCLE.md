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

# Current post-cleanup native trial - 10 November

## Continuation checkpoint - 10 November 2026

Actual off-host backup integrity and engine/data restoration passed for 46 stopped snapshots,66 image records and mounted data. The organizer then executed exact-ID removal of all46 previous-event containers. All images,volumes,networks,bind data and SilverHill resources were preserved. No filesystem path was deleted. Private receipts remain on D:; older pending notes below are historical.

Read-only organizer output: zero containers;29G root filesystem,20G used,8.6G free. Docker reports100 image entries /11.61GB;overlay2 is about12G. /usr2.7G,/home2.3G,/opt501M,/var/log690M. Nested totals overlap. All images are labelled reclaimable because no containers exist,including required SilverHill images; do not globally prune or delete them by that label.

Four private repaired challenge candidates passed68 local acceptance checks,150 accelerated rounds each,six-tick history,restart,actual pinned CLI ticks0/1,malformed inputs and reference repairs. Unified patches were applied separately and their bytes matched the tested repaired servers. Both AMD64/ARM64 images built from existing pinned bases. Native ARM64/gVisor,pressure,full-duration reliability and final integration/capacity remain open. The original submissions and ZIP are unchanged; two nonworking intended mechanics were explicitly redesigned. No author material was published.

Private handoff: ChallengeHandoffs/20261110-2/START_HERE.md. Measured source is roughly6-7KiB,process RSS around28MiB,and sampled SQLite/WAL footprint under300KiB after accelerated rounds. These are executed local process/write-count samples,not whole-container/gVisor overhead or five-hour soak measurements. Keep disk minimization evidence-based.

Native lifecycle revision6 is prepared for a receipt-bound empty-original-container baseline. It verifies the original root-owned cleanup/backup journals,preserves exact retained-store guards,and permits only known snapshot-image listing changes. Seven cleanup,six rebase,five builder tests plus an actual local Linux/root bundle-install/isolated-CLI check pass. Old packages expecting46 originals must not be run. The new launcher's initial CRLF error stopped at shell line2 before any trial mutation; the generator/launcher are corrected to LF and regression-checked. Native mounting/timer/game acceptance is still pending.

Next: complete the already-authorized bounded native lifecycle trial,then prepare the full participant solve/submission/score/patch rehearsal. The four new candidates need their own native challenge acceptance before release. Preserve all current SilverHill files,images,configuration and team data.

# Native event lifecycle - implemented, native acceptance pending

event_install.py copies only a checksum-reviewed bundle into a fresh private
/opt/silverhill-events/silverhill-event-* stage. It refuses existing stages,
symlinks, unexpected files and writable install roots. It installs no services,
ports or storage. Checker files retain executable mode; .env remains private.

event_runtime.py uses the pinned existing Compose binary and explicit Unix
Docker endpoint. Its operations are distinct:

- provision-platform: explicit allocation budget; fresh bounded platform images
  only. Existing/incomplete stores or volume names refuse; no reformat fallback.
- initialize: requires prepared team storage/containers, installed matching
  access policy, native images, verified guards and networks. Arms the fixed
  stop timer before starting DB/init. Existing database state is not reset.
- start: requires explicit initialization; verifies prerequisites before and
  after platform startup. Starts platform roles only, not team applications.
- status: reports platform state without creating a lock or changing services.
- stop: stops verified owned platform and bound team-container IDs. It removes
  no files/volumes and does not require a healthy DB/guard just to stop them.

State binds the project, hostname and frozen bundle checksum. Uncontrolled
replacement of config or secrets refuses. The absolute persistent systemd timer
does not extend when services restart. Scoped transient init containers are
recognized; stop retries on failure/lock contention. VM power is never changed.

platform_storage.py deliberately has a separate namespace/schema from team
storage. It reuses the existing UUID, exact loop-image, mount, volume-label and
inode checks. Provisioning uses private, fully allocated ext4 image files and
keeps partial state on failure. Adequate free space after a 2-GiB/10-percent
reserve is mandatory. This is not implicit initialization by the start command.

## PostgreSQL ownership correction

The first repeat integration test found that Docker volume population changed
the bounded filesystem root owner. The failed report and successful cleanup are
preserved. Platform volume mounts now use nocopy and PostgreSQL uses a child
PGDATA directory. The repeated actual local game/patch/database restart test
passes and confirms filesystem-root UID1000 remains intact.

## Evidence and limits

- 21 focused tests pass on Linux; Windows20 pass/one POSIX skip.
- Real isolated Linux installer and python -I CLI startup succeed. Writable
  helper code and overwrite attempts refuse. No Docker socket was mounted.
- Actual local two-team game, approved interface, both patch/checker-history
  flows and DB restart/root-owner check pass; fixture removed, originals retained.
- Native loop mounting/provisioning, real systemd timer firing, installed access/
  network integration and reboot/restore remain unverified. Unit tests of timer
  ordering do not establish live shutdown. Do not mark T02/R02 accepted yet.

Current organiser-supplied VM snapshot:2 logical CPUs,7916 MiB total RAM,
7309 MiB available,6.0 GiB disk free, no running containers and no UDP51820
listener. This is supplied output, not independent live inspection. The8-GiB
event database candidate cannot fit with the reserve and must not be applied.
A small trial contract of512 MiB DB plus64 MiB static is proposed, not allocated
or approved here. Reuse of existing pilot team disks requires exact identity/
UUID/mount/source checks, not names alone. Final event hardware is still separate.

## Prepared native trial (10 November)

P01 is prepared in the private package native-event-lifecycle-20261110-4.
The offline builder is infra/prepare_native_event_trial.py and the adapter is
infra/pilot/native_event_lifecycle.py. It clones a checksum-frozen accepted
two-service fixture; the original package and retained team stores are not edited.
Older local preparation drafts are superseded and must not be uploaded/run.

The trial reuses the accepted 768 MiB team store and explicitly allocates only
512 MiB database +64 MiB static storage in a separate namespace. Those 576 MiB
are disk, not reserved RAM. Both platform filesystems remain after the test.
No image imports/downloads, public ports, cloud rules or VM power changes occur.
Private fixture networking, temporary team accounts and capped containers are
created and cleaned using the existing preservation checks for 46 old containers.

The unmodified production runtime is invoked with isolated Python for explicit
provision/initialize/start/status/stop. The native tests must prove UUID/mount
guards, refused reinitialization, all four team/service checker results, approved
Home/Guide/scoreboard, database history across stop/start and a new later round.
A fixed six-minute platform deadline must actually fire and stop bound team IDs;
expired startup must refuse. An independent 15-minute fixture worker cap and
bounded stop/cleanup protect the setup stage. Cleanup removes owned containers,
temporary networking/access and verified deadline units, retaining platform/team
storage and reports. An uncertain live-project cleanup stops with explicit errors.

Local evidence:26 focused Linux tests pass; Windows25 pass/one POSIX skip.
Both Compose definitions parse (platform requires an explicitly supplied deadline,
as intended). The exact prepared package installs under Linux/root, preserves
private modes and executable checkers, verifies all file hashes, starts the
isolated CLI help path and compiles45 Python sources. That local check had no
Docker socket or network access. Native loop mounts/systemd/game acceptance are
still unrun, and P02 remains open.

Obtain approval for the concrete Azure changes before execution through the
organizer terminal. After native acceptance, issue a fresh participant pack and
allow enough practice time for source/patch/restart and the intended
solve/submission/score flow. Old retired packs must not be reused.
