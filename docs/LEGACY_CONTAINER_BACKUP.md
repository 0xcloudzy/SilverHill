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
- [ ] Read current VM container/layer/image/mount sizes; require exactly the
  reviewed 46 stopped containers and no running services before backup.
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
has occurred yet. Current phase: read-only VM inventory through the organizer's
password-authenticated terminal. Backup files and raw container configuration
must remain outside the public repository; they can contain passwords and keys.
