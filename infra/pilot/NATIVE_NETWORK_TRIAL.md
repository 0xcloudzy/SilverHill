# Shared-host private network trial

Status, 8 November: read-only native preflight passed (N18). The organizer
approved and ran packet trial revision1. It passed three setup/positive-control
checks, then **failed rule verification and cleanup** (N19). Scoped native
recovery subsequently passed (N20), restoring original state. Corrected
revision2 then passed all nine native controlled packet checks with clean
restoration (N19). Final encrypted VPN, external devices, traffic limits
and the full participant game remain open.
[Preflight](../evidence/azure-arm-network-preflight-20261108-2.json),
[failure and follow-up](../evidence/azure-arm-network-trial-20261108-1.json),
[recovery](../evidence/azure-arm-network-recovery-20261108-1.json),
[accepted revision2](../evidence/azure-arm-network-trial-20261108-2.json).

The existing host has Docker Engine 27.5.1, Linux ARM64, the iptables backend
with nft-compatible tools, correct DOCKER-USER ordering, and registered runsc
profiles. The earlier 29.1.3 output identified the Docker CLI, not this server
version. All 46 originals are stopped. The proposed private ranges are free;
about 7.1 GiB memory and 7.4 GiB Docker backing-disk space were available.
At preflight bridge filtering was absent and all six existing bridge flag sets
were zero. Follow-up after the failed trial confirmed unchanged original flags
and retained owned bridge state. Recovery then removed that bridge and restored
the exact pre-trial filter/module state.

## Failed trial and exact recovery

`iptables -S` prints source before interface. The generator used interface before
source for participant and checker rules, so its strict byte comparison rejected
equivalent native rules. Cleanup used the same expected representation and
retained the owned chains/bridge. Its subsequent whole-map module comparison
included that retained bridge; the read-only output shows no old bridge change.
The correction renders source first and retains exact rule contents, order and
hook priority checks. It does not ignore a failure or widen any permission.

Ten focused regression tests replay the organizer's actual IPv4/IPv6 listings,
reproduce the old failure, verify the fixed comparison, and retain refusal for
missing/weakened rules and changed ownership/state. All 314 local Linux/root
tests pass. Native recovery and corrected controlled-bridge Docker packet
behavior now passed their stated scopes. Do not repeat either unchanged test.

Revision2 private report: `trial-df048f8343c8/report.json`. Nine checks, no
failures/cleanup errors, original container/image inventories preserved, zero
running containers and exact original filter/module state restored. Metadata
TCP did not connect and no metadata HTTP was requested. This does not prove
real encrypted peers, actual platform/SSH sessions, live IPv6, WAN throughput,
traffic limits, source/data mounts or the final fleet.

The prepared `native-network-recovery-20261108-1` package (8,498 bytes) contains
the reviewed recovery driver and corrected guard. Archive SHA256:

```text
e88fa8e26a90d44af83b1fe1de50a58ac7cbfe57f3a0f0c7d0d4b15a071958df
```

The driver targets only `trial-4b2e0fd95915`. It checks original frozen-source
hashes and root ownership; exact recorded bridge ID/labels/IPAM, complete rules
and hook priority; absent trial processes/namespaces/veths; all 46 recorded
originals stopped; unchanged images and old bridge flags. It refuses changed or
active state before edits. It saves the old state/report and filter/module
snapshots privately, retires the original cleanup timer, removes only the owned
hooks/chains and empty bridge, and unloads only the previously absent module.
Success requires exact saved filter/module/container/image baselines afterward.
It neither starts/stops/deletes containers nor changes public access or VM power.
The original failure report and frozen first trial are never rewritten.

Native recovery result: `recovered-owned-network-only`, no failures. The original
cleanup timer was retired; owned rules/bridge removed; saved filter/module state,
all 46 stopped original containers and images verified. Zero running containers.
No container actions, public access changes or VM power operations. Private
report: `trial-4b2e0fd95915/recovery-a73a9030e617/report.json`. This closes N20
only; the original failed trial is not relabelled as a pass.

## Exact change proposed

- One fresh labelled internal IPv4 Docker bridge on `10.189.0.0/16`, with no
  published ports or external route. The `10.190.0.0/24` range stays reserved
  for a later checker/control routing test; this trial does not create it.
- Five temporary native non-root, read-only, capability-free runsc containers
  use an already accepted image and fixed synthetic TCP/UDP listeners. Each is
  capped at 128 MiB, 0.25 CPU and 64 PID slots: 640 MiB combined container
  ceilings, plus host/runtime overhead. No source/data volumes or image imports.
