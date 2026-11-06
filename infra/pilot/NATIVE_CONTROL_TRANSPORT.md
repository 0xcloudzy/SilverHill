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

The first destination attempt failed before connecting, when `pathlib.exists()`
raised PermissionError on an unassigned nested path. It passed no transport
checks, preserved all original containers and cleaned up to zero running.
[Failure evidence](../evidence/azure-arm-native-transport-20261107-1.json).
Revision 2 treats that foreign-path denial as inaccessible while still requiring
the assigned socket to connect successfully. It reached connect and failed with
EACCES; cleanup again passed, with no storage modification and zero containers
running. [Second failure](../evidence/azure-arm-native-transport-20261107-2.json).

Revision 3 fixes a reproduced code-level cause: process umask 077 turns
`mkdir(mode=0711)` into 0700. The probe and production listener now explicitly
chmod only their newly created root-owned team directories to 0711. This grants
traversal, not listing or writing, to UID1000. Private parents stay 0700 and socket
files stay UID1000/mode 0600; other teams' directories are not mounted. Workspace
entry now refuses an unexpected directory mode. No existing VM directories,
Docker settings or runtime permissions are changed by this probe.

Two Linux regressions failed before and pass after the correction under umask
077. A separate real Linux UID1000 directory-FD probe demonstrates denial before
and successful connect afterward, with parent/socket restrictions retained. All
167 tests pass on Linux; 164 pass and three Linux-only tests skip on Windows.
The organizer-run revision 3 now passed all four native Azure/gVisor transport
checks. Failures and cleanup errors were empty; originals were preserved,
storage was unchanged and zero containers remained running.
[Passed report](../evidence/azure-arm-native-transport-20261107-3.json).
This accepts only the stated synthetic-worker transport scope. Production
daemon/worker service actions, rate-limit acceptance, live pause/reset, actual
common-shell SSH, VPN and gameplay remain separate stages. Do not rerun this
completed transport probe as a substitute for those stages.
See [Python mkdir/umask semantics](https://docs.python.org/3/library/os.html#os.mkdir).

The private transfer archive contains only `native_control_transport.py`,
`workspace_runtime.py` and `workspace_control.py`. Verify the supplied archive
checksum before extracting into a fresh organizer setup directory. Run:

```sh
sudo python3 -I "$HOME/silverhill/setup/native-control-transport-20261107-3/native_control_transport.py" \
  --expected-host hack0n2025-vm --apply
```

Without `--apply`, it checks the host/runtime/image/inventory and starts nothing.
Success is `passed-transport-only`; production access stays disabled. Paste the
whole result including cleanup fields before the next deployment step.
