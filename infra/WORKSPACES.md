# Team-container preparation

6 November: `--workspace-image SHA256_IMAGE_ID` adds a separate source-only
common-shell Compose plan and disabled workspace/control flags. New default SSH
selects that team's shell. `startup.py prepare` creates applications without
starting them; `workspace_boot.py start` starts only shells after storage/image/
socket checks. [Setup and local evidence](../docs/COMMON_WORKSPACE.md).

Local generators prepare the event deployment; a disposable three-team SSH/gVisor pilot has now passed. Temporary pilot accounts, keys, containers and RAM storage were cleaned up; the organizer confirms EC2 Stopped. Final participant enrollment and production deployment remain open. The author still supplies real challenges/checkers; `pilot/` is a neutral static-file fixture using the already-saved app image.

## Enrollment

Shared `roster.py` bounds are 2..250 teams and 1..6 actual devices per team. Internal team network numbers are consecutive, starting at 1. `examples/roster.example.json` shows the input format; it is not registration data. The organizer's reported total is 104 registered teams/233 people, planning for 110 teams; profiles can be reserved from team ID/name alone, with one profile assigned per device at check-in.

On the Linux preparation host, after permission to use that host:

```text
python3 peers.py --roster actual-roster.json --endpoint CURRENT_DNS:51820 --out PRIVATE_UNUSED_DIRECTORY
```

This enrolls only the listed device counts. Keep private outputs outside OneDrive/shared source. Existing 50-team peer bundles remain unchanged. The new upper bounds are locally checked, not evidence of 110-team live capacity. The separate synthetic scoring benchmark intentionally remains capped at its previously tested 50 teams until a larger run is approved.

## Container plans

`workspaces.py` reads the roster and an organizer-approved service manifest. Each real image must already be loaded and specified by its full SHA-256 ID; placeholders and mutable tags are rejected. `examples/services.example.json` intentionally cannot deploy until the author supplies a real image ID.

Example placement for 70 active teams:

```text
python3 workspaces.py --roster actual-roster.json --services services.json --host challenge-a --first-team 1 --last-team 35 --out UNUSED_DIRECTORY_A
python3 workspaces.py --roster actual-roster.json --services services.json --host challenge-b --first-team 36 --last-team 70 --out UNUSED_DIRECTORY_B
```

These commands write files only. Each team/service gets its own source/data volumes, fixed address, non-root UID/GID 1000, required `runsc` runtime, read-only root filesystem, dropped capabilities and CPU/RAM/PID/log ceilings. No host port is published, no image is pulled, and no application volume is created implicitly. Source and data volumes must be initialized by the organizer, with tested persistent storage limits. CPU/RAM values in examples are provisional ceilings, not capacity measurements.

The game network is explicitly external and must be configured separately. The earlier single-host diagnostic gateway is not a completed multi-host router: cross-host routes, VPN source identity, application-to-host/metadata/backend restrictions and management reachability need their own approved setup and tests.

## Bounded storage and boot gate

New output includes `storage-plan.json` and the storage module. Defaults reserve
64 MiB source + 128 MiB data per team/service with finite inode counts; service
authors must supply measured requirements. See [storage](STORAGE.md).

New access policies set `storage_required: true`; broker operations verify the
selected mounted source/data pair before application access. Docker restart is
`no` so a host reboot cannot automatically start these new containers before the
organizer attaches/verifies their storage. A generated systemd template now runs `startup.py` after Docker, attaches/verifies
existing storage, then starts only declared team containers. Its three-team real
reboot passed; final-host installation and real-service validation remain required.
The [disk pilot](pilot/STORAGE_PILOT.md) passed all eight Linux/gVisor checks.
Disk-backed SSH passed 19 checkpoints/six resets and real three-team reboot
activation passed seven checks. Final participant/WAN access, real-service recovery
and event volume scale remain pending.
The old frozen RAM fixture and its evidence are unchanged.

## Team access

Intended participant commands, after enrollment and installation:

```text
ssh -t silverhill-team070@ACCESS_HOST shell notes
ssh silverhill-team070@ACCESS_HOST logs notes
ssh silverhill-team070@ACCESS_HOST status notes
ssh silverhill-team070@ACCESS_HOST start notes
ssh silverhill-team070@ACCESS_HOST stop notes
ssh silverhill-team070@ACCESS_HOST restart notes
ssh silverhill-team070@ACCESS_HOST reset-source notes
```

`reset-source` discards current code edits and restores the frozen starter source. It is not a history of previous patches. Application data is mounted separately and is never mounted into the reset helper. Real data/flag retention still needs testing with each real service. File editing is inside the container shell; SFTP, browser editing, per-member attribution and a management portal are not implemented.

`ssh_gate.py` accepts only these two-word commands; it never runs participant text through a host shell. The root-owned broker derives the team from sudo's actual calling account (`silverhill-teamNNN`), not from a participant-supplied team/container/path. Its policy fixes the service/container/image/volume mapping. It checks the actual Docker runtime, user, capabilities, mounts, networks and resource settings before allowing an operation. Missing gVisor, changed ownership or unsafe mounts cause refusal. Restart/reset operations are serialized per host and rate-limited per team/service.

