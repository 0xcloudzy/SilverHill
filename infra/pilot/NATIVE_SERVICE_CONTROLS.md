# Native service-worker and clean source-reset test

Prepared for the existing two-team ARM64 pilot on `hack0n2025-vm`. Native files/
persistence and transport have already passed; they do not establish these real
service operations. The initial package failed at its helper execution probe;
revision 2 then passed all six functional checks but failed controller drain/
cleanup. Subsequent [targeted recovery](SERVICE_CONTROL_RECOVERY.md) passed with
temporary state removed, originals preserved and zero containers running.
The original failed-cleanup report stays unchanged. The subsequent
[native controller shutdown check](NATIVE_CONTROL_SHUTDOWN.md) passed with clean
socket removal. [Scoped native fault/request-limit acceptance](NATIVE_RESET_FAULTS.md)
has also passed with complete cleanup. B27 RPC-parent inherited-pipe acceptance
is next; do not repeat these completed workloads.

## What this package does

1. Check expected host/architecture, loaded workspace runtime and immutable app/
   workspace images, frozen helper hashes, four existing 64-MiB filesystems, zero
   running containers and fresh canonical container/control paths. Existing
   deployments, state, source edits or unknown files cause refusal, not overwrite.
2. Build one **config-only** root-default helper image from the loaded immutable
   SecretBin image. There are no RUN/COPY/ADD steps, pulls or extra filesystem
   layers. Its fixed entrypoint limits a trusted helper invocation to 90 seconds.
   Verify native architecture, root default, exact supervisor, same layer list,
   unique pilot label and actual UID0 execution under runsc. This preserves the
   existing broker's root-default reset-image contract; app/workspace users stay
   UID1000. The image/tag is retained and reported for later review.
3. Temporarily install hash-verified, root-controlled helpers and a fixture policy
   under fresh `/opt/silverhill`; create a fresh empty Docker client configuration
   at `/etc/silverhill/docker-client` and private operation state. The production
   daemon and its real subprocess workers run on the host. No neutral adapter or
   synthetic status worker replaces them. Child workers use `-I -B` to avoid
   untrusted import paths and extra bytecode files in the temporary installation.
4. Seed only identical/frozen source, retaining existing data. Start two native,
   source-only workspaces and create two initially stopped applications. Each
   workspace mounts only its own source plus its assigned read-only control
   endpoint. Every fixture uses network none; no service port is published.
5. Through the image's actual `silverhill` client, exercise real status/start/
   restart/logs/stop controls. Create separate synthetic accounts/pastes; verify
   source edits reach only the matching app, survive restart with account/data,
   and remain accessible while the app is stopped. Later start retains data.
6. Use the actual broker to reset source while the workspace is live. Observe
   `Paused=true` during the operation, then require unpaused state and removal of
   its pause journal. Frozen source must be restored, both teams' own login/paste
   must remain valid and neighboring source must remain unchanged.
7. Drain the daemon, remove only identified fixtures (reset writers before apps
   and workspaces), reverify original container inventory/storage and require zero
   running containers. Remove only unchanged, recorded temporary code/config/
   socket/lock paths. Reports, bounded filesystems, synthetic data and the helper
   image remain. No original container, image or previous report is deleted.

The fixture policy enables controls only for this networkless rehearsal. It does
not install SSH accounts, sudo access, a systemd service, VPN or participant entry.
It neither creates provider resources nor changes Docker settings, cloud rules,
the VM's size/power state or the original stopped containers.

## Bounds and limits

Apps/workspaces: 128 MiB, 0.25 CPU, 64 PID ceiling, read-only root, UID1000,
dropped capabilities, no-new-privileges and no automatic restart. Guest idle/app
supervisors cap each invocation at ten minutes. The source-only reset helper
retains the broker's 128-MiB/0.25-CPU/64-PID caps, required CHOWN/DAC_OVERRIDE/FOWNER
capabilities and no data/socket mount; its independent supervisor caps it at
90 seconds. Existing source/data filesystems cap each at 64 MiB.

The runner's eight-minute alarm and normal disconnect/interrupt handling enter
cleanup. Individual commands/workers have deadlines; draining an active worker
can add roughly two minutes. The client waits for the real per-team request
interval and 15-second operation cooldown instead of editing rate-limit files.
A hard host/process failure can still need manual recovery. A cleanup error
preserves uncertain state for review and is not a pass; do not delete paths or
repeat the pilot to force success. The shared Azure VM is not shut down.

This scope does **not** accept injected-interruption recovery, rate-limit rejection
under adversarial load, production bridge/firewall rules, SSH/VPN, real flags/
checker/scoring, reboot recovery or event capacity. Network guard is explicitly
disabled only in this fixture policy because all guests use Docker network none.
No routed network is created or used. The later fault package passed its stated
interruption/cooldown/one-excess-request checks; B27 and the final routed-network,
SSH/VPN/gameplay and capacity stages remain open.

## Evidence and execution

The first native run failed before source seeding/service creation when the
supervisor attempted to launch its label as a program. Python `-c` keeps `-c` as
`argv[0]`; the extra label was consequently the first element of the forwarded
child command. Revision 2 removes that label, retaining the same 90-second
deadline, root-default image contract and all other guards. Exact local invocation
tests reproduce the original failure and now verify real child argument delivery
and nonzero-exit handling. Do not use the retained failed helper image as a reset
image. [Failed native report](../evidence/azure-arm-service-controls-20261107-1.json).
That run cleaned up with originals preserved, zero containers running and all
temporary configuration removed. Its report/archive/image remain retained.

Revision 2's [native result](../evidence/azure-arm-service-controls-20261107-2.json)
has six passed functional checks, empty operation failures and one daemon-drain
cleanup error. Originals are preserved and zero containers remain running;
temporary code/config was retained. The original status is failed-cleanup, not
an overall pass. Subsequent targeted recovery passed as recorded above.
The locally corrected daemon uses a stop flag because selectors consumes the
old InterruptedError. Real idle/repeated SIGTERM regressions pass; the targeted
native idle/in-flight-request shutdown check has also passed. Real-worker fault
recovery remains separate.

Current offline suite: 218 tests pass on Linux/root; 204 pass and 14 Linux/root-specific tests
skip on Windows. Preparation cases cover actual child invocation, broker policy boundaries, reset image
contract, cleanup identity/order, changed-file preservation/partial installation,
helper manifest integrity, exact seed bytes, request pacing and wrong-host refusal.
These are preparation checks, not a destination-runtime result.

The following original execution is retained as reference only. **Do not rerun**
the completed functional workload or targeted recovery.

```sh
sudo python3 -I -B "$HOME/silverhill/setup/native-service-controls-20261107-2/native_service_controls.py" \
  --expected-host hack0n2025-vm --apply
```

Omit `--apply` for a read-only preflight. Root reports and build/daemon logs are
retained in `/opt/silverhill-pilots/arm-workspace-20261107/reports/native-service-controls-.../`.
Success is `passed-service-controls-and-clean-reset` **and** empty cleanup errors,
preserved originals, zero running containers and `temporary_configuration_removed`
true. Keep the complete output; a successful run still leaves B17's interruption/
rejection cases and full participant rehearsal open.

The config-only image build selects the existing daemon's legacy backend locally
to avoid requiring Buildx/plugin/frontend downloads on this diagnostic host.
Legacy building is deprecated; this is not the final image publishing workflow.
[Docker backend documentation](https://docs.docker.com/engine/deprecated/#legacy-builder-fallback).
