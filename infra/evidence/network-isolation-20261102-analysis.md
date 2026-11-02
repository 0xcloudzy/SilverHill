# Network guard evidence — 2 November 2026

[Attempt 1](network-isolation-20261102-1-report.json) remains failed: six TCP and
one UDP sentinels were reachable, but the guard refused unloaded bridge filtering
before installing rules. Cleanup matched original IPv4/IPv6 filter snapshots and
preserved all ten originals. The module was not silently installed by verification.
Its independently verified shutdown is recorded in the
[first lifecycle](network-isolation-lifecycle-20261102-1.json).

[Attempt 2](network-isolation-20261102-2-report.json) passed **19 checkpoints in
15.14 seconds**, using two non-root gVisor team fixtures and a third gVisor
sentinel on one fresh internal IPv4 Docker bridge. All seven negative endpoints
were first reachable before installing the guard, avoiding closed-port false
passes. After guard installation and fixture recreation:

- Both teams could connect to the declared opponent challenge TCP port.
- Host-origin checker connections received service responses.
- Host management, synthetic backend/laptop/API, an undeclared peer port and an
  undeclared destination were blocked over TCP; the live UDP sentinel was blocked.
- IPv4/IPv6 metadata TCP attempts failed. No HTTP request or metadata data fetch
  was made. These failures include the internal network's routing constraints;
  they do not independently establish an IPv6 packet-filter path with live routes.
- Actual Docker configuration had loopback-only DNS upstream. Embedded resolver
  forwarding was **not dynamically instrumented**; that gate stays open.
- Removing one owned allowlist rule caused the actual isolated broker module to
  refuse before container access. This was a direct privileged module test, not
  a new authenticated SSH-device test.
- Partial guard state refused automatic replacement. With apps removed, complete
  absence of the owned chains was repaired; recreated fixtures retained the
  intended allow/deny behavior. This simulated volatile-chain loss, not host reboot.

The host originally lacked `br_netfilter`. The reviewed pilot temporarily loaded
it only after confirming all existing per-bridge flags were zero, kept global
IPv4/IPv6/ARP bridge filtering off, and enabled IPv4/IPv6 filtering only on its
owned bridge. The guard itself never changes those prerequisites. Cleanup removed
the owned containers/network/chains and the exact temporary module; the original
module/sysctl/per-bridge state and normalized IPv4/IPv6 filter snapshots matched.
Normalization ignores counters/timestamps and treats an uninitialized table as
equivalent to empty builtin ACCEPT chains; every actual rule, custom chain and
non-default policy remains significant. NAT tables and every host route were not
independently snapshotted; Docker removed the exact owned network successfully.

All ten original running containers remained running before final poweroff.
No cleanup errors. [Lifecycle](network-isolation-lifecycle-20261102-2.json): exact
report-frame SHA-256 verified, SSH exit 0, same-connection shutdown requested and
EC2 Stopped independently verified. No new paid server, public VPN ingress,
package installation, Docker restart or persistent module/sysctl configuration.
There was one reviewed fresh corrected test; the failed report is not relabelled.

New workspace plans require this guard and loopback DNS. Startup checks/restores
fully absent rules before app startup on an empty, prepared network. Partial or
changed rules, wrong network identity, missing prerequisites and changed priority
refuse startup/access. Rule count grows with endpoints plus checker addresses,
not their Cartesian product. The 73-test local suite mocks privileged calls;
it separately covers configuration/ordering/refusal boundaries.

N11 remains **partial**. Required next evidence includes actual guarded-network
boot with kernel/per-bridge preparation, final checker and multi-host source
routes, real participant devices/venue connectivity, dynamic resolver containment,
real challenge compatibility and final hostile-service boundaries. This is not
a continuous firewall watchdog or a final event-capacity result.
