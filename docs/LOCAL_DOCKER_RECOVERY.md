# Local Windows Docker startup recovery

7 November: Docker Desktop 4.54.0 failed while reopening temporary Windows
Unix socket endpoints. This is separate from the Azure runtime and application
code. A normal Desktop restart reproduced the error after initial recovery.

The local `Docker Desktop (Safe Start)` desktop shortcut runs the guarded helper
at `C:\Users\sidsh\Documents\DockerRecovery\Start-DockerSafely.ps1`.
Use it for the next launch. If the engine already responds, it changes nothing.

For the observed startup failure it checks process ownership, executable paths
and the current crash log, then moves only inspected temporary socket folders
to unique backup names. It starts Desktop and checks the engine within a bounded
wait. Unknown files, another failure or a currently starting instance cause an
explicit stop. Saved containers, images, volumes and data disks are not reset.
Recovery records and retained backup paths stay in the local helper directory.

Verified: engine 29.1.2 responds; a non-root, read-only, network-disabled,
resource-limited test container ran and was removed; all 21 recovered containers,
36 images and three volumes remained. Healthy-helper no-op also passed.
No cloud access, factory reset, prune, VHDX reset or machine reboot occurred.

This is a startup workaround, not a permanent vendor fix. Docker's normal
Restart button can recreate the fault. No guarantee is made about future vendor
versions or Windows shutdowns. Preserve the retained backups for diagnosis.

[Execution evidence](../infra/evidence/local-docker-recovery-20261107.json).
Related upstream report: [stale Windows sockets during startup](https://github.com/docker/desktop-feedback/issues/554).

## 10 November follow-up

The normal `docker desktop start` path reproduced the same current stale
`dockerInference` endpoint error. The existing guarded helper recovered engine
29.1.2, and calling it again while healthy correctly made no changes. This
follow-up did not replace the helper, reset Docker or change Azure/AWS.

All 21 saved container IDs, all 36 images from the earlier saved baseline and
all three volumes remained. Pre-build identities were also checked after the
new local image builds and disposable container checks. New legitimate image
additions are distinguished from lost images. Container states can change when
Docker honors their restart policies; this checkpoint verifies saved identities,
not unchanged uptime.

The private challenge's Windows build command now invokes the guarded helper
before any build, and checks image binary architecture separately. Use the
existing **Docker Desktop (Safe Start)** shortcut for manual launches; normal
vendor start/restart can still recreate this Windows fault. The helper keeps
unique socket-directory backups and refuses unknown failures.

[Observed recovery evidence](../infra/evidence/local-docker-recovery-20261110.json).
