# Private gateway lifecycle preparation

8 November: **all three native private lifecycle checkpoints passed**, after explicit organizer approval. The preceding
[encrypted-peer trial](NATIVE_PRIVATE_WIREGUARD.md) passed natively, but tested
the gateway's rule renderer rather than its actual startup and shutdown.
This package covers that missing component before the combined N22 rehearsal.

Native and local kernel execution passed three checkpoints:

1. Actual `Gateway.start` creates the WireGuard socket in a separate private
   transport namespace, then moves its interface into the gateway. Both encrypted
   peers reach the four synthetic service roles with distinct team sources.
2. Actual `access_relay` carries a fixed diagnostic payload from a VPN peer to a
   dedicated loopback destination. This is a byte-transport witness, not SSH.
3. Actual `Gateway.stop` verifies ownership and removes its namespace and paired
   interface. A bounded three-second observation requires actual disappearance.

[Local evidence and first failed observation](../evidence/native-gateway-lifecycle-preparation-20261108-1.json).
The first local shutdown assertion checked too early, while the kernel still
held a retiring interface reference. It remains recorded as failed. The corrected
check waits for observed absence; a remaining interface or inspection error fails.
All **349 Linux/root tests pass**, including ownership, hard-lifetime configuration,
foreign-state refusal and mapping tests. Local component execution substitutes
native preflight/module activation; it does not prove the Azure service lifecycle.

## Native bounds

The accepted worker runs under one transient systemd service with a **180-second
maximum**, 15-second stop grace, control-group termination, 384-MiB group memory
ceiling, 96-task ceiling, one-MiB per-file output ceiling and no core files.
These are test limits, not measured event capacity or total host-memory bounds.

The service runs `unshare --mount --net --propagation private`. Its private `/run`
holds all named namespaces. Every bridge, interface, route, firewall rule and
encrypted UDP socket is created inside this disposable network context. The
actual host interface/route lists, named namespaces, filter rules and bridge flags
must match the original snapshot. No host network deletion is attempted.

WireGuard kernel modules are shared with the host. Resolve only the installed
kernel's dependency plan; no download/install/upgrade. After systemd retires the
worker and all its descendants, `ExecStopPost` verifies the original host state,
unloads only planned dependencies absent before this run, and retires only
matching recorded private-key files. In-use or changed state is reported, never
forced or relabelled a pass. Cleanup is independent of the SSH terminal remaining
connected. **Abrupt service timeout/terminal-loss cleanup is still native-unverified.**

The original 46 containers/images are read and compared. No Docker containers,
source/data mounts, public/cloud rules, persistent services, Docker restart,
VM restart/resize/shutdown/deallocation or host-wide firewall replacement.
The shared VM remains running; a test deadline never powers it off.

## Explicit scope limits

The private bridge witness checks the disposable bridge identity for this
component test; it is not a replacement production Docker guard. N19 already
covers native guarded Docker packets. This package does not close N22, nor does
it prove authenticated SSH/SFTP over VPN, the combined checker/submission/public
scoreboard path, a participant solve, public/WAN/campus access, persistent
revocation, traffic limits or fleet concurrency. The separately prepared
`participant_rehearsal_plan.py` joins the accepted engine and workspace mappings;
its four offline tests are configuration checks only, not a runnable combined pilot.

## Frozen delivery

Private package: `native-gateway-lifecycle-20261108-1`, **30,669 bytes**,
seven reviewed source files plus the manifest. Existing frozen packages remain
unchanged. Archive SHA256:

```text
442314e0521e4752202a6f2b849ddecc516b8b873066807f06e1fa3d667bee3b
```

Manifest SHA256:

```text
aeec5b9416d8806038a1d01c23399b6cecbf8d6709fc40781b3b814be53468ff
```

Organizer transfer, **after separate approval**:

```powershell
scp -r -o ConnectTimeout=10 "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-gateway-lifecycle-20261108-1" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Inside the existing VM session:

```bash
bash "$HOME/silverhill/artifacts/native-gateway-lifecycle-20261108-1/run-native-gateway-lifecycle-20261108-1.sh"
```

Reports are root-private under
`/opt/silverhill-pilots/arm-network-20261108/lifecycle-TOKEN/`:
`worker-report.json`, independent `cleanup-report.json`, merged `report.json`.
If disconnected, preserve the output and inspect those reports; do not blindly
rerun. Native result: `lifecycle-80f007a2f948/report.json`, with empty failures and cleanup errors. Original inventory, host network and planned-module state restored; keys retired. [Accepted report](../evidence/azure-arm-gateway-lifecycle-20261108-1.json). This closes N22a only.