- Two disposable network namespaces simulate the post-VPN team source addresses.
  Their fixed probe code drops to UID1000 before connecting. They are not real
  WireGuard clients and do not establish VPN authentication acceptance.
- A short-lived host listener binds only the new bridge IP on TCP23875. It is
  a management-denial witness, not a public management service.
- Temporarily load `br_netfilter` only after rechecking that the original
  containers remain stopped and existing bridges request no filtering. When
  previously absent, keep its three global call flags zero to retain other
  bridges' prior effective unfiltered behavior; enable IPv4/IPv6 filtering only
  on the new test bridge. No persistent module/sysctl files or Docker restart.
- Install only the network-ID-derived chains and bridge-specific hooks from
  `network_guard.py`. No global policy flush or whole-ruleset restore.
- Four-minute main deadline, six-minute independent systemd cleanup timer,
  seven-minute synthetic-listener lifetime. The watchdog checks the recorded
  process's kernel identity; it does not stop/reboot/deallocate the shared VM.

Normal cleanup removes only matching owned containers/namespaces/hooks/chains
and the empty owned bridge. Partial rule removal accepts only unchanged ordered
prefixes of the planned chains; unexpected foreign state is retained and
reported. Original filter snapshots, module/bridge flags, images and all 46
stopped containers must match afterward. If newly loaded, the module is removed
only after old bridge state is verified. Success requires empty cleanup errors
and zero running containers. No abrupt-interruption acceptance is claimed from
local boundary tests alone.

## What the trial tests

All eight forbidden TCP destinations and the UDP witness must first be live.
Only then are negative results counted. Both native service fixtures must reach
declared opponent challenge ports. Service-origin traffic must not reach the
host witness, database/device/API witnesses, undeclared ports, or the
participant scoreboard/submission witnesses.

The two simulated participant identities must reach challenge endpoints and
only the declared public scoreboard TCP8080/submission TCP6666 endpoints. They
must remain blocked from the host and backend witnesses. A native application
must fail to bind a reserved participant source or create a raw IP socket.
The real broker must refuse an incomplete firewall contract before app access.

The metadata check attempts a bounded IPv4 TCP connection only and sends no
HTTP request. It is recorded separately; absence of an external route is not
presented as a live metadata-positive-control test. IPv6 drop rules are verified
structurally, not as actual IPv6 packet acceptance in this trial.

## Participant-only control routes

New configurations may explicitly declare:

```json
{
  "participant_endpoints": {
    "submission": {"address": "10.189.0.10", "port": 6666},
    "scoreboard": {"address": "10.189.0.11", "port": 8080}
  }
}
```

Only these named roles, distinct platform addresses `.0.10..200`, and their
fixed ports are accepted. Existing configurations without this optional field
keep their previous rules. The gateway permits these endpoints; the bridge
permits them only from declared `.N.254` participant identities. Applications
keep the challenge-only chain. This is a network allowlist, not a substitute
for verifying final platform container identities: the scoreboard must map to
the participant-only HTTP proxy, whose admin/unlisted paths remain forbidden.
Full real-platform routing and WireGuard source translation are later checks.

## Frozen trial deliveries

Revision2 is native-accepted within its controlled scope, after accepted recovery. It keeps
the same approved resource/deadline/private-network scope, corrects
source/interface rendering and distinguishes a retained owned bridge from an
actual old-bridge flag change in cleanup errors. No old bundle is rewritten.
Package: `native-network-trial-20261108-2`, 25,079 bytes. SHA256:

```text
4e4867a3796b86e7a072937551850aefd8aa5dc006b6142402b69995fa8276bb
```

The original revision1 delivery, which produced the failed evidence, follows:

Private folder: `native-network-trial-20261108-1`, containing a guarded launcher
and a 24,656-byte archive. SHA256:

```text
b36a7237038d672d8fd34e1f8ad31739509025f61b262edf3a5bb78c0974831d
```

The six archive members are five reviewed Python sources and their manifest.
The old network pilot is byte-pinned and loaded only for its snapshot/probe
functions; its old AWS poweroff procedure is never called. The new runner uses
the shared-host cleanup timer instead. Keep the failed preflight revision 1:
it resolved a multicall executable and lost its command name. Revision 2 invokes
the named alias and records the resolved target separately; a real executable
symlink regression test verifies the correction.

Native execution requires explicit organizer approval for this temporary host
network/module change. Do not run the historical AWS shutdown procedure here.
