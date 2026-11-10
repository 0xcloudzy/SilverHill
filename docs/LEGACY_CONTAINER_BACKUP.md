## Latest native failure and image cleanup - 10 November 2026

The organizer completed exact image cleanup:64 backed-up image IDs removed first,then215 unneeded previous-event/build image IDs. The second pass recovered6438006784 bytes (about6.0GiB);all15 SilverHill-tagged/pinned images and ancestor images were verified unchanged. Files,volumes and current SilverHill configuration were untouched. These explicit image deletions supersede the earlier image-preserved checkpoint;the private successful receipts remain on D:.

Native lifecycle revision6 failed during initialization after three real storage/setup checks. Cleanup_errors was empty,host inventory/network state restored,temporary keys retired,and platform/team storage retained. PostgreSQL started successfully. Retained static storage had4096/4096 inodes used with21MiB free;the exact cached ARM64 game image contains5738 static files plus20 directories before Django assets. This is confirmed file-slot exhaustion,not lack of data bytes.

The corrected platform storage profile2 keeps static storage64MiB and raises its inode limit to8192. Historical profile1 stores remain readable at their exact4096-inode limit and are never silently reformatted/upgraded. Failed Compose/init output is now kept in a bounded root-private diagnostic file. All15 focused Linux runtime tests pass (Windows14 pass/one Linux-only skip). Seven image-selection/seven rebase/five native-builder tests pass.

Native revision7 is prepared against both successful image-cleanup receipts and the original backup/container-cleanup journals. It reuses team disks,preserves failed-trial storage,and allocates another bounded576MiB for a fresh platform. Its actual local Linux/root seal/journal/installer/isolated-CLI validation passed. The corrected native initialization,deadline and final cleanup remain pending;do not mark release acceptance complete.

# Current cleanup result - 10 November

## Continuation checkpoint - 10 November 2026

Actual off-host backup integrity and engine/data restoration passed for 46 stopped snapshots,66 image records and mounted data. The organizer then executed exact-ID removal of all46 previous-event containers. All images,volumes,networks,bind data and SilverHill resources were preserved. No filesystem path was deleted. Private receipts remain on D:; older pending notes below are historical.

Read-only organizer output: zero containers;29G root filesystem,20G used,8.6G free. Docker reports100 image entries /11.61GB;overlay2 is about12G. /usr2.7G,/home2.3G,/opt501M,/var/log690M. Nested totals overlap. All images are labelled reclaimable because no containers exist,including required SilverHill images; do not globally prune or delete them by that label.

Four private repaired challenge candidates passed68 local acceptance checks,150 accelerated rounds each,six-tick history,restart,actual pinned CLI ticks0/1,malformed inputs and reference repairs. Unified patches were applied separately and their bytes matched the tested repaired servers. Both AMD64/ARM64 images built from existing pinned bases. Native ARM64/gVisor,pressure,full-duration reliability and final integration/capacity remain open. The original submissions and ZIP are unchanged; two nonworking intended mechanics were explicitly redesigned. No author material was published.

Private handoff: ChallengeHandoffs/20261110-2/START_HERE.md. Measured source is roughly6-7KiB,process RSS around28MiB,and sampled SQLite/WAL footprint under300KiB after accelerated rounds. These are executed local process/write-count samples,not whole-container/gVisor overhead or five-hour soak measurements. Keep disk minimization evidence-based.

Native lifecycle revision6 is prepared for a receipt-bound empty-original-container baseline. It verifies the original root-owned cleanup/backup journals,preserves exact retained-store guards,and permits only known snapshot-image listing changes. Seven cleanup,six rebase,five builder tests plus an actual local Linux/root bundle-install/isolated-CLI check pass. Old packages expecting46 originals must not be run. The new launcher's initial CRLF error stopped at shell line2 before any trial mutation; the generator/launcher are corrected to LF and regression-checked. Native mounting/timer/game acceptance is still pending.

Next: complete the already-authorized bounded native lifecycle trial,then prepare the full participant solve/submission/score/patch rehearsal. The four new candidates need their own native challenge acceptance before release. Preserve all current SilverHill files,images,configuration and team data.

# Previous-event container backup and space recovery

Organizer authorized backing up all 46 stopped previous-event containers onto
the laptop's D: drive, verifying the backup, then deleting the old VM copies.
The native lifecycle trial is approved but waits for this work and a reviewed
post-removal inventory binding. Its existing frozen 46-container baseline must
not be bypassed or blindly rerun after removal.

## Current state

- [x] Local D: space checked: approximately350 GiB available.
- [x] Created D:\SilverHill-backups outside OneDrive; NTFS access is restricted
  to the current Windows account and SYSTEM. The folder is currently empty.
- [x] Read current VM container/layer/image/mount sizes; require exactly the
  reviewed 46 stopped containers and no running services before backup.
  Organizer output:20 referenced image IDs,15.5 MiB writable layers,372 MiB
  parent CTFd tree (child paths overlap), one small extra app bind and one small
  anonymous volume. Docker reports11.59 GB across60 images; reclaimable images
  include SilverHill images and are not blanket deletion candidates.
- [ ] Freeze exact container IDs, full configuration and image references.
  Inspect named/anonymous volumes and bind mounts, including symlink targets.
