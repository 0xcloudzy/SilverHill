# Workspace-only local control connection

The destination's `runsc flags` output confirms host-UDS values
`none|open|create|all`, default `none`. Existing Docker configuration has default
runc and one `/usr/bin/runsc` entry without extra arguments. The deprecated
`fsgofer-host-uds` option is not used.

## Exact proposed change

`workspace_runtime.py --apply` adds just this named entry under `runtimes`:

```json
"runsc-workspace": {
  "path": "/usr/bin/runsc",
  "runtimeArgs": ["--host-uds=open"]
}
```

The existing application `runsc` entry and default runc remain unchanged. Only
workspace containers select the new name. `open` permits connecting to host Unix
sockets visible through their mounts; it does not grant host-socket creation.
The workspace retains only its own source mounts and its assigned read-only
control directory, with no Docker socket, general network or host shell.

New common-workspace generation and container validation require
`runsc-workspace`; application generation still requires `runsc`. Startup and
common-shell entry verify the root-owned configuration, exact alias arguments,
binary ownership/release and loaded Docker registration. Access flags remain
disabled. No existing generated/deployed policy is rewritten automatically.

## Installer behavior

The standalone installer requires the expected ARM64 host, root session, reviewed
release-20261102.0, supported flags, unchanged application/default settings,
no existing workspace entry and zero running containers. Without `--apply`, it
only displays the proposed addition.

With `--apply`, it saves the original bytes, proposal, installer and report in a
new root-only `/var/backups/silverhill/workspace-runtime-.../` folder. It validates
the candidate with dockerd, serializes its own config writers through a protected
lock, atomically writes daemon.json and **reloads** Docker. It never restarts the
daemon, installs packages, downloads images, starts containers, changes cloud
networking, creates users or enables participant access. It verifies registration,
the unchanged default/application profiles, original container IDs and zero
running containers.

On a write/reload/verification failure it attempts to restore the exact original
bytes and reload, provided another administrator has not changed the config in
the meantime. Concurrent config changes are preserved for review; failed or
interrupted rollback is reported. Keep the backup and share errors before retrying.

Eight new configuration/registration/host/rollback tests plus the common-shell
registration gate bring the full suite to 156 passing tests on Windows and Ubuntu
WSL. A separate local Linux atomic write/restore test preserved exact bytes, modes
and cleaned temporary files. Organizer-supplied output now confirms destination
registration, preserved application/default profiles, all 46 original containers
and zero running containers. The private backup is
`/var/backups/silverhill/workspace-runtime-20261106T195706627526Z`.
[Registration evidence](evidence/azure-arm-workspace-runtime-20261107.json).
The subsequent revision-3 native probe now passed all four transport checkpoints,
including both assigned endpoints/packaged clients, request rejection/recovery,
ordinary application runsc refusal and retained restrictions, with clean removal
and zero running containers. [Transport evidence](evidence/azure-arm-native-transport-20261107-3.json).
Its worker emits synthetic status replies; production service actions are not
verified by that transport result. A later real-worker run passed six functional
checks, then failed controller drain/cleanup; [targeted recovery](pilot/SERVICE_CONTROL_RECOVERY.md)
subsequently passed with clean temporary state and all 46 stopped originals
preserved. Native patched-controller idle/in-flight-request shutdown now passed
with clean socket removal and no forced termination.
Common-shell SSH is separate.

## Manual use

Copy the reviewed standalone script into the organizer's `~/silverhill/setup/`,
verify its supplied checksum, then run:

```sh
sudo python3 -I "$HOME/silverhill/setup/workspace_runtime_20261107.py" \
  --expected-host REVIEWED_HOSTNAME --apply
```

Installer success reports `registered-not-transport-tested`. The separate native
transport probe has since passed its assigned-socket, application-refusal and
invalid-request cases. It mounted no source/data. Later real service-control and
live clean-reset functional checks passed, but controller cleanup failed. Targeted
state recovery and native patched-controller idle/in-flight-request shutdown
have now passed. Scoped native reset faults/request limits subsequently passed
with complete cleanup. B27 RPC-parent pipe recovery also passed; SSH acceptance
remains open.
The installer and transport probe need not be repeated.

Sources: [gVisor release flags](https://raw.githubusercontent.com/google/gvisor/release-20261102.0/runsc/config/flags.go),
[HostUDS semantics](https://raw.githubusercontent.com/google/gvisor/release-20261102.0/runsc/config/config.go),
[Docker runtime configuration](https://docs.docker.com/reference/cli/dockerd/#configure-runtimes-using-daemonjson).
