# Challenge-service network guard

`network_guard.py` protects a dedicated, owned internal IPv4 Docker bridge.
It allows only declared challenge TCP destinations for service-origin traffic,
established responses, and explicit private checker source addresses. It drops
other forwarded traffic, new connections from services to the host, and IPv6
traffic through the guarded bridge. Host-origin checker traffic remains usable.
The first release supports the existing one-or-two-TCP-service contract.

Rules use a unique network-ID-derived set of chains, bridge-specific hooks at
the start of `DOCKER-USER`/INPUT, and IPv6 INPUT/FORWARD hooks. Verification checks
the Docker network ID, bridge, subnet, internal/IPv4-only configuration, endpoint
mapping, exact rules, hook priority and effective bridge-filtering prerequisites.
The IPv4 FORWARD chain must reach DOCKER-USER before other rules. No broad host
policy is flushed or replaced. Removal requires an empty owned network and exact
verified rules, then deletes only those hooks and chains.

## Preparation and startup

New `workspaces.py` output includes the module and `network-spec.json`, with an
initial empty `checker_sources` list. Supply the final checker source addresses
as explicit private IPv4 addresses before deployment; no subnets or public
addresses are accepted. An empty list permits host-origin checking, not arbitrary
checkers on other bridges or hosts. Final checker/VPN routes remain an integration
gate; this tool does not configure the public VPN or provision a fleet.

The organizer must first prepare the internal bridge with
`silverhill.kind=guarded-game`, its final subnet and effective IPv4/IPv6 bridge
filtering. Linux `br_netfilter` must be available: either the corresponding global
call flag or the owned bridge's per-bridge flag must be 1. The installer/verifier
does not load modules or rewrite global sysctls. Review host preparation and boot
ordering separately; per-bridge flags and module availability must be restored
after a real reboot before applications can start.

With trusted code/config under the installed project directory and **no attached
containers**, run:

```text
sudo python3 -I /opt/silverhill/network_guard.py install --project /opt/silverhill
sudo python3 -I /opt/silverhill/startup.py start --project /opt/silverhill
```

`network-state.json` records network identity and the rule contract. Partial
installation is non-ready and requires review. Generated policies require this
state; startup checks/restores the guard before Compose starts apps, and the team
broker verifies it before any access action. If all volatile chains are absent,
startup can restore them only after removing stopped own containers and verifying
an empty network with prerequisites already prepared. Existing/partial/changed
chains are refused, not overwritten. This full-chain restoration is distinct from
real host reboot/module/route recovery, which remains unverified for this guard.

Services also require `dns: [127.0.0.1]`; startup and broker checks reject another
upstream. This prevents an external upstream configuration behind Docker's
embedded resolver. Docker-local names may still resolve; public DNS forwarding
has not yet been dynamically instrumented in the fixture. The images remain
non-root, with all capabilities dropped and no host networking or extra mounts.

## Bounded runtime test and limits

`pilot/build_network_pilot.py` freezes reviewed code. The Linux/root runner uses
two neutral gVisor teams and one synthetic backend/laptop/API sentinel, with no
public listeners. Six TCP and one UDP negative destinations must first be proven
reachable; only then are allow/deny results measured. Metadata probes only try a
TCP connection, never request metadata data. Sentinel addresses do not represent
an actual participant laptop or production database.

The pilot requires an independent 5–15-minute poweroff deadline and runs under a
four-minute command bound. One SSH connection streams a checksum-framed report
and requests final shutdown. It records the status of each attempt separately.
The first attempt refused missing bridge-filtering support before changing
firewall rules; cleanup restored the original rule snapshot and all ten original
containers remained running before shutdown.

The revised test temporarily loads `br_netfilter` only if it was absent and all
preexisting per-bridge flags were zero. It keeps global filtering off in that
case, enables only its owned bridge, and removes the exact temporary module at
cleanup. If already present, its global settings are preserved. Module/settings
and normalized filter-rule snapshots must match afterward. No persistent module
or sysctl file is written; uncertain cleanup is retained and reported.

This is not a continuous firewall watchdog. It does not prove venue clients,
final host routing, actual checker source mapping, a network-guarded real reboot,
dynamic embedded-DNS containment, arbitrary service compatibility or event scale.
Checklist N11 remains partial until those final boundaries are exercised.

The corrected run passed all 19 checkpoints in 15.14 seconds, with no cleanup
errors and original module/filter state restored. Both attempts' raw statuses,
checksum captures, stop confirmations and limitations are preserved in the
[evidence analysis](evidence/network-isolation-20261102-analysis.md). Only one
guarded game bridge per host is currently supported by strict hook-priority checks.

References: [Docker firewall ordering](https://docs.docker.com/engine/network/firewall-iptables/),
[bridge network behavior](https://docs.docker.com/engine/network/drivers/bridge/),
[kernel bridge filtering flags](https://github.com/torvalds/linux/blob/master/net/bridge/br_netfilter_hooks.c).
