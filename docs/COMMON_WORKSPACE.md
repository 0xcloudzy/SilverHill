# Common team workspace

Implemented locally on 6 November. Native ARM64/gVisor files, persistence,
production control transport, service actions and reset-fault recovery have now
passed within their recorded two-team pilot scope. On 7 November the real
loopback SSH pilot passed four checks: authenticated common shells, rejection of
wrong-team/host/forwarding requests, scoped source edits with stopped-app shell
access, and source reset retaining application data. Temporary access and
configuration were removed, all 46 stopped originals preserved and zero
containers left running.

[Native SSH evidence](../infra/evidence/azure-arm-common-ssh-20261107-1.json).
External participant VPN/network, complete scored gameplay and final six-service
fleet acceptance remain open. This is not an event-capacity certification.

## Participant experience

After importing the assigned VPN profile and preparing the supplied team key:

```text
ssh -F ssh_config -t silverhill-team
```

The forced-command parser chooses the assigned team's common workspace. It does
not open a host shell. The working directory is `/workspace/challenges`:

```text
alpha/
beta/
```

Real folders use the assigned challenge slugs, for example `secretbin`. Each
folder mounts that team's existing editable source volume. An edit is therefore
visible to the matching application; it does not affect another team or service.
Application data stays in the separate application container's `/data` volume.
The source-only workspace does not mount it. `vi` is included for source editing.

```sh
cd secretbin
vi server.py
silverhill status secretbin
silverhill start secretbin
silverhill stop secretbin
silverhill restart secretbin
silverhill logs secretbin
silverhill reset-source secretbin
```

The workspace remains usable when applications stop. It has no general network
access; participants run their attack tools on their own laptops against the
approved VPN targets. No Docker daemon or Docker client credentials are provided
inside the participant workspace.

## Control boundary

`workspace_control.py` runs as an organizer-owned Linux service. Each team gets
one different Unix socket. Only that socket's directory is mounted read-only in
its workspace. This is a narrow SilverHill command protocol, not the Docker API.
The host socket parent is root-only; its per-team directory is root-owned and not
team-writable, and the socket is mode 0600 for container UID 1000. Participants
cannot discover another team's endpoint through their filesystem or network.

The listener supplies team identity. Requests contain only an allowed action and
an assigned service slug: no shell, team ID, host path or Docker options. Requests
are bounded to 128 bytes. There are at most four active workers globally and one
per team, with a one-second admission interval. Worker output is capped at 8 KiB,
operation time is bounded, and service mutations retain the existing host lock
and 15-second cooldown. Status/logs are also scoped to the team's application.

A trusted worker calls the existing broker, which revalidates image/container
ownership, required gVisor restrictions, bounded storage and network guard.
There is no production fallback to runc. The local fixture uses a separate
organizer-only runc adapter; it does not certify the production worker path.

The native pilot must also verify gVisor's host Unix-socket transport. Its default
does not permit opening host sockets; mounting the directory alone is not proof
that this transport works. New workspace generation/validation now requires the
separate `runsc-workspace` entry with only `--host-uds=open`; application containers
retain the unmodified `runsc` entry. Common-shell entry/startup verify the root-owned
runtime configuration, pinned binary release and loaded registration. The backed-up
installer is prepared locally but has not yet run on the destination. Do not
enable host-socket access globally. See [runtime change](../infra/WORKSPACE_RUNTIME.md).

For the installed release-20261102.0 CLI, use `runsc flags` to list global
runtime options. `runsc --help` shows command help and its filtered output did
not show host-UDS settings in the organizer's inspection. The actual Docker
configuration currently has default runc and `/usr/bin/runsc` without runtime
arguments. Corrected flag inspection confirmed the supported host-UDS option.
The separate control entry remains an uninstalled change.

The shell has its own pinned image, UID/GID 1000, read-only root, dropped
capabilities, no host namespaces/devices/ports, a network mode of `none`, and fixed
128 MiB / 0.25 CPU / 64-PID ceilings. Its writable mounts contain only its team's
source folders and a 16 MiB temporary directory. The scoped control directory is
the only allowed host bind mount. Both unexpected host mounts and extra source
mounts are refused.

