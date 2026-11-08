# Challenge-service network guard

`network_guard.py` protects a dedicated, owned internal IPv4 Docker bridge.
It allows only declared challenge TCP destinations for service-origin traffic,
established responses, and explicit private checker source addresses. It drops
other forwarded traffic, new connections from services to the host, and IPv6
traffic through the guarded bridge. Host-origin checker traffic remains usable.
Current planning supports up to six declared TCP services per team; native fleet acceptance remains separate.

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

The organizer creates the internal bridge with `silverhill.kind=guarded-game`
and its final subnet. Generated `network-spec.json` explicitly opts in to
`prepare_owned_bridge: true`. Before attaching applications, installation and
storage-first startup verify the exact empty owned network, load `br_netfilter`
if absent, and enable only that bridge's IPv4/IPv6 filtering flags. When loading
an absent module, other bridges must have all filtering flags zero; global flags
are kept zero to preserve their previous effective behavior. If the module is
already loaded, global settings are preserved. No persistent module/sysctl files
are changed and Docker is not restarted. This preparation is repeated after boot.

Legacy specs that omit the opt-in remain manual: their filtering prerequisites
must already be prepared. Unknown/partial network state, foreign bridge filtering
requests or changed identity refuse startup. A failed installation retains a
non-ready journal for review rather than silently claiming protection.

With trusted code/config under the installed project directory and **no attached
containers**, run:

```text
sudo python3 -I /opt/silverhill/network_guard.py install --project /opt/silverhill
sudo python3 -I /opt/silverhill/startup.py start --project /opt/silverhill
```

`network-state.json` records network identity and the rule contract. Partial
installation is non-ready and requires review. Generated policies require this
state; startup checks/restores the guard before Compose starts apps, and the team
service-control broker verifies it before application access/actions. If all volatile chains are absent,
startup can restore them only after removing stopped own containers and verifying
an empty network after the explicitly opted-in preparation above. Existing/partial/changed
chains are refused, not overwritten. A real three-team host reboot now verifies module preparation, storage attachment
and firewall restoration before automatic app startup. Final fleet/checker routes
still require separate integration.

Services also require `dns: [127.0.0.1]`; startup and broker checks reject another
upstream. Treat services as offline and use supplied IP addresses. Do not depend
on Docker service-name resolution: gVisor's isolated network stack does not share
the kernel-namespace embedded resolver at `127.0.0.11`. Do not weaken isolation
to make such resolution work. See the [gVisor DNS FAQ](https://gvisor.dev/docs/user_guide/faq/#dns-doesnt-work-on-a-docker-user-defined-bridge-network-including-docker-compose).

The focused DNS test instruments both the actual gVisor application and a separate
kernel-namespace resolver reference. Controlled upstream UDP/TCP queries must work
before negative queries count; an exact synthetic-query detector must also show a
positive count. All guarded upstream logs and host-forwarding detector counts
remained empty/zero. This is bounded `.invalid` DNS containment evidence, not a
claim that every possible protocol or future Docker release has been tested.
Images stay non-root, capability-free, without host networking or extra mounts.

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
final host routing, actual checker source mapping, arbitrary service compatibility
or event scale. Controlled reboot/DNS results are recorded separately below.
Checklist N11 remains partial until those final boundaries are exercised.

The corrected run passed all 19 checkpoints in 15.14 seconds, with no cleanup
errors and original module/filter state restored. Both attempts' raw statuses,
checksum captures, stop confirmations and limitations are preserved in the
[evidence analysis](evidence/network-isolation-20261102-analysis.md). Only one
guarded game bridge per host is currently supported by strict hook-priority checks.

References: [Docker firewall ordering](https://docs.docker.com/engine/network/firewall-iptables/),
[bridge network behavior](https://docs.docker.com/engine/network/drivers/bridge/),
[kernel bridge filtering flags](https://github.com/torvalds/linux/blob/master/net/bridge/br_netfilter_hooks.c).

## Protected reboot and focused DNS follow-up

The [guarded reboot report](evidence/guarded-boot-20261102-1-report.json) remains
**failed** overall: its DNS positive control used the wrong network namespace.
Thirteen recorded checkpoints include actual boot-ID change, automatic bridge
preparation/guarded startup, retained source/data for all three teams, usable game
traffic, blocked listening host management and actual startup refusal for missing
state/incomplete rules. Cleanup had no errors and restored original host state.

The fresh [focused DNS run](evidence/dns-containment-20261102-1-report.json) passed
all six checks without repeating the reboot. It uses a `runc` reference solely to
exercise Docker's kernel-namespace resolver and gVisor direct-DNS positive
controls; actual team fixtures continue using `runsc`. All four controlled UDP/TCP
queries reached the responder; guarded queries reached neither it nor host DNS
forwarding. Both sessions preserved the ten original containers and ended with
independently verified EC2 Stopped. See [analysis and provenance](evidence/guarded-boot-dns-20261102-analysis.md).

## Azure preparation and participant control routes, 8 November

The native read-only preflight passed; the bridge-filter module is absent and
all six old bridges request no filtering. No new packet guard or VPN has run.
The [scoped trial](pilot/NATIVE_NETWORK_TRIAL.md) is prepared for explicit
approval and uses shared-host cleanup instead of the historical AWS shutdown.

Optional policy `participant_endpoints` declares only `scoreboard` TCP8080 and
`submission` TCP6666 at distinct `.0.10..200` platform addresses. The gateway
permits these destinations; a separate bridge branch admits them only for exact
declared `.N.254` participant source identities. Service-origin traffic retains
the challenge-only chain. Policies without the field keep their previous rules.
State verification includes the new mapping; modifying it does not silently
expand an installed guard. Final platform roles must be checked against the
participant-only HTTP proxy and submission containers, including denied admin
HTTP paths. Route/unit validation is not native packet acceptance.

The source-only common workspace has network-none isolation and remains
available independently; the service-control broker verifies a required network
guard before application operations. Final runtime monitoring, traffic limits
and actual participant/VPN/IPv6 acceptance remain open.
