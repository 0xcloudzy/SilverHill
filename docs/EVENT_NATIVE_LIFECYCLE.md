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

## Next step

Prepare the bounded native trial adapter with installed guard/access prerequisites,
exact original-inventory preservation, independent shutdown and non-destructive
cleanup. Obtain approval for its concrete Azure changes before execution. After
native acceptance, issue a fresh participant pack and allow enough practice time
for interface/source/patch/restart and the intended solve/submission/score flow.
Old retired packs and earlier short-lived sessions must not be reused.
