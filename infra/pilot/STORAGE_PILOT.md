# Bounded storage pilot — prepared, not run

2 November 2026. This is the next small private test after the successful RAM-backed
source-reset pilot. The [storage backend](../STORAGE.md) is implemented locally;
real Linux/gVisor/disk results remain unverified.

## Session boundary

Use the existing development EC2 instance and existing loaded image/runtime only.
There are no new EC2/EBS resources, package installs, Docker restarts, listeners,
network/SSH-account changes or public ingress. Storage is **six 64-MiB images,
384 MiB total**, each with at most 512 inodes. Provisioning also requires the
host reserve; insufficient disk space ends the test without resizing anything.

Use an independent **ten-minute poweroff timer**, a **five-minute command timeout**
plus at most 60 seconds to terminate, then copy the report and stop promptly.
The runner refuses a poweroff deadline less than five or more than fifteen minutes
away. No automatic retry, timer extension or host reboot is included. This is a
small use of the previously discussed development budget; unexpected costs,
larger/new resources or a billing change require organizer approval.

The organizer has authorized routine bounded work and will initially start the
instance and provide its current public IP; remote setup/test/report download and
shutdown can then be performed using the existing private SSH key. Credentials
remain local. Do not keep the server running during local preparation.

## Expected checks

1. Six separate fully allocated, bounded ext4 filesystems and Docker volumes.
2. Three non-root, read-only-root gVisor containers create distinct source/data markers.
3. Fill each team's data filesystem until ENOSPC; its own source and both neighboring
   teams remain writable. Remove only the fill file and verify retained markers.
4. Exhaust team 1's inode count with bounded empty-file creation while blocks remain;
   neighboring teams stay writable, then remove only the probe directory.
5. All three source/data markers survive container restart.
6. The trusted source-only helper restores starter code, removes edits and preserves data.
7. Remove fixture containers and detach storage; verification refuses the unmounted
   directories instead of silently accepting host-root-disk storage.
8. Reload saved state, reattach existing filesystems and recreate containers;
   source/data markers remain intact.

The helper keeps the finite 64-PID ceiling already validated in the earlier pilot.
This storage test calls the helper directly; it does not retest the complete SSH
broker flow on disk. Storage-aware broker integration is locally checked and still
needs a later live end-to-end result.

## Build and run record

Prepare the source-only bundle locally:

```text
python -B infra/pilot/build_storage_pilot.py
```

Upload the resulting `silverhill-storage-pilot-20261102-1.tar.gz` using the current
instance address and existing key. Confirm the shutdown timer before extraction
and execution. Refuse an existing extraction directory, then run:

```text
sudo -n timeout --signal=TERM --kill-after=60s 5m python3 /home/ubuntu/silverhill-storage-pilot-20261102-1/run_storage_pilot.py
```

The manifest verifies the four current source files. The pilot exclusively owns
the fresh `pilot-20261102-1` storage root and `diskprobe` fixture names, validates
ownership before cleanup, and refuses existing names. It removes only its own
containers/volumes/images after safe unmounts. If identity or unmount checks fail,
images are retained and the report records cleanup failure. No broad Docker prune
or production-data deletion is performed. Original running container IDs must
still be running at the end.

Download `~/silverhill-storage-pilot-20261102-1-report.json` to
`infra/evidence/storage-pilot-20261102-1-report.json`, even on test failure. Record
all failures, retained artifacts and the eventual EC2 Stopped confirmation in the
checklist. Do not rerun the same fixture or overwrite its evidence automatically.

## What remains open after a pass

A detach/reattach is not a host reboot. This session never restarts the server and
reports `host_reboot_tested: false` and `automatic_boot_recovery_tested: false`.
Actual reboot/boot ordering, sudden power loss, final service compatibility,
storage-aware SSH integration, multi-host scale/I/O fairness and off-host data
recovery all remain separate gates. F05 stays unchecked until its full scope passes.
