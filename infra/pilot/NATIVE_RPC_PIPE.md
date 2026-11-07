# B27: RPC worker exit and inherited response pipe

**Organizer-run native execution passed.** Both checks succeeded: explicit RPC
failure returned in 0.059 seconds, owned attach exited, and explicit source/
pause/data recovery completed. Failures/cleanup errors are empty, originals
preserved, zero containers running and temporary configuration removed.
[Native evidence](../evidence/azure-arm-rpc-pipe-20261107-1.json).
Do not repeat this completed control case. Common SSH entry is next.

The old collector waited for pipe EOF after its worker exited. A local worker
whose child retained stdout delayed the response for about four seconds in the
controlled reproduction. Even a zero-exit leader could hide an inherited pipe.

The corrected collector observes child exit with `waitid(..., WNOWAIT)`, drains
already-buffered output, and explicitly fails an inherited response pipe. It
stops its own process group before reaping the leader, retaining the waitable
child's identity until group signals are complete. Missing wait support,
non-default SIGCHLD or lost wait ownership refuses unsafe cleanup. Normal output,
output limits and bounded TERM cleanup remain covered.

References: [Python waitid](https://docs.python.org/3.12/library/os.html#os.waitid),
[Linux WNOWAIT and child lifecycle](https://man7.org/linux/man-pages/man2/waitpid.2.html).

## What runs on the VM

Reuse the verified two-team source/data store, native images, temporary trusted
installation and cleanup harness. No image build or network/provider change.

1. Start the two private network-none services/workspaces and save synthetic data.
2. Issue one real reset through the production RPC listener. The declared fault
   prefix makes a bounded partial-source edit and waits, as in the passed pilot.
3. Verify the exact controller-owned worker, its direct Docker attach child and
   live helper/workspace pause, then deliver SIGKILL through the worker's pidfd.
4. Require explicit `status -9` / inherited-pipe failure within five seconds,
   attach-child exit, stopped application and retained live helper/pause journal.
5. Use the next explicit reset to remove that helper and recover the pause/source
   while keeping the service stopped. A separate later start must retain both
   teams' accounts/pastes and frozen source.
6. Remove only owned pilot containers/code/config. Verify original inventory,
   bounded storage, zero running containers and no cleanup errors.

The report also records available VM CPU/RAM/root storage for capacity planning.
It does not resize, reboot or shut down the shared VM. Main work retains the
eight-minute deadline, controller seven-minute alarm, ten-minute guest lifetimes
and existing bounded helper/CLI operations. Normal execution should take a few
minutes because it observes the real mutation cooldowns.

Success requires `passed-native-rpc-pipe-recovery`, two passed checks,
`native_rpc_pipe_recovery_tested: true`, `rpc_pipe_result.recovery_complete: true`,
empty failures/cleanup errors, original inventory preserved, zero running
containers and temporary configuration removed. Reports stay under
`/opt/silverhill-pilots/arm-workspace-20261107/reports/native-rpc-pipe-TOKEN/`.
On failure, retain output/state for review; do not blindly rerun or broadly delete.

## Frozen package and completed execution — reference only

`native-rpc-pipe-20261107-1.tar.gz` — 38,757 bytes. Eleven reviewed infrastructure
files/manifest; no challenge source, solutions or credentials. Old accepted
archives remain unchanged.

```text
cf6357319f516e55d63366028d000286c868bbc81afdfe64a419f45ed503603b
```

In Windows PowerShell:

```powershell
scp "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-rpc-pipe-20261107-1\native-rpc-pipe-20261107-1.tar.gz" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Then in the existing Azure SSH terminal:

```sh
(
set -eu
umask 077
cd "$HOME/silverhill/artifacts"

printf '%s  %s\n' \
  'cf6357319f516e55d63366028d000286c868bbc81afdfe64a419f45ed503603b' \
  'native-rpc-pipe-20261107-1.tar.gz' | sha256sum -c -

test ! -e "$HOME/silverhill/setup/native-rpc-pipe-20261107-1"
test ! -L "$HOME/silverhill/setup/native-rpc-pipe-20261107-1"

tar -xzf native-rpc-pipe-20261107-1.tar.gz -C "$HOME/silverhill/setup"

sudo python3 -I -B \
  "$HOME/silverhill/setup/native-rpc-pipe-20261107-1/native_rpc_pipe.py" \
  --expected-host hack0n2025-vm --apply
)
```

Omit `--apply` for a read-only preflight.

## Local evidence

Eight collector regressions cover killed/zero-exit leaders with inherited pipes,
TERM-resistant descendants, unrelated-process preservation, live timeout,
buffered output, output bounds, wait-support refusal and stop-before-reap order.
Three preparation tests verify the frozen harness, exact B27 entry and refusal
of slow/ambiguous results. The complete suite passes **229 tests on Linux/root**;
Windows has **210 passes and 19 Linux/root-specific skips**.
[Preparation evidence](../evidence/native-rpc-pipe-preparation-20261107.json).
