# Participant VPN integration

Status: two bounded real-device sessions completed on 3 November. One Windows
participant authenticated over WireGuard and reached both real services. Direct
team SSH, cross-team key rejection and host-management isolation were exercised.
The user verified interactive source editing and restart retention. Manual source
reset remains pending because final source differed from the frozen starter.
Both sessions cleaned up and ended with EC2 Stopped; temporary UDP ingress was
removed and original SSH ingress preserved. Offline suite: 93 passes. See
[evidence and limits](evidence/participant-vpn-20261103-summary.json).

This is not full event acceptance or final scoreboard/checker integration.

`participant_gateway.py` attaches a fresh WireGuard network namespace to the
existing guarded game bridge. The encrypted UDP socket retains the host network
namespace's Internet route. Forwarding, team source translation and the VPN
firewall remain inside the fresh namespace; no host route, global firewall policy,
Docker daemon restart or boot service is installed.

The layout requires a private `10.x.0.0/16` game subnet separate from
`10.79.0.0/16`. It permits only declared challenge TCP addresses/ports and the
gateway's private team SSH listener on TCP 2222. Other new INPUT/FORWARD traffic
is dropped. Device enrollment must assign one authenticated exact `/32` per
WireGuard peer. Team source translation preserves distinct `.254` game identities.

The original broker still runs in the host network context, where its storage
and network guard verification belong. `access_relay.py` carries encrypted SSH
bytes from the gateway listener through a root-only Unix socket to the existing
loopback-only dedicated SSH daemon. It offers no destination selection, host
shell, arbitrary forwarding or public TCP listener. Each relay has 16 connection
slots, bounded buffers and a ten-minute connection deadline for the pilot.

The normal participant receives a device VPN configuration, their own team SSH
key, pinned SSH host identity/configuration and the challenge service README.
They activate WireGuard, reach the real private challenge addresses and use
ordinary SSH commands for shell/status/logs/restart/reset-source. The organizer
AWS key, loopback tunnels and administrative helper scripts are not distributed.

## Bounded first-device procedure

1. Prepare and verify a private two-team bundle, source/data disk plan, loaded
   immutable service image, server peer configuration and participant public keys.
2. Review one temporary cloud rule: UDP 51820 from the tester's current public
   IPv4 `/32`, on the existing development instance's security group. Obtain
   approval before saving that new security-sensitive ingress.
3. Start the existing instance, arm an independent 15-minute poweroff and keep the
   remote command and cleanup inside that deadline. The manual window is eight
   minutes. Never extend a deadline to debug a test.
4. Supply a fresh endpoint only after the actual namespace, relay and broker path
   are ready. The participant imports the profile and tests the real VPN route.
   Record authenticated handshake/transfer counters separately from user actions.
5. Close listeners before deleting the namespace. Verify its inode/key ownership,
   restore the exact prior filtering/module state and preserve original containers.
   Stop EC2 and independently verify Stopped; remove the temporary cloud rule.

The pilot does not establish final engine IPC, scoreboard/submission integration,
pressure recovery, fleet capacity, multi-device concurrency, venue connectivity,
reboot recovery or event-duration readiness. Keep keys, configurations, unreleased
service code and raw service-specific test bundles outside the public repository.


## Interactive latency gate

A participant reported typing/output lag in the first public-device pilot. The
relay now disables TCP Nagle batching on each TCP leg with `TCP_NODELAY`; its
Unix-socket leg is unchanged. A real local TCP test verifies single-byte traffic
in both directions and the active socket option. Current local suite: 94 passes.
The correction is not deployed or proven to resolve the WAN symptom.

Keep performance acceptance open until a bounded run separates network RTT,
jitter/loss, interactive echo, relay/Docker PTY overhead and cgroup throttling.
The existing test host is in Sydney; a nearer-region comparison requires current
credit/quota/availability review before any infrastructure change. Do not assume
changing VPN protocol or increasing container limits fixes the measured cause.


## Team-only event enrollment

The organizer cannot collect member keys or device details at check-in. The
[event enrollment guide](../docs/PARTICIPANT_ONBOARDING.md) supersedes the
earlier per-member public-key collection proposal: reserve distinct VPN profiles
and issue one shared team SSH key in a private team package. Existing team IDs
and names are sufficient. Keep reserved slots separate from actual device counts.
The generator and loopback-only download backend have local validation; public
HTTPS delivery, final roster cards and venue onboarding remain pending. See
[local package evidence](evidence/team-packages-local-20261103.json).

## Current Azure integration preparation, 8 November

[Read-only prerequisites](evidence/azure-arm-network-preflight-20261108-2.json)
passed with originals stopped and unchanged. The corrected [bridge-filter trial](pilot/NATIVE_NETWORK_TRIAL.md)
now passed nine controlled native packet checks and clean restoration. It did not create a public WireGuard listener or change
Azure cloud rules. The older bounded AWS poweroff procedure above is historical
and must not be applied to the shared Azure VM.

The gateway now supports explicit participant-only scoreboard/submission
endpoints in addition to challenge services and private SSH. These remain
separate from admin/backend access. Controlled native allow/deny now passes;
actual encrypted peer/source translation and final external-device integration
must still be tested. Local unit tests do not close N08–N12.

The [isolated native encrypted-peer trial](pilot/NATIVE_PRIVATE_WIREGUARD.md)
is approved. Revision1 failed a premature cross-peer baseline and fully cleaned
up; revision2 initiates both peers first and passed all six real encrypted
groups locally and on Azure, with clean restoration and key retirement. It reuses the production
rule/source renderer but isolates encrypted UDP entirely inside disposable
namespaces. It does not exercise the production gateway lifecycle, real SSH
authentication/platform or public ingress. No additional cloud rule is needed
for that trial; later actual participant access requires separate ingress review.

`team_packages.py --common-workspace --source-transfer` includes instructions
for local-editor download/upload/restart and SFTP. This changes only newly
generated instructions; it does not enable server access or modify old ZIPs.
The generator refuses transfer instructions with the older named-service entry.
Actual credential delivery, final roster, endpoint/domain and peer revocation
remain deployment gates.
