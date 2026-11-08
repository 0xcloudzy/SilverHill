# Native private WireGuard trial

Status, 8 November: prepared, locally tested and approved by the organizer for
manual execution on the existing shared Azure host. **Native result pending.**
The accepted [nine-check bridge trial](NATIVE_NETWORK_TRIAL.md) is separate;
do not repeat it unchanged. This trial adds real kernel encryption, exact peer
identity and team source translation without public VPN exposure.

Read-only organizer output verified wireguard-tools v1.0.20210914 and installed
`wireguard.ko.zst` for kernel 6.11.0-1018-azure. The module was not loaded and
no host UDP51820 listener was reported. [Prerequisites](../evidence/azure-arm-wireguard-prerequisites-20261108.json).

## Changes and bounds

- Load the installed WireGuard module and its installed dependency closure.
  Resolve dependencies from the current kernel tree; reject unexpected command
  output/options/paths. No download, package upgrade, Docker restart or VM change.
- Four fresh recorded namespaces: gateway, two clients and synthetic services.
  Create every veth, bridge and WireGuard interface **inside those namespaces**.
  No host veth/route or public UDP socket. UDP51820 exists only on the private
  namespace underlay `192.0.2.0/24`; no Azure ingress changes.
- Two temporary client keys with server-side exact `/32` peer assignments.
  Client configurations deliberately permit adversarial test routes; the server
  must enforce identity and destination restrictions independently.
- Three fixed, non-root Python listeners: service roles, private SSH-port probe
  and another-device witness. Each has a 96-MiB virtual-address-space ceiling,
  64-descriptor limit, no core dump, bounded log size and four-minute alarm.
  These ceilings exclude kernel memory and are not event memory measurements.
- Three-minute main deadline; independent systemd cleanup at four minutes.
  No container starts, images, source/data mounts, host firewall policies,
  public cloud rules, VM resize/reboot/poweroff or persistent boot services.

## Acceptance scope

Six checkpoints are required:

1. Real encrypted peer reaches all live permitted and forbidden sentinels before
   filtering. No blocked-result acceptance without the live positive controls.
2. Both peers reach challenge/public-scoreboard/submission roles, each arriving
   with its own `.N.254` translated source. The private SSH-port probe sees the
   authenticated `10.79.N.1` peer source.
3. Live backend, unlisted challenge port and other-device destinations are denied.
4. A peer cannot send the other team's source using its own authenticated key;
   the rightful peer still works.
5. Kernel handshake records match exactly the two configured client public keys.
6. Live peer removal blocks that peer while the other encrypted peer still works.

The trial uses actual `participant_gateway.layout` and `filter_text` output.
One explicit lab-only INPUT rule admits encrypted UDP from the private underlay:
the lab creates the WireGuard socket inside its gateway, while the production
gateway creates its transport socket outside that namespace. A regression test
requires the remaining production filter text to be identical.

This **does not** exercise `Gateway.start/stop`, the production transport birthplace,
SSH authentication or shell/SFTP, a real HTTP scoreboard or flag submission,
public/WAN/venue access, persistent revocation, traffic limits, live IPv6 or fleet
concurrency. The TCP2222 listener is a fixed diagnostic, not an SSH server.
These remain separate integration gates. No challenge exploitation is included.

## Cleanup and evidence

The private stage is `arm-network-20261108/crypto-TOKEN/`. Root-owned ownership
records precede cleanup. Validate PID start ticks with kernel descriptors before
signalling owned processes; validate namespace inode and configured WireGuard
public identity before deleting only recorded namespaces. Changed/active foreign
state refuses removal. Never delete an original workload or arbitrary host link.

Unload only module-plan entries absent from the original loaded-module set,
in reverse dependency order. Briefly wait for kernel references to drain; an
in-use module is retained and reported, never forcibly removed. Pre-existing
dependencies are preserved. Retire matching temporary private key files only
after normal network/module cleanup; retain private state on ambiguity.

Success requires empty failures/cleanup errors, original 46 stopped containers
and images preserved, zero running containers, exact host filter/bridge state
and planned dependency module state restored, and private key retirement.
Other unrelated kernel-module changes are not undone. The watchdog does not
stop/reboot/deallocate the host. Abrupt-failure watchdog acceptance remains open.

## Frozen delivery

Private package: `native-wireguard-trial-20261108-1`, 22,580 bytes, six archive
members (five reviewed Python files and manifest). Archive SHA256:

```text
d5036490e91be9838326328f15e6782be0c3e039e3b671784aa745bdbffa3c04
```

Manifest SHA256:

```text
cd1069e9f724d6d665138d51ca82b27b052f94e6400f2b0f3c5f125409f3bb8f
```

The historical AWS network pilot is pinned and imported only for snapshot
functions; its old shutdown procedure is never called. No host shutdown timer
is used on the shared Azure VM. Keep failed reports and frozen bundles.

Local validation: all 327 Linux/root tests passed, including 13 new preparation
checks. A real local non-root listener/probe and PID-safe retirement were tested.
WireGuard/iptables tools are unavailable in local WSL, so local tests do not
claim encrypted packet acceptance. [Local results](../evidence/native-wireguard-preparation-20261108-1.json).
