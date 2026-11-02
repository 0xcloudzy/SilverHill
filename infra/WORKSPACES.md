# Team-container preparation

Local implementation only. No AWS instance, Docker daemon, SSH account, runtime or public endpoint has been changed by this phase. The author still supplies real challenges/checkers; `pilot/` is a neutral static-file fixture using the already-saved app image.

## Enrollment

Shared `roster.py` bounds are 2..80 teams and 1..6 actual devices per team. Internal team network numbers are consecutive, starting at 1. `examples/roster.example.json` shows the input format; it is not registration data. The organizer's reported total is 70 teams/144 people; the actual per-team device distribution is still needed.

On the Linux preparation host, after permission to use that host:

```text
python3 peers.py --roster actual-roster.json --endpoint CURRENT_DNS:51820 --out PRIVATE_UNUSED_DIRECTORY
```

This enrolls only the listed device counts. Keep private outputs outside OneDrive/shared source. Existing 50-team peer bundles remain unchanged. The new upper bounds are locally checked, not evidence of 80-team live capacity. The separate synthetic scoring benchmark intentionally remains capped at its previously tested 50 teams until a larger run is approved.

## Container plans

`workspaces.py` reads the roster and an organizer-approved service manifest. Each real image must already be loaded and specified by its full SHA-256 ID; placeholders and mutable tags are rejected. `examples/services.example.json` intentionally cannot deploy until the author supplies a real image ID.

Example placement for 70 active teams:

```text
python3 workspaces.py --roster actual-roster.json --services services.json --host challenge-a --first-team 1 --last-team 35 --out UNUSED_DIRECTORY_A
python3 workspaces.py --roster actual-roster.json --services services.json --host challenge-b --first-team 36 --last-team 70 --out UNUSED_DIRECTORY_B
```

These commands write files only. Each team/service gets its own source/data volumes, fixed address, non-root UID/GID 1000, required `runsc` runtime, read-only root filesystem, dropped capabilities and CPU/RAM/PID/log ceilings. No host port is published, no image is pulled, and no application volume is created implicitly. Source and data volumes must be initialized by the organizer, with tested persistent storage limits. CPU/RAM values in examples are provisional ceilings, not capacity measurements.

The game network is explicitly external and must be configured separately. The earlier single-host diagnostic gateway is not a completed multi-host router: cross-host routes, VPN source identity, application-to-host/metadata/backend restrictions and management reachability need their own approved setup and tests.

## Team access

Intended participant commands, after enrollment and installation:

```text
ssh -t silverhill-team070@ACCESS_HOST shell notes
ssh silverhill-team070@ACCESS_HOST logs notes
ssh silverhill-team070@ACCESS_HOST status notes
ssh silverhill-team070@ACCESS_HOST restart notes
ssh silverhill-team070@ACCESS_HOST reset-source notes
```

`reset-source` discards current code edits and restores the frozen starter source. It is not a history of previous patches. Application data is mounted separately and is never mounted into the reset helper. Real data/flag retention still needs testing with each real service. File editing is inside the container shell; SFTP, browser editing, per-member attribution and a management portal are not implemented.

`ssh_gate.py` accepts only these two-word commands; it never runs participant text through a host shell. The root-owned broker derives the team from sudo's actual calling account (`silverhill-teamNNN`), not from a participant-supplied team/container/path. Its policy fixes the service/container/image/volume mapping. It checks the actual Docker runtime, user, capabilities, mounts, networks and resource settings before allowing an operation. Missing gVisor, changed ownership or unsafe mounts cause refusal. Restart/reset operations are serialized per host and rate-limited per team/service.

Generated policies start with `participant_access_enabled: false`. Do not enable them or distribute keys until the pilot and remaining isolation/storage/network gates pass. Files in `templates/sshd-team-access.conf` and `sudoers-team-access` are review templates, not installed configuration. The production paths `/opt/silverhill` and `/etc/ssh/silverhill` must be root-owned/non-writable by teams. Validate effective SSH configuration and sudoers before use. Individual members can have separate public keys authorized to their team account; the keys and accounts have not been created or enrolled here.

## Approved pilot needed next

**First live result, 2 November:** organizer-run pilot failed during team 2 source
reset after seven successful checkpoints. Cleanup reported no errors and preserved
ten original containers. gVisor was installed successfully. Source reset remains
an open gate; the underlying error was truncated in the first runner report.
Local diagnostic reporting is corrected, but no retry is authorized or completed.

**Follow-up preparation:** organizer subsequently agreed to proceed with the
[focused reset diagnostic](pilot/RESET_DIAGNOSTIC.md). The fresh package preserves
old evidence, requires installed runsc without Docker changes, and records each
team/cycle plus full bounded errors. Nineteen offline tests pass. It has not yet
been executed remotely; the organizer will start/run/stop the existing host with
a 15-minute shutdown deadline and six-minute command limit.

The organizer has chosen to operate AWS and run commands themselves. Follow the
[manual pilot steps](pilot/MANUAL_PILOT.md); the new runner and source-only bundle
are local preparation, not evidence of an executed deployment. No live pilot has
been completed. The runner uses 64 MiB temporary RAM storage to check retention
across container restart/reset; persistent disk/reboot behaviour remains pending.

The prepared three-team fixture is under `pilot/`. Its test would cover real gVisor startup, authenticated SSH-to-container routing, attempted cross-team access, shell UID, source editing, own-service restart, persistent-data retention, reset-source, and cleanup. It must not be treated as a real challenge/checker test.

This requires permission to use/start the existing EC2 instance, install the official gVisor runtime (Docker may need a restart), provision bounded test storage and temporary test accounts, and run a short private pilot. Use a dedicated loopback-only SSH listener; no public port or cloud ingress rule is required. Stop test resources afterward; if the instance was initially stopped, return it to that state. No extra EC2 instance or billing upgrade is part of this pilot.

## Local validation

```text
python -B -m unittest discover -s infra/tests -v
```

These tests use synthetic enrollment and mocked Docker/key generation: they check 70 teams/144 devices, the 80-team ceiling, six-device enrollment, separate storage, input/ownership/runtime guards, disabled-by-default access, source reset/data separation and restart rate limiting. They do not validate real SSH/sudo/gVisor, host firewall, disk quotas, or live multi-host behaviour.

Design references: [gVisor Docker setup](https://gvisor.dev/docs/user_guide/quick_start/docker/), [OpenSSH forced commands and key restrictions](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT).