Source reset temporarily pauses the common workspace to prevent concurrent
source writers. It restores source using the existing isolated helper, then
resumes the workspace; application data remains unmounted in the reset helper.
A root-only journal records the exact paused container ID. A later locked
operation can recover an owned paused workspace. Changed IDs or uncertain pause
completion cause refusal and preserve the journal for organizer review. This
path is covered offline; native gVisor pause/reset recovery is still a release
gate. Ordinary service restart does not pause the common workspace.

## Organizer preparation

These commands describe a future approved Linux installation. They do not
authorize Azure access or make existing workloads disposable.

1. Build a workspace image using `build_workspace.py`, which sends only the
   public client to a temporary build context. Supply the pinned official Python
   and BusyBox manifests for the chosen architecture. Both amd64 and arm64 images
   were built locally; only amd64 has local execution evidence.
2. Generate the existing service plan with the additional `--workspace-image`
   argument, using the image's verified ID on the destination Docker store.
   `workspace-compose.yaml` is separate from the application Compose project.
   All participant/control access flags remain false by default.
3. Install the reviewed root-owned helpers, provision bounded source/data storage,
   seed the exact frozen author releases, and verify the network guard. Neither
   common-shell startup nor Docker volume creation replaces release seeding.
4. `startup.py prepare --project /opt/silverhill` verifies/attaches storage and
   networking, then creates application containers without starting them. It
   refuses to stop already-running applications. The existing `start` action still
   deliberately starts the applications; `stop` affects only applications.
5. In the approved bounded pilot, validate native image identity/runtime, install
   the restricted SSH entry, review the three access flags, launch the root control
   service and its sockets, then run `workspace_boot.py start --project /opt/silverhill`.
   This starts only the common shells and never starts application services.
   The control service snapshots policy; restart it deliberately after policy
   changes rather than expecting a silent live reload.
6. Test real SSH, service controls, stopped-state behavior, source reset with
   concurrent editing, stale-pause recovery, revocation and final network rules.
   Only then distribute new packages with `team_packages.py --common-workspace`.
   Existing packages and their credentials are not rewritten.

The final initial service state, shared setup period and scoring start still
need to be frozen in the published rules. Source-only common shells add resource
overhead: measure it with final services and gVisor before selecting event size.
Do not treat summed per-container CPU ceilings as a measured CPU requirement.

## Evidence and remaining rehearsal

The 7 November native files/persistence pilot passed all seven checkpoints,
preserved the original stopped-container inventory and reported no cleanup errors.
Its 256-MiB bounded store and synthetic data remain for later stages. See
[native evidence](../infra/evidence/azure-arm-workspace-files-20261107.json).
That files-only result does not exercise in-shell controls; subsequent transport
and real-worker results are recorded below. Actual SSH and full participant game
acceptance remain open. Client-help execution is not a control-socket test.