Generated policies start with `participant_access_enabled: false`. Do not enable them or distribute keys until the pilot and remaining isolation/storage/network gates pass. Files in `templates/sshd-team-access.conf` and `sudoers-team-access` are review templates, not installed configuration. The production paths `/opt/silverhill` and `/etc/ssh/silverhill` must be root-owned/non-writable by teams. Validate effective SSH configuration and sudoers before use. Individual members can have separate public keys authorized to their team account; the keys and accounts have not been created or enrolled here.

## Completed private pilot and remaining gates

Start/stop were added on 5 November with offline boundary coverage. New policies
set `service_control_enabled: false`; historical policies without that flag also
refuse them. Enable only after an approved live validation. These operations use
the same exact-team target, container restrictions, storage/network verification,
host lock and 15-second cooldown. They do not create containers, pull images or
mount new storage. Resetting an already-stopped service leaves it stopped.
The shared source workspace and wrapper are now locally implemented. New real
SSH and native production controls remain open; named-service SSH stays compatible.
See [platform migration preparation](../docs/CLOUD_PORTABILITY.md) before ARM use.

The [corrected reset validation](pilot/RESET_VALIDATION.md) passed 13 checkpoints
and all six resets on 2 November: three authenticated teams, two cycles, real
SSH/gVisor, starter restored, source edits removed, data retained and logs working.
[Report](evidence/reset-validation-20261102-1-report.json): no operation/cleanup
errors; ten original containers preserved. Organizer copied the report and
confirmed EC2 Stopped. Earlier failed diagnostics and the PID comparison remain
recorded in the root checklist; they led to the finite helper ceiling of 64.

The fixture used 64 MiB temporary RAM storage and a loopback-only SSH listener.
This verifies retention across container restart/reset, not persistent disk quotas,
host-reboot recovery or real challenge/checker compatibility. Final accounts and
keys have not been enrolled. Subsequent disk-backed SSH, controlled reboot and
reset-fault runs are recorded in the checklist. Actual PTY/direct/remote TCP,
four unsafe-container refusals and interrupted/timeout helper recovery now pass
within that fixture scope. Remaining gates include real-service storage/recovery,
other forwarding mechanisms, missing-runtime registration, final routing and
compromised-service egress limits.

The organizer delegates routine bounded work, including instance start via the
existing signed-in console and remote commands using the existing key. Ask before
significant spending, expanding the setup or billing changes. Keep AWS stopped
during preparation; the completed disk pilot had a five-minute command and
ten-minute poweroff deadline, with no automatic retry or extension.

## Reset failure handling

The broker creates a named, labelled reset helper before starting it. The helper
receives only the team's source volume, the read-only starter and the read-only
reset script; application data stays unmounted. The application stops before the
helper starts. Completion, helper failure, timeout and catchable interruption all
remove the verified helper and confirm absence before application restart.

A hard-killed broker cannot run cleanup: the application remains stopped and the
next locked restart/reset recovers its target's leftover helper. The global lock
prevents overlapping mutations; the existing per-target cooldown remains active.
Removal checks helper name, immutable ID, pinned image and target ownership.
Unknown ownership or Docker/cleanup errors refuse recovery instead of starting
an app alongside an uncertain source writer. A failed reset may leave partial
source; a later successful reset restores the starter. See the focused
[fault pilot](pilot/ACCESS_FAULTS.md) and checklist A11/A12 for executed scope.

## Guarded networking in new plans

New output requires `network_guard.py`, `network-spec.json` and an installed
root-owned `network-state.json`. Prepare the owned internal bridge and filtering
prerequisites before installing its allowlist. Specify the final checker sources;
an empty checker list supports host checking only. Startup verifies/restores fully
absent owned rules before Compose and the broker checks them before access.
Changed/partial rules or missing prerequisites refuse operations. Containers use
loopback-only DNS upstream and runtime checks reject changes. See
[network guard operations](NETWORK_GUARD.md); guarded actual reboot, external
devices, final routes and dynamic DNS still require evidence. Older frozen pilots
retain their historical policies; they are not final participant deployments.

## Local validation

```text
python -B -m unittest discover -s infra/tests -v
```

These tests use synthetic enrollment and mocked Docker/key generation: they include historical 70-team/144-device cases plus 110-team/233-device onboarding, six-service planning and the 250-team ceiling, six-device enrollment, separate storage, input/ownership/runtime guards, disabled-by-default access, source reset/data separation and restart rate limiting. They do not validate real SSH/sudo/gVisor, host firewall, disk quotas, or live multi-host behaviour.

Design references: [gVisor Docker setup](https://gvisor.dev/docs/user_guide/quick_start/docker/), [OpenSSH forced commands and key restrictions](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT).