- [ ] Produce private off-host backups of base images, writable container state,
  mount data and reconstruction metadata. Image save alone omits writable layers
  and mounted data; container export alone omits mounted data and image config.
  Record runtime dependencies such as the Docker socket rather than archiving it.
- [ ] Verify transferred bytes/checksums and archive contents; exercise an
  isolated reconstruction check before irreversible removal. Do not claim a
  complete restore test from checksums alone. Preserve credentials privately.
- [ ] Remove only the recorded, still-stopped old container IDs after verified
  backup. No global prune, force-volume deletion or broad project-folder delete.
- [ ] Assess actual recovered disk space. Any image/data removal must be backed
  up, exact and exclusive to the old event; retain layers/data needed by SilverHill
  or another remaining resource. Shared or uncertain ownership is preserved.
- [ ] Save backup receipt and reviewed new baseline; adapt the native fixture's
  preservation/retained-storage checks explicitly before running the approved test.

No remote backup, restore validation, container removal or disk-space recovery
has occurred yet. Current phase: backup-only helper prepared for the organizer's
password-authenticated SSH connection. Backup files and raw container configuration
must remain outside the public repository; they can contain passwords and keys.

## Prepared backup helper

Run infra/legacy_backup_client.py on the organizer laptop with explicit --host
and --user. It prompts locally for the SSH/sudo password, verifies the existing
OpenSSH host key and writes only inside the prepared private D: backup folder.
It streams compressed archives over SSH instead of staging gigabytes on the VM.
No old-resource deletion action exists in this helper.

The remote helper freezes full inspections, image and network/volume metadata,
reviewed data roots and runtime dependencies in a root-only journal. It creates
46 labeled writable-layer snapshot images from stopped containers, preserving
original image and container state. Snapshot work needs about the observed
writable-layer size, not46 complete image copies. These temporary images remain
until backup/restore verification finishes; original resources remain throughout.
Snapshot attempts are journaled before each commit; partial attempts are not
blindly retried. No service is started and no Docker restart is needed.

Both transfer ends calculate SHA-256 and byte counts. Local validation checks
gzip CRC, tar paths/coverage, every exported image's runtime/platform/filesystem
metadata, and compressed/uncompressed filesystem layer hashes. Docker exporter
normalization can change configuration IDs; the explicit source-to-archive mapping
is recorded only after full metadata/layer comparison, never guessed as a fallback.
These archive configuration IDs are not assumed to be loaded-engine image IDs.

Eleven focused Linux tests pass; Windows10 pass/one Linux-journal skip. An actual
local fixture was changed, stopped, committed, saved, removed, loaded and recreated;
its writable proof file was recovered from the recreated container without
starting that container. Source inspection and existing local image identities
were preserved. This proves the helper's format/workflow on the local fixture,
not a restore of the46 old VM containers. Earlier local format failures were
preserved and corrected before handing over the tool.

The helper reports engine_restore_tested:false for the real backup. After that
backup finishes, verify reconstruction against its actual metadata/data before
removing original resources. On failure it retains partial archives/journals and
does not substitute success, skip failed components or remove original data.

## Initial inventory response correction

The first real attempt failed while decoding the inventory response at byte
196608. The local session directory is empty; no snapshot action was reached by
the client. Preserve that session and its remote journal. The corrected client
reads stdout until actual SSH EOF, independently of process exit status, and
drains stderr before checking the sender receipt. Exit status can arrive before
all response bytes; it is not a stream-completion signal.

Regression tests reproduce the196608-byte cutoff and verify complete JSON and
archive transfers after early exit status. Two actual local Paramiko SSH tests
send status before the final payload, then verify full metadata and a late
checksum receipt. Windows15 tests pass/one Linux-only skip; Linux14 pass/two
optional Paramiko tests skip in the minimal container. No remote rerun occurred
during this correction.

The explicit --resume-inventory SESSION option requires the reviewed empty local
session directory, rechecks the existing remote inventory, and accepts only the
same inventoried session with no snapshots, pending snapshot or archive streams.
It never recreates/overwrites the initial journal or resumes partial snapshot
work. Other recovery states refuse for review. The actual backup/restore and
old-resource deletion gates remain open.

## Actual off-host archive verification

The organizer completed both downloads in the existing session. Archives are
1999359950 bytes for images and159246600 bytes for mounted data. Local inspection
found all66 source configuration hashes:20 originals and46 stopped-container
snapshots. Every filesystem layer hash passed. Five inspection records expand
omitted empty/false fields; the raw archived configuration hashes still exactly
equal their original image IDs. The comparison now accepts only the reviewed
empty defaults when that exact hash proof exists, and rejects changed users,
paths, true flags, other runtime differences or ambiguous normalized identities.

infra/legacy_backup_verify.py completed without SSH or Docker: sender/receiver
SHA-256/byte counts, all66 image configurations/layers, gzip integrity and exact
mounted-data root coverage pass. It wrote a private backup-receipt.json and
SHA256SUMS beside the existing archives. Nothing was transferred again, and
archive files were not rewritten. Original VM resources remain undeleted.

Actual engine restoration of this46-container backup remains pending. Local
Docker was stopped; the existing guarded Safe Start helper brought it up without
resetting saved Docker data. No backed-up applications were launched and no
actual old-backup images have been imported by this checkpoint.