The separate workspace runtime has now been registered by the organizer, with
46 originals preserved/stopped. The subsequent [native transport probe](../infra/pilot/NATIVE_CONTROL_TRANSPORT.md)
uses source/data-free containers and synthetic status replies. The first run
failed before connect because the probe assumed a forbidden metadata lookup
would return false instead of PermissionError. Cleanup passed. The corrected
probe preserves strict assigned-socket failure.
The second attempt reached socket connect but was denied. Private umask 077
filters mkdir 0711 to 0700; this was reproduced in both listener implementations
locally and corrected with an explicit chmod on new team directories. Parent
directories remain 0700 and assigned UID1000 sockets remain 0600. Entry now checks
the team directory is exactly 0711. Revision 3 has now passed all four native
transport checks with synthetic status replies, retained container restrictions,
empty failure/cleanup arrays, originals preserved, storage unchanged and zero
containers running. [Transport evidence](../infra/evidence/azure-arm-native-transport-20261107-3.json).
That transport result alone does not establish production service actions or
live reset/pause; their later passes are recorded below. Actual common-shell
SSH and participant gameplay remain open.
The [real native service-worker pilot](../infra/pilot/NATIVE_SERVICE_CONTROLS.md)
uses temporary fresh canonical paths,
real workers and a config-only root-default helper image without changing the
non-root application/workspace contract. Its clean reset must visibly pause and
resume the workspace while preserving data. Interrupted-reset recovery and
participant SSH/VPN/gameplay remain separate. The initial native run failed at
the helper launcher before service checks, with original inventory restored,
temporary configuration removed and zero running containers. Revision 2 corrects
argument forwarding; actual local child execution/argument/failure tests pass.
The subsequent revision-2 run passed all six native functional checks, including
real service actions and observed clean reset pause/resume with retained data.
It failed controller drain/cleanup; zero containers run, originals are preserved,
and temporary configuration was retained for review. [Evidence](../infra/evidence/azure-arm-service-controls-20261107-2.json).
The stop-flag correction passes real local SIGTERM tests. [Targeted recovery](../infra/pilot/SERVICE_CONTROL_RECOVERY.md)
subsequently passed on the native host: backup saved, all 46 stopped originals
preserved, zero containers running and temporary configuration removed, with
source/data volumes and images untouched. [Recovery evidence](../infra/evidence/azure-arm-service-control-recovery-20261107-1.json).
The subsequent native patched-controller idle/in-flight-request shutdown check
passed with zero exit codes, clean socket removal and unchanged stopped inventory.
[Shutdown evidence](../infra/evidence/azure-arm-control-shutdown-20261107-1.json).
The [native reset-fault package](../infra/pilot/NATIVE_RESET_FAULTS.md) subsequently
passed six checks: cooldown/excess-request rejection plus error, timeout, TERM
and directly owned-worker KILL recovery. Failed resets left the application
stopped; explicit reset/start restored source and retained both teams' data.
Failures/cleanup errors are empty; original inventory is preserved, zero
containers run and temporary configuration is removed. [Native fault evidence](../infra/evidence/azure-arm-reset-faults-20261107-1.json).
[Failure policy](FAILURE_BEHAVIOR.md). The separate B27 RPC-parent inherited-pipe
case also passed with a 0.059-second error response and complete recovery/cleanup.
Common-shell SSH/VPN/gameplay remain open. The completed shutdown archive
remains unchanged.
The B27 inherited-pipe issue is now fixed and its
[single native test](../infra/pilot/NATIVE_RPC_PIPE.md) passed.
The current offline suite has 229 tests: all pass on Linux/root; 210 pass and 19
Linux/root-specific cases skip on Windows.

At the local wiring checkpoint, 133 offline tests passed on Windows and Ubuntu WSL.
The two-team/two-service local workspace fixture passed five checkpoints:
source visibility, matching-team edit propagation, usable workspace while apps
are stopped, start/restart with retained data, and host/Docker/control refusals.
Cleanup was empty and the nine pre-existing local containers were preserved.
Earlier fixture setup failures are retained privately, including permission-order
and adapter errors; they are not relabelled passes.

The separate local SecretBin wiring diagnostic passed five checkpoints: fresh
engine setup, real checker/flag placement, accepted source-team submission,
public scoreboard offense change, and later successful checks/history after a
defensive patch. It used an organizer-reconstructed engine flag, not a participant
attack. One DOWN check during application restart was retained; the next round
passed. A real participant solve over VPN/SSH remains open.


8 November gateway integration preparation: the native common SSH/SFTP and
separate encrypted-peer scopes have passed. Actual gateway startup/stop and real
relay bytes now pass a local kernel component check; the
[native lifecycle package](../infra/pilot/NATIVE_GATEWAY_LIFECYCLE.md)
now passes all three native checks with clean restoration. Full combined VPN/workspace/game acceptance,
external devices and the aggregate connection/memory budget remain open. The
current Linux/root offline suite passes all 349 tests.
