# Bounded team storage

**Three-team Linux/gVisor disk pilot passed on 2 November 2026:** all eight
checks passed; block/inode limits and restart/reset/remount retention verified.
[Report](evidence/storage-pilot-20261102-1-report.json). A controlled three-team host reboot and ordered automatic startup subsequently
passed seven checks; real-service/final-scale and participant/WAN gates remain. The subsequent disk-backed SSH
pilot passed all 19 loopback checkpoints; see [report](evidence/disk-access-20261102-1-report.json). The older access pilot used RAM.
See the living [checklist](../checked_test.md) and [storage pilot](pilot/STORAGE_PILOT.md).

## Storage layout and limits

`storage.py` gives each team/service two independent ext4 filesystems in ordinary,
fully allocated image files: one for source and one for application data. They
live below `/var/lib/silverhill-storage/HOST/`. Named Docker local-driver volumes
bind the mounted filesystems into `/workspace` and `/data`; containers receive
neither the image files nor loop devices nor host paths outside these mounts.

Initial planning defaults are **64 MiB source + 128 MiB data**, with at most 4,096
inodes per filesystem. These are proposed ceilings, not measured real-service
requirements. Filesystem metadata/journaling consume some of the image; usable
application space is smaller. Each image has a finite block capacity and inode
count. Application UID/GID is 1000; image files and their parent directories remain
private and root-owned. The reset helper mounts only source, never data.

Space is allocated before formatting with `posix_fallocate`; formatting disables
discard so it does not turn those reservations back into sparse files. The tool
checks actual allocation. It requires an explicit total-allocation ceiling and
leaves the larger of 2 GiB or 10% of the backing filesystem as host reserve.
It never formats a disk device, enlarges EBS, modifies partitions or deletes an
existing image. Interrupted provisioning keeps the journal and images for review;
the provision command refuses to overwrite or automatically retry that root.

Illustration: 35 teams × two services × (64 + 128) MiB reserves **13,440 MiB**
on one challenge host, before images, logs, engine data and host reserves. Do not
apply a 70-team/two-service plan to the small development host. Final disk sizes
must follow measured service requirements and the approved budget.

This backend is a bounded prototype for evaluation. Many filesystems/loop devices
add operational and I/O overhead; the successful three-team test does not establish the
performance of 140 or 280 volumes. Separate block limits do not provide IOPS
fairness, protect against kernel failures or replace backups.

## Offline planning

New `workspaces.py` output includes `storage-plan.json`, `storage.py`, a policy
with required storage verification, and `restart: "no"` for team containers.
Plans keep participant access disabled. The historical frozen RAM fixture is
unchanged; it does not silently adopt the new backend.

To prepare a different reviewed allocation without touching Docker or AWS:

```text
python -B infra/storage.py plan --policy PREPARED/access-policy.json --host challenge-a --out NEW-storage-plan.json --source-mib 64 --data-mib 128 --inodes 4096
```

All roots/names are derived from validated host/team/service identities. Duplicate
volumes, traversal, missing source/data pairs, boolean sizes and out-of-range
limits are refused. Planning refuses to overwrite the output file.

## Reviewed Linux operations

Use root-owned installed code and root-owned plans; the CLI refuses configuration
under a team-writable/organizer-user-writable directory. Provisioning requires the
existing `mkfs.ext4`, `mount`, `umount`, `findmnt`, `losetup`, `blkid` and Docker.
There is no installer, Docker restart, image pull or ordinary-runtime fallback.

For example, **after reviewing a fresh 576-MiB three-team plan**:

```text
sudo python3 /opt/silverhill/storage.py provision --plan /opt/silverhill/storage-plan.json --max-total-mib 576
sudo python3 /opt/silverhill/storage.py verify --state /var/lib/silverhill-storage/challenge-a/state.json
```

Provisioning makes empty application-owned volumes. Populate each source from the
trusted starter before starting applications; populate data according to the
author's contract. This tool does not migrate existing team data or erase it.

Verification checks image allocation/UUID, exact mountpoint, ext4/loop backing,
`nodev,nosuid`, filesystem UUID, application ownership, block/inode limits and
Docker volume driver/options/ownership. An ordinary unmounted directory fails.
For new policies, the access broker verifies its selected source/data pair before
inspect, shell, logs, status, restart or source reset. It loads the exact trusted
storage module explicitly because its isolated Python mode omits sibling imports.

`detach` first refuses any consuming container, including stopped ones. Remove
only that project's containers while retaining its volumes/images, then detach.
`attach` verifies existing image/volume identities and remounts them; it never
formats them. Existing unexpected files in an unmounted directory cause refusal.
Partial attach/provision failures can leave safely retained mounts/images for
manual review. There is no general-purpose delete command.

## Boot and recovery gate

`startup.py` and a generated systemd template now support reviewed automatic
activation after Docker: validate project identities, attach/verify existing disks,
then start only declared team containers. The controlled three-team reboot passed;
install/review the generated unit explicitly on each final host before relying on
it. Docker restart stays disabled so it cannot bypass the storage-first service.
Root-owned empty mountpoint directories have mode 000; an application cannot use them as writable fallback
storage. Broker verification also refuses operations until the correct mounts exist.

Keep restart policy `no` with the storage-first service; do not bypass startup
verification with Docker automatic restart. The actual reboot report is separate
from the earlier remount test. Abrupt power loss, filesystem fault handling,
real-service boot recovery, final volume scale and off-host challenge-data recovery
remain open. See [reboot pilot](pilot/REBOOT_PILOT.md).

## Validation and references

The local suite passes 52 tests, including allocation/reserve bounds, identity
checks, missing-mount refusal, foreign volume refusal, in-use detach refusal,
storage-aware broker routing, isolated-module loading and pilot bounds. Privileged
operations are mocked. Separately, the real three-team disk pilot passed all
eight checks with no operation/cleanup errors and ten original containers preserved.
The operator downloaded its report, requested shutdown and verified EC2 Stopped.
A real three-team reboot subsequently passed seven checks; see the
[captured report](evidence/reboot-20261102-1-stdout-report.json) and its
[provenance](evidence/reboot-lifecycle-20261102.json). Disk-backed loopback SSH
passed 19 checks. Final real-service/participant/WAN/scale recovery remains open.

Implementation follows the documented primitives:
[file allocation](https://man7.org/linux/man-pages/man3/posix_fallocate.3.html),
[ext4 formatting options](https://man7.org/linux/man-pages/man8/mke2fs.8.html),
[Docker local-driver volumes](https://docs.docker.com/engine/storage/volumes/).
