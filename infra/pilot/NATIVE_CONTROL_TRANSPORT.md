# Native workspace control transport probe

Prerequisite: the organizer-run runtime installer reported
`registered-not-transport-tested`. This probe uses the already-loaded ARM64
workspace image and `runsc-workspace` entry. It downloads nothing and changes no
Docker settings, cloud rules, accounts, VPN or production policy.

## What will run

- Two disposable source-free workspace containers use `runsc-workspace`.
- One disposable comparison container uses ordinary application `runsc`.
- Each container has network `none`, UID/GID 1000, a read-only root, dropped
  capabilities, no-new-privileges, 128 MiB memory, 0.25 CPU and 64 PID limits.
- Each sees one assigned read-only socket directory. There are no source/data
  volume mounts, Docker socket, credentials or published ports.
- A temporary host Unix-socket listener calls the frozen production request
  handler/parser. Its worker only returns synthetic team-specific status text;
  it cannot operate on a service or call the Docker API.

The probe checks both workspace connections, the image's actual `silverhill`
client, listener-assigned team identity, rejection of a team override, an
unassigned service, injection-shaped/multiple/oversized requests, recovery after
rejection, and refusal of the same mounted socket by ordinary `runsc`.

This is not production daemon dispatch/rate limiting, actual service control,
live pause/reset, common SSH, VPN, flag/checker or gameplay acceptance. Real
service actions are a later test; synthetic replies establish transport only.

## Time and cleanup

The runner has a 180-second test alarm. Each guest idle process exits after
240 seconds even if the organizer process disappears. Cleanup uses the exact
random token, expected name and frozen image before removing a container. It
checks that the original stopped inventory is restored and no containers run.
It removes only its own recorded socket files/directories, retaining a private
report and frozen code under:

`/opt/silverhill-pilots/arm-workspace-20261107/reports/native-transport-.../`

Normal exceptions, terminal disconnect signals and the alarm trigger cleanup.
An uncatchable host/process failure can still require manual review; this probe
does not shut down the shared Azure VM. Keep any failure report and do not repeat
or remove unrelated containers to force a pass.

## Transfer and execute

The private transfer archive contains only `native_control_transport.py`,
`workspace_runtime.py` and `workspace_control.py`. Verify the supplied archive
checksum before extracting into a fresh organizer setup directory. Run:

```sh
sudo python3 -I "$HOME/silverhill/setup/native-control-transport-20261107/native_control_transport.py" \
  --expected-host hack0n2025-vm --apply
```

Without `--apply`, it checks the host/runtime/image/inventory and starts nothing.
Success is `passed-transport-only`; production access stays disabled. Paste the
whole result including cleanup fields before the next deployment step.
