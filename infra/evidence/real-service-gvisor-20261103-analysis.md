# First real-service integration — 3 November 2026

**Core integration passed seven checkpoints; overall stress run remains failed.**
The [sanitized summary](real-service-gvisor-20261103-summary.json) derives from
the private checksum-verified raw report. Unreleased source, checker, solutions,
image archive, test payloads and state are kept outside the public repository.

## What passed

Two real service copies used the existing gVisor runtime, UID/GID 1000, read-only
root, bounded CPU/memory/PID ceilings and four separate image-backed filesystems:
64-MiB source and 128-MiB data per team, 384 MiB total. Production startup verified
storage and the owned internal network guard before starting applications.

Both private loopback SSH accounts reached only their assigned application through
the production broker. The actual pinned FAUST checker CLI completed ticks 0–5
for both teams and retained historical flags. Intended peer service traffic worked
while a listening host management port was blocked. A real SSH source edit and
broker restart validated the reference patch; production source reset restored
the starter while retaining accounts, history and data. Fifteen checker containers
completed successfully. These used FAUST's local dummy flags, not final engine
runner transport or a live scoreboard/submission pipeline.

## What failed and remains unknown

During a bounded data-volume pressure probe one disposable app stopped. A later
`docker exec` used to remove the filler failed because the app was not running,
masking the original probe exception. The captured evidence establishes neither
an OOM cause nor successful ENOSPC recovery. Do not increase limits or call this
accepted pressure behavior without a measured cause.

A future private diagnostic harness now preserves the original exception and
captures container state before removal. It deletes only the owned filler through
the verified host mount instead of executing inside a stopped application. This
diagnostic correction has not been run live. No further AWS run was started.

## Measurements and limits

Maximum sampled container memory: 89.82 MiB; CPU: about 0.2628 of one core; PID
slots: 42. Nearest-rank p95/max checker-container wall time: 2.451 seconds, including
Docker startup/exit inspection. Sampling can miss peaks; these are not RSS,
worst-case limits, clean idle measurements or an event/fleet capacity estimate.
The local runc report separately contains 15 checker runs, approximately 1.73-second
nearest-rank p95 and maximum sampled memory of 18.05 MiB. Docker CPU percentage is
relative to one core, not a percentage of the configured fractional allocation.

## Image identity and safety lifecycle

The first short session failed before creating fixtures because it assumed every
engine exposes the image configuration digest as its local image ID. The OCI image
store used its index digest. The correction accepts only trusted archive-derived
config/index identities, matching root filesystem layers, amd64, non-root user and
no implicit volumes. Four regression tests cover both stores and reject foreign
identity/layers/unsafe configuration. The infrastructure suite has 89 passes.

Both sessions had an independently armed 12-minute poweroff, seven-minute test
limit, bounded cleanup grace and final poweroff in the existing SSH connection.
No deadline was extended. Exact streamed report checksums were verified; EC2
**Stopped** was independently observed after each. Both cleanup error lists are
empty; original filter/module state and all ten original development containers
were preserved. The private loaded image remains available for a later test;
test accounts, keys, listener, containers, volumes and bounded disk images were
removed. No public challenge listener, new AWS resource or billing change.

Final pressure recovery, actual engine runner/state transport, final routes and
devices, additional services, full load/duration and real-service reboot remain
release gates. This short pilot does not certify the final event.
