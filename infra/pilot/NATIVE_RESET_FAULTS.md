# Native reset faults and request limits

Organizer-run native execution **passed**: all six checks and four fault cases,
with empty failures/cleanup errors, preserved original inventory, zero running
containers and temporary configuration removed. The preflight confirmed all 46
originals stopped. [Native evidence](../evidence/azure-arm-reset-faults-20261107-1.json).
Do not repeat this completed package. The separate B27 RPC-parent inherited-pipe
case has now also passed; common SSH is next. Shutdown, transport and ordinary
clean-reset tests stay completed.

## What this tests

Use the existing two-team pilot store, frozen ARM64 images and verified
root-default reset image. No new image is built. Two applications and two
source-only workspaces run on `network=none` with the existing gVisor/resource
profiles. Source must initially be the frozen starter; existing edits cause
refusal rather than replacement. Existing application data is retained.

The production broker/controller remains real. Only the disposable reset helper
gets a clearly declared diagnostic prefix before the exact frozen production
helper body. When a root-owned mode file is present, it appends one bounded
comment to the pilot source and then triggers an expected error or bounded wait.
It never mounts or writes application data. Removing the mode file makes the
same helper execute the original source-restoration code for explicit recovery.
This diagnostic prefix is not an event deployment feature or a silent fallback.

The run checks:

1. A real second mutation inside the unchanged 15-second cooldown is rejected
   without stopping the application. Timestamps are never edited.
2. Exactly one extra same-team request is refused while a harmless request is
   held open; that valid request and the next status still work. This is not a
   packet flood or a DoS/load test.
3. An explicit helper error leaves the app stopped and exposes partial source.
4. A real 60-second attach timeout cleans the helper and leaves the app stopped.
5. SIGTERM of the verified controller-owned reset worker performs cleanup and
   recovers its workspace pause, while keeping the app stopped.
6. SIGKILL of a directly launched, owned production reset worker leaves a live
   identifiable helper and paused workspace/journal. The next explicit reset
   removes that helper and recovers the pause before restoring source. A private
   file captures worker output so an inherited RPC pipe cannot delay this check.

After each fault, verify the other team's data/source, remove the known mode
file and explicitly reset the affected source. Recovery of a stopped service must
keep it stopped; only a separate later `start` brings it back. Re-login and read
both teams' saved pastes afterward. The hard-kill case also verifies the recorded
attach client has exited, without signalling an arbitrary discovered process.

The direct-worker hard-kill case does not establish RPC-parent behavior when
a surviving attach descendant holds the response pipe open. That separate
deadline/descendant-drain/recovery acceptance remains B27 in the master checklist.
Successful execution of this package does not close that additional gate.

## Boundaries and cleanup

- Require root, ARM64, `hack0n2025-vm`, frozen hashes/images, verified bounded
  storage, fresh canonical paths and exactly 46 stopped originals.
- Signal only an exact command/direct-parent/start-time-verified diagnostic
  worker through a Linux pidfd. No reusable-PID fallback or arbitrary PID kill.
- Main test work has an eight-minute deadline. The controller has its own
  seven-minute terminating alarm, application/workspace fixtures have ten-minute
  lifetimes, and reset helpers retain their 90-second supervisor. Docker calls,
  RPCs, operation cooldowns and cleanup waits are separately bounded. The real
  timeout case intentionally takes at least a minute.
- Stop/drain the controller and owned worker; remove only identifiable pilot
  helpers/applications/workspaces, then unchanged owned temporary code/config.
  Verify the original stopped inventory, zero running containers and storage.
- Retain reports, code snapshots and the bounded pilot filesystems. If a fault
  run fails before recovery, partial pilot source may remain for review. Do not
  automatically overwrite it, retry blindly or label failed cleanup successful.

No original container/image/data deletion, image build, Docker configuration,
VPN/security-rule, provider billing/size or VM power change is included. This
does not test SSH/VPN, routed egress controls, scoring or participant gameplay.

## Frozen package and local validation

Package: `native-reset-faults-20261107-1.tar.gz` (35,777 bytes).

```text
f338a6f6bfdb5822f8e1cdcf6f6be4bd806d6e2bcdc2d589a197628e31489118
```

It contains the driver, the previously reviewed pilot harness, seven public
infrastructure helpers and an exact helper manifest. It contains no challenge
source, solutions, participant credentials or cloud keys.

Local Linux/root: **218 tests pass**. Windows: **204 pass, 14 skip**. New tests
cover declared partial-source faults, changed-input refusal, exact worker
selection, real owned-child pidfd signalling, leftover-client refusal, real
listener rejection/recovery and visible killed-worker errors. At preparation,
the full native Docker/gVisor fault sequence had not been executed. The later
organizer-run Azure result linked above now establishes its stated native scope.

[Preparation evidence](../evidence/native-reset-faults-preparation-20261107.json).

## Original organizer execution — completed, reference only

In a separate Windows PowerShell window:

```powershell
scp "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-reset-faults-20261107-1\native-reset-faults-20261107-1.tar.gz" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Then in the existing Azure SSH terminal:

```sh
(
set -eu
umask 077
cd "$HOME/silverhill/artifacts"

printf '%s  %s\n' \
  'f338a6f6bfdb5822f8e1cdcf6f6be4bd806d6e2bcdc2d589a197628e31489118' \
  'native-reset-faults-20261107-1.tar.gz' | sha256sum -c -

test ! -e "$HOME/silverhill/setup/native-reset-faults-20261107-1"
test ! -L "$HOME/silverhill/setup/native-reset-faults-20261107-1"

tar -xzf native-reset-faults-20261107-1.tar.gz \
  -C "$HOME/silverhill/setup"

sudo python3 -I -B \
  "$HOME/silverhill/setup/native-reset-faults-20261107-1/native_reset_faults.py" \
  --expected-host hack0n2025-vm --apply
)
```

Omit `--apply` for read-only preflight. Success requires
`passed-native-reset-faults-and-cooldown`, six passed checks, four fault results,
empty failures/cleanup errors, preserved original inventory, zero running
containers and `temporary_configuration_removed: true`. Keep the complete output
and report under `.../reports/native-reset-faults-TOKEN/report.json`.

The separately accepted shutdown/recovery archives remain unchanged. Current
standalone probe source pins follow the new worker-error-reporting revision;
this does not rewrite any historical native result or authorize rerunning it.
