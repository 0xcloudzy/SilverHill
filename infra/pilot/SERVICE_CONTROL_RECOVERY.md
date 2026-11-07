# Recover the 7 November service-control shutdown failure

Attempt `5e490b34d4634a79` passed all six native functional checks, including real
start/stop/restart/logs, source/data retention, stopped-app workspace access and a
brokered reset with observed pause/resume. Its overall status remains
`failed-cleanup`: the controller did not drain before the runner's 125-second
deadline. The runner escalated to kill, restored the original stopped-container
inventory and left zero containers running, but preserved temporary code/config
for review. This is not a complete cleanup pass.

The subsequent organizer-run recovery **passed**. It verified 25 temporary
entries, saved a backup, removed temporary configuration, preserved all 46
stopped originals and left zero containers running. No controller/worker/game
container action or bounded-volume/image action occurred. The original failed
report and backup remain private. [Recovery evidence](../evidence/azure-arm-service-control-recovery-20261107-1.json).
Do not repeat this completed recovery. The separate
[native shutdown check](NATIVE_CONTROL_SHUTDOWN.md) subsequently passed with normal
idle/in-flight-request exits and clean socket removal. Real-worker reset faults
and request limits are next; neither completed check needs repeating.

## Shutdown correction

The old daemon handler raised `InterruptedError` and ignored further SIGTERM.
Python's selector catches that exception and returns no ready events, so the
loop continued. The corrected daemon handler sets an explicit stop flag; the
loop stops accepting and drains workers before removing sockets. Worker-specific
broker interruption handling stays unchanged.

Two real Linux subprocess/signal regressions reproduced timeout before the fix.
Both now exit successfully and clean sockets: idle SIGTERM, and repeated SIGTERM
while a bounded test request drains. The test supplies a diagnostic broker;
it uses real production main/serve/signal handling, not Docker or a real service
worker. The separate worker-handler test preserves the original signal contract.
[Python 3.12 selector source](https://raw.githubusercontent.com/python/cpython/3.12/Lib/selectors.py).
This source correction is local; no retained VM file is automatically patched.

## Targeted recovery

`recover_service_control_state.py` and its frozen `contract.json` apply only to
this attempt on `hack0n2025-vm`. It:

1. Verifies root/ARM64/host, the original failed-cleanup report, runner and helper
   hashes, owner markers, exact policy/frozen release, allowed directory contents,
   file types/owners/modes and unchanged identities.
2. Requires zero running containers and no process with either canonical broker/
   controller path in its argument list. Any active process causes refusal; it
   does not send signals. Socket paths must be stale/refuse a local connection.
3. Saves a root-only backup of the verified regular temporary files in the
   original private report directory. Socket metadata/identities are checked;
   socket endpoints are not executable backup contents.
4. Rechecks processes/inventory and all snapshots before removing anything,
   then unlinks only the recorded temporary files/sockets and removes their
   now-empty directories. Changed or unknown state causes refusal/preservation.
5. Requires the exact stopped-container inventory to remain unchanged, no running
   containers, no canonical controller/broker process and the four temporary
   paths to be absent. Writes a new recovery report; never rewrites the original.

Targets are only `/opt/silverhill`, `/etc/silverhill/docker-client`,
`/run/silverhill-control` and `/run/silverhill-access`. The empty client parent
`/etc/silverhill` is retained because its creation ownership was not persisted.
The script never operates on source/data volumes, images, original containers,
cloud rules, Docker configuration or VM power/size. It starts no controller,
worker or game container. Reports, backups, helper images and storage remain.
Backups may contain private frozen challenge source; keep them private.

Run only the fresh verified recovery package, not the full service-control pilot:

```sh
sudo python3 -I -B "$HOME/silverhill/setup/service-control-recovery-20261107-1/recover_service_control_state.py" \
  --expected-host hack0n2025-vm --apply
```

Without `--apply`, the script inspects only. Success is
`recovered-temporary-state-only` with empty cleanup errors, stopped inventory
preserved, zero running containers and temporary configuration removed.
If refused or interrupted, keep the output; do not use broad deletion, kill or
prune commands. Native recovery and a targeted native graceful-stop check must
be recorded before persistent deployment. Do not repeat the six completed
service operations merely to retry cleanup. Interrupted reset, rate-limit
rejection, SSH/VPN, networking and full gameplay remain separate acceptance gates.
