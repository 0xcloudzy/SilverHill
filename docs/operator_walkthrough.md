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

## Live storage result — 2 November

The operator completed start, test, report transfer and shutdown without organizer
commands. The [report](../infra/evidence/storage-pilot-20261102-1-report.json) passes
all eight checks in 14.07 seconds: block/inode limits, neighboring-team writes,
restart, source-only reset, missing-mount refusal and remount retention. No
operation/cleanup errors; ten original containers preserved. EC2 Stopped was
verified in the authenticated console. The test used 384 MiB on the existing disk;
no new cloud resources were created.

## Reboot recovery added and exercised

Disk-backed SSH passed 19 checks and six resets. Then an actual host reboot
passed seven checks: the new startup service attached/verified the existing disks
before starting its three containers automatically; all source/data survived and
ten original development containers returned running. Test units/network/images
were removed without cleanup errors; EC2 Stopped was independently verified.

A short poweroff timer blocked new SSH logins before SCP could download the final
reboot file. The full JSON already printed in the verification connection was
extracted from recorded output, with this provenance retained. No remote-file byte
checksum is claimed. EC2 Stop completed shutdown. Future report capture streams a
framed/checksummed JSON file over the already-open SSH channel before poweroff;
that improvement is locally tested only. Local suite now passes 52 tests.


## Reset interruptions and reporting now exercised

The team app must stop while its starter files are replaced. A timeout used to
kill only the local Docker command, which could leave the reset container working
on source while the app restarted. Helpers now have a fixed team/service name and
ownership/image labels. The broker confirms its own helper has been removed
before restarting the app. If it cannot establish that, recovery stops for review.

A catchable termination runs cleanup. A hard kill cannot: the app stays stopped,
then the next locked restart/reset removes the leftover before recovery. Live
tests exercised both paths, a failed helper, same-team/cross-team overlap refusal,
four unsafe container refusals and the actual 60-second timeout. Afterward a
normal reset restored the HTTP starter and all three teams retained their data.

The first setup label and a later timeout-text assertion were defects in the
test harness. Both failed reports are preserved. Attempt 2 contains 18 passing
checkpoints before its assertion failure; a focused fresh attempt 3 passed 12.
The local suite now passes 64. Checksummed JSON and final poweroff also worked
over the same connection, so no fresh login near shutdown was needed. See the
[full evidence and limits](../infra/evidence/access-faults-20261102-analysis.md).

## Service networking now guarded in the fixture

gVisor isolates the application runtime. The new network guard separately limits
where that application can connect: intended opponent challenge TCP stays allowed,
while host management and other destinations are dropped. Its 19 live checkpoints
first proved the negative endpoints were listening, then proved the guard blocked
them. A synthetic backend/laptop/API stands in for private destinations; actual
device and final routing checks remain necessary.

The first run refused missing Linux bridge-filtering support instead of claiming
protection from rules the packets would bypass. The corrected test temporarily
loaded support, enabled only its own bridge, and restored the original module,
settings and filter rules afterward. Both teams' game connections and host
checking worked. Missing rules were detected; fully absent rules could be restored
only on an empty prepared bridge. New plans require these checks before startup
or team access, with local-only DNS upstream. The local suite now passes 73 tests.
EC2 Stopped was independently verified. See the
[evidence and remaining limits](../infra/evidence/network-isolation-20261102-analysis.md).

## What the latest checks added

After a real reboot, Linux loses volatile firewall/module state. Startup now
explicitly prepares the owned bridge, attaches existing disks and verifies the
network guard before starting team applications. The reboot test retained all
three teams' source/data and blocked host management while game traffic worked.
Its combined report still says failed because the DNS positive control was wrong.

Docker's embedded resolver and gVisor's isolated network stack use different
loopback contexts. A separate corrected test proved upstream UDP/TCP and the
escape detector first, then found no guarded upstream or host-forwarded queries.
We keep team apps on gVisor and require supplied IPs/offline dependencies.

The last private batch sent real SSH agent, X11, Unix-socket and tunnel requests;
all were refused, while normal team status worked. It then used the actual FAUST
submission server and a fresh temporary database. Invalid/own/expired/duplicate
flags were rejected, valid opponent flags were accepted and each team had exactly
one legitimate capture. The 18 checks passed; the host is stopped again.

The current local suite has 85 passing tests. Raw reports, including failed ones,
and their separate lifecycle/checksum records are linked from the checklist.

## What remains unverified

AWS is stopped again. Final real-service boot/recovery, venue devices, multi-host routing,
event-scale load, remaining isolation and the full five-hour rehearsal remain open.

At the walkthrough, review the data path, the reset/PID investigation, storage
limits, failure handling, remaining gates and the event-day operating sequence.

## First real-service pilot

The same mechanisms now worked with an actual service: root-owned startup
verified separate source/data disks and network rules; real team SSH edited only
its application source; broker restart and source reset retained accounts and
checker history. Fifteen pinned checker CLI containers completed. These are local
FAUST dummy flags rather than final engine transport/live scoreboard proof.

The final disk-pressure probe stopped a disposable copy, so the raw run stays
failed. Captured data does not establish the cause. Future diagnostics preserve
the first error/container state and remove a filler through its verified host
mount, avoiding an exec into a stopped app that hides the original error. That
harness change is prepared only. AWS is stopped and the originals are preserved;
review the [evidence](../infra/evidence/real-service-gvisor-20261103-analysis.md)
before selecting final limits or a new focused cloud test.
