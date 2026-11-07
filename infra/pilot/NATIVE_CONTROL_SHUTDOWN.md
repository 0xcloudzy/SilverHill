# Native controller shutdown check

This closes B21 after the successful targeted cleanup recovery. It
does not repeat application start/stop/reset tests or install persistent access.
Organizer-supplied native execution **passed**: idle exit in 1.057 seconds and
in-flight disabled-request drain in 1.068 seconds, both normal exit zero with
socket trees removed, no forced termination and empty failures/cleanup errors.
All 46 originals remain stopped/preserved and zero containers run.
[Native result](../evidence/azure-arm-control-shutdown-20261107-1.json).
Do not repeat this completed check. Real service-worker reset faults and request
limits are next; SSH/VPN/gameplay are still separate.
The later [reset-fault package](NATIVE_RESET_FAULTS.md) includes an explicit
worker-error-reporting improvement. Current standalone source pins follow that
revision; the completed version-1 archive, its hashes and native result remain
unchanged. No repeat of this shutdown check is required for that message change.

## Scope and limits

- Require Linux ARM64, root and hostname `hack0n2025-vm`; refuse changed code,
  existing canonical deployment/control paths or any running containers.
- Snapshot the 46 stopped container IDs and verify the same stopped inventory
  afterward. Docker is used only for two forms of `ps` query.
- Copy three frozen public infrastructure modules into a new root-only report
  directory. Load the real production controller, broker trust checks and
  workspace selector. Relocate only its policy/socket paths; do not replace
  its signal handlers, selector loop or response parser.
- Disable participant, workspace and service actions. The workspace image ID is
  a frozen policy identifier only; no image/container/storage operation occurs.
- Run two short host-Python cases: idle SIGTERM; then repeated SIGTERM while a
  real request waits for EOF. The latter must finish with the explicit disabled
  response. A marker observes entry without replacing the request behavior.
- Require normal exit code zero and automatic removal of each socket tree.
  Timeout, forced kill, wrong response or residual state is a failure.
- Each controller has its own eight-second terminating alarm, four CPU-seconds,
  256-MiB address-space ceiling and 64-file limit. The driver work has a 60-second
  alarm; final inventory queries have their own 15-second timeouts. Only the
  driver's own child process can be signalled, never a discovered/shared PID.

No challenge containers, volumes, images, Docker settings, VPN, network rules or
VM power/size are changed. The check is host-controller shutdown acceptance,
not a new gVisor-container, service-worker/reset-fault, SSH or game acceptance run.

## Files and outcome

Package: `native-control-shutdown-20261107-1.tar.gz`, containing one enclosing
directory with the driver and exactly three frozen infrastructure helpers.
No challenge source, author material or credentials are included.

Archive SHA256:

```text
c574333ec51d062009fbb66460224e53b61cf6bff7ba54a2dfdff12dab897545
```

[Local preparation evidence](../evidence/native-control-shutdown-preparation-20261107.json).

Reports, code snapshots and bounded logs stay under:

```text
/opt/silverhill-pilots/arm-workspace-20261107/reports/native-shutdown-TOKEN/
```

Active socket trees exist only briefly under `/run/sh-stop-TOKEN-idle` and
`/run/sh-stop-TOKEN-drain`; success requires both absent afterward. Retained
report/code files are private diagnostic records, not an installed service.
If a run fails, preserve residual state and output for review; do not broadly
delete socket directories or rerun the old service-control pilot.

Success is `passed-native-controller-shutdown`, two normal-exit checks, empty
`failures`/`cleanup_errors`, `original_inventory_preserved: true`, 46 stopped
containers and `zero_running_containers: true`. Record this separately from the
original failed-cleanup pilot and the completed targeted recovery.

## Original organizer execution — completed, reference only

Upload the frozen package to `~/silverhill/artifacts/`, verify the supplied
archive SHA256, refuse an existing extraction directory, then extract into
`~/silverhill/setup/`. Run:

```sh
sudo python3 -I -B \
  "$HOME/silverhill/setup/native-control-shutdown-20261107-1/native_control_shutdown.py" \
  --expected-host hack0n2025-vm --apply
```

Omit `--apply` for a preflight without starting the controller. Send the full
output and report path afterward. No direct Azure session is needed by local
tooling to prepare this package; native success must come from this host run.

## Local validation

Ten new tests cover exact code hashes, disabled access, read-only Docker query
scope, existing-path preservation, host refusal, real main/handler shutdown,
normal reports, visible failure for a broken loop and the independent deadline.
The full suite passes 201 tests on local Linux/root. On Windows, 191 pass and
10 Linux/root-specific cases skip. Those local results did not close B21; the
subsequent native result linked above does.
