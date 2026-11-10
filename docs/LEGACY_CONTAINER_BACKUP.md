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
