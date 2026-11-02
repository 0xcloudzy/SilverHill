# Operator walkthrough and implementation notes

Updated 2 November 2026. A short record for reviewing the work after implementation.
The [checklist](../checked_test.md) remains the source of executed/planned results.

## What is already demonstrated

The private three-team access pilot lets each authenticated team edit its own
application source, read logs, restart and restore starter code as application
UID 1000. Its corrected run passed all six resets, retained separate data and
cleaned up without disturbing the ten original containers. The older 32-PID reset
helper sometimes hit its process/thread ceiling while gVisor started. Counters
captured that pressure; the bounded 64-PID helper passed the subsequent workflow.
This is a tested neutral fixture, not a complete event certification.

## What the storage change adds

CPU/memory/PID limits do not limit disk usage. A team could otherwise fill the
host disk by writing into an ordinary Docker volume. The new code prepares a
small filesystem for each team's source and a separate one for its data. Each
filesystem has a fixed space limit and a fixed number of file entries (inodes).
Writing too much should return "No space left on device" inside that filesystem.

The route is: existing host disk → fixed-size image file → mounted filesystem →
named Docker volume → the assigned container's `/workspace` or `/data` directory.
These are ordinary files on the existing disk; no cloud disks were purchased.
The source-reset helper receives source only, which keeps application data out of
its deletion/copy operation. The host keeps an identity/UUID journal for remounting.

Missing storage must stop access. New plans require the broker to check the real
mounted filesystem and its backing image before allowing an operation. Container
automatic startup is disabled until storage is verified after boot. Boot automation
is still to be implemented and tested; this version does not claim automatic recovery.

## What was done in this local stage

- Added offline allocation plans and Linux provisioning/verification/attach/detach tools.
- Added finite block/inode limits, host-space reserves, private backing files and
  filesystem/Docker identity checks. Existing images are never reformatted on retry.
- Connected new workspace plans and the access broker to required storage checks.
- Added local regressions, including isolated Python loading and refusal paths.
  **39 tests passed**; privileged operations were mocked.
- Prepared a three-team, 384-MiB live disk-full/inode/restart/reset/remount fixture.
  It requires automatic shutdown, keeps errors and cleans up only owned resources.
- Updated architecture/testing records and retained the earlier raw evidence.

## What has not happened in this stage

AWS remains stopped. The new disk backend has not been run on Linux or gVisor.
Disk-full behaviour, remount retention and cleanup are therefore planned checks,
not passes. Actual host reboot, final challenges, venue devices, multi-host routing,
event-scale load, remaining isolation and the full five-hour rehearsal remain open.

At the walkthrough, review the data path, the reset/PID investigation, storage
limits, failure handling, remaining gates and the event-day operating sequence.
