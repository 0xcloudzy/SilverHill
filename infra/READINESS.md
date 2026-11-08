# SilverHill readiness and remaining inputs

8 November current update: native common SSH passed four checks; native ARM
image import and private game wiring passed (six checks: real engine/checker,
diagnostic accepted capture/leaderboard, flag IDs and patch/history). Native
source transfer now also passed all seven SSH/SFTP/modern-SCP checks with
complete cleanup, all 46 originals/images preserved and zero running containers.
[Common SSH](evidence/azure-arm-common-ssh-20261107-1.json),
[game wiring](evidence/azure-arm-game-wiring-20261108-2.json),
[source transfer](evidence/azure-arm-workspace-sftp-20261108-2.json).

Next: final private VPN/routed network restrictions, external participant game,
durable deployment/recovery, final challenge and fleet acceptance. Source-transfer
reset overlap, combined connection budget and memory peaks remain W09/W10.
Native read-only network prerequisites passed (N18). The organizer approved and
ran the temporary bridge-filter trial: it failed rule serialization verification
and retained its empty bridge/rules/module during cleanup (N19). Scoped native
recovery now passed (N20): exact original filter/module state restored, all 46
stopped originals/images preserved, zero running containers, original failed
report retained. Corrected revision2 then passed all nine native controlled
packet checks with empty failure/cleanup lists and exact restoration (N19).
This accepts the controlled bridge and simulated post-VPN identities, not real
encrypted peers or external devices. [Trial/recovery scope](pilot/NATIVE_NETWORK_TRIAL.md),
[failed evidence](evidence/azure-arm-network-trial-20261108-1.json),
[recovery evidence](evidence/azure-arm-network-recovery-20261108-1.json),
[accepted packet trial](evidence/azure-arm-network-trial-20261108-2.json).
Isolated encrypted-peer revision1 (N21) failed a premature cross-peer positive
control with clean restoration. Revision2 initiates both peers first; original
failure and all six corrected groups were reproduced through real local kernel
tunnels. All 330 local tests pass. Corrected revision2 now also passed all six
groups on Azure with empty failures/cleanup errors, original inventories and
filter/bridge/planned-module state restored, keys retired and zero running
containers. [Native encrypted pass](evidence/azure-arm-private-wireguard-20261108-2.json).
N21 accepts isolated key-bound routing, team NAT and live revocation without
public UDP or containers. Next combined integration (N22) must exercise actual
gateway lifecycle/transport, relay, SSH/SFTP and participant platform together.
External devices and other final gates remain separate.
[Private WireGuard scope](pilot/NATIVE_PRIVATE_WIREGUARD.md).
The authoritative current order is the [master checklist](../checked_test.md).
Earlier dated checkpoint notes below retain their original historical scope.

**7 November:** organizer output verifies the ARM64 common-workspace archive and
loaded config image ID, Linux/arm64 and UID1000. The 256-MiB two-team bounded
storage bootstrap passed on the destination, preserving 46 stopped originals.
The organizer-operated files/persistence pilot passed all seven checks with empty
cleanup errors, restored original inventory and zero running containers. Native
source sharing, app replacement and source restoration with retained account/data
passed their stated scope; all 147 offline tests pass on Windows and Ubuntu WSL.
The separate workspace-only runtime installer and generator/entry guards are now
prepared; all 156 offline tests pass on Windows/Linux. The organizer-run runtime
installer now confirms loaded registration, unchanged application/default profiles,
all 46 originals preserved and zero running containers.
[Registration evidence](evidence/azure-arm-workspace-runtime-20261107.json).
Native service-worker actions and clean live reset-pause subsequently passed their
functional checks; the combined run failed controller drain/cleanup. Temporary
state recovery and native patched-controller idle/in-flight-request shutdown
have since passed. Real-worker fault recovery and SSH remain separate.
The source/data-free [native transport probe](pilot/NATIVE_CONTROL_TRANSPORT.md)
failed twice: first at a foreign-path lookup, then at assigned-socket connect.
Both runs cleaned up and restored zero running containers. The second failure
led to a reproduced private-umask bug: mkdir 0711 became 0700. Both listener
implementations now explicitly set intended permissions on new team directories;
workspace entry refuses a different mode. A real local UID1000 connection through
the directory FD fails before and succeeds after the fix. Native revision 3 now
passes all four checks: assigned workspace/client connections, invalid-request
rejection/recovery, ordinary application socket refusal and retained container
restrictions. Failures and cleanup errors are empty; originals are preserved,
source/data storage unchanged and zero containers running.
[Passed-run evidence](evidence/azure-arm-native-transport-20261107-3.json).
[Retained second failure](evidence/azure-arm-native-transport-20261107-2.json).
Its listener uses the production parser with synthetic status replies, not the
production service worker. Its transport-only result must stay separate from
later real service actions. The [real-worker/clean-reset package](pilot/NATIVE_SERVICE_CONTROLS.md)
was prepared with fresh-path trusted installation, config-only native root
helper/supervisor, actual daemon/subprocess workers, source/data checks and guarded
cleanup. Its first native run built the config-only image but failed at the root
execution probe because the supervisor label was treated as the executable.
No service checks passed; cleanup preserved originals, removed temporary config
and left zero containers running. [Failure evidence](evidence/azure-arm-service-controls-20261107-1.json).
Revision 2 then passed all six native functional checks with valid UID0 helper
execution and clean live reset pause/resume/data retention. Controller drain
timed out: originals and zero running containers were verified, but temporary
configuration was retained. [Failed-cleanup evidence](evidence/azure-arm-service-controls-20261107-2.json).
Do not repeat the functional workload. The daemon now uses an explicit stop flag;
real local idle/repeated SIGTERM regressions pass. A frozen-attempt [recovery](pilot/SERVICE_CONTROL_RECOVERY.md)
backs up and removes only unchanged temporary state after requiring no active
controller/worker and zero running containers. The organizer-run recovery now
passed: backup saved, 25 verified temporary entries removed, original failed
report retained, all 46 stopped originals preserved and zero containers running.
Source/data volumes and images were untouched; temporary configuration is removed.
[Recovery evidence](evidence/azure-arm-service-control-recovery-20261107-1.json).
Recovery alone did not establish native shutdown. The subsequent
[shutdown-only check](pilot/NATIVE_CONTROL_SHUTDOWN.md) now passed natively:
idle and in-flight disabled-request cases exited zero in 1.057 and 1.068 seconds,
removed socket trees and needed no forced termination. Failures/cleanup errors
are empty; all 46 originals remain stopped/preserved and zero containers run.
[Native shutdown evidence](evidence/azure-arm-control-shutdown-20261107-1.json).
No Docker/container mutation or service action occurred in this shutdown check.
Ten added tests include actual local root processes and the independent deadline;
the suite at that checkpoint passed 201 tests on Linux/root and 191 plus 10
Linux/root-specific skips on Windows. The newer current suite is recorded below.
B16 is functionally satisfied; B23 recovery, B21 graceful-stop and B17's scoped
native interruption/rejection checks and B27 passed. SSH/VPN, networking and
game stages are separate.
An [explicit failure-policy audit](../docs/FAILURE_BEHAVIOR.md) additionally changed
reset failure handling locally: a stopped application restarts only after the
helper succeeds and cleanup succeeds. Timeout/error stays visible and leaves it
stopped. Native reset-fault acceptance has now passed within the package's stated
scope; the separate B27 RPC-parent pipe case subsequently passed too. The supplied recovery
archive and retained Azure state were not changed by this source correction.
No new direct cloud session was used by the local tooling.
[Evidence](evidence/azure-arm-workspace-files-20261107.json).

The [targeted reset-fault/request-limit package](pilot/NATIVE_RESET_FAULTS.md) has
now passed its organizer-run native execution. It reuses frozen images and pilot storage, with a declared
diagnostic prefix for partial source/error/wait injection and explicit recovery.
No image was built. All six checks/four fault cases passed; error, real attach
timeout, TERM and directly owned-worker KILL failures kept the app stopped, and
explicit reset/start recovered source and both teams' data. Real cooldown and
one-excess-request rejection passed. Cleanup errors/failures are empty, original
inventory preserved, zero containers running and temporary config removed.
[Native fault evidence](evidence/azure-arm-reset-faults-20261107-1.json).
Preparation found and fixed
blank killed-worker failure output locally; negative exits now identify the status
and preserve prior output. This later source revision is not automatically
installed by the earlier successful shutdown test; it was included in this later
fault package, whose direct-worker KILL scope does not prove the RPC output path.
The full current suite passes
218 tests at that preparation checkpoint on Linux/root; 204 passed and 14 skipped
on Windows. Real local tests cover
owned-child pidfd signalling, listener rejection/recovery and killed-worker errors;
the native result above separately establishes the stated Docker/gVisor fault
scope. These local tests were not rerun for this documentation-only result.
[Preparation evidence](evidence/native-reset-faults-preparation-20261107.json).
The direct-worker hard-kill fixture did not test the RPC-parent inherited-pipe
case; the separate B27 result below now establishes that additional scope.

The inherited-pipe delay was subsequently reproduced locally for killed and
zero-exit workers (about four seconds in the controlled fixture). The collector
now checks exit with non-reaping waitid, drains buffered output and stops its own
group before reaping. It refuses missing wait support or lost ownership rather
than signalling a potentially reused process-group number. The
[B27-only native package](pilot/NATIVE_RPC_PIPE.md) is prepared with existing
images/storage and one RPC fault/recovery, not a repeat of the four-fault suite.
Current full suite: 229 Linux/root passes; Windows 210 passes plus 19 skips.
No cloud session was used by local tooling to prepare it. Organizer-run B27 now
passed both checks: signal/pipe error returned in 0.059 seconds, attach exited,
live helper/pause recovered, both teams' data retained, zero containers running
and temporary configuration removed, with no failures/cleanup errors.
[Native evidence](evidence/azure-arm-rpc-pipe-20261107-1.json).
The surrounding duplicated shell paste produced syntax errors but does not
invalidate the completed report. Do not rerun the passed package.
[Preparation evidence](evidence/native-rpc-pipe-preparation-20261107.json).

The native report measures 2 logical CPUs, 7916 MiB RAM and 9,449,226,240 free
root bytes (about 8.8 GiB). This supports current small-pilot planning only;
the 110-team/six-challenge release still requires an agreed/measured capacity plan.
No VM power-state change or verification is implied by an SSH disconnection.

**ARM host prerequisites, 6 November:** organizer-supplied output confirms runsc
20261102.0 and WireGuard tools installed, default runc unchanged, and all 46 old
containers preserved/stopped with automatic restart suspended. A subsequent native
ARM64/runsc BusyBox smoke test and SecretBin application smoke both passed and
cleaned up their fixtures. The service test covered health and synthetic own-account
SQLite write/read with temporary data. Persistent storage, common workspaces,
real checker/game and VPN deployment remain pending.
[Evidence](evidence/azure-arm-prerequisites-20261106.json).
[Native smoke evidence](evidence/azure-arm-smoke-20261106.json).
[Native service evidence](evidence/azure-arm-service-smoke-20261106.json).

**6 November:** common workspace and scoped controls are implemented locally.
The current suite has 229 tests (19 Linux/root-specific tests skip on Windows), including
installer/pilot/runtime rollback checks; two local runc runtime trials passed
five checkpoints each. Engine wiring used an organizer test flag and retained one
restart DOWN followed by successful checks. Native ARM/gVisor, production control
worker/socket/reset-pause, real common-shell SSH and participant solve are open.
New access remains disabled. See [common workspace](../docs/COMMON_WORKSPACE.md).

The organizer now permits stopping the old Azure containers at deployment time.
Permission is still required before Azure access. Preserve their images/data;
this does not authorize deletion, resizing or stopping/deallocating the VM.

**Local migration preparation, 5 November:** AWS to ARM64 Azure is the selected
direction. Further Azure access requires explicit permission, including read-only
inspection; older routine-session delegation does not authorize it. No cloud
account was accessed during this preparation. Platform locks, generators, native
startup refusal, read-only preflight and the private stdlib builder are implemented.
116 offline tests and two six-check local amd64 container trials pass. The ARM
service image is built only; native ARM/gVisor, the ARM control-stack artifacts,
native common workspace and complete participant game remain open. Participant start/stop is
implemented locally but disabled by default and not live-validated. Do not apply
an AWS shutdown timer or restart Docker on the shared Azure host without approval.
See [migration guide](../docs/CLOUD_PORTABILITY.md) and
[sanitized local evidence](evidence/platform-preparation-20261105.json).

**Participant practice, 4 November:** one Windows participant completed VPN,
challenge SSH, source editing, restart and source reset in a fresh bounded Sydney
session. Independent final verification found the exact frozen starter source
and retained data marker. The TCP_NODELAY relay fix was deployed, but no latency
improvement was measured. Cleanup had no errors, removed the VPN namespace and
two temporary access rules, preserved ten originals and host filter/module state,
and ended with console-verified EC2 **Stopped**. This used locally delivered
participant files; final HTTPS check-in, concurrent friends and final game
acceptance remain open. [Practice evidence](evidence/participant-practice-20261104-summary.json).

Updated 3 November 2026 IST. The original three-team demo remains separate from the new diagnostic deployments. Treat each evidence item according to its scope.

Event date confirmed: **14 November 2026**. Organizer will operate infrastructure
alone. Keep the remaining 12-day rehearsal window in deployment decisions;
see [orchestration comparison](../docs/orchestration_comparison.md).

Latest organizer update, 7 November: **104 teams and 233 people**, planning for 110 teams, variable team
sizes; SecretBin is the only finished challenge today; plan the final event for six
challenges. The alumni confirms a planned 64 GB final-day upgrade; CPU and disk
size remain unconfirmed. Plan for
all registrations rather than assuming lower attendance. Local roster/workspace/storage/network and package checks now support up to
250 teams and six services (B32). Synthetic 110-team/233-device planning, six-service configuration and
250-team bounds with 251-team refusal pass; this does not establish runtime capacity. Neither 70-team nor 110-team final
real-service load has been validated. Actual roster counts, agreed CPU/RAM/disk
and budget remain required for capacity acceptance. Maintain the detailed
[test checklist](../checked_test.md) after every run.

| Area | Current evidence | Remaining gate |
| --- | --- | --- |
| Engine selection | FAUST pinned; earlier AWS capture/scoring passed | Freeze release and final game rules |
| Fresh deployment | New three-team project initialized with separate secrets/data | Fresh-host restore with final images |
| Recovery | Consistent dump, isolated restore, fresh DB/web/static recovery and verified private off-host copy passed | Persistent real-service data restore and final-host rehearsal |
| Scaling | Approved 12-minute run: 300/300 successful checks, zero missing results/restarts/OOM | Real service load and five-hour elapsed run |
| VPN authentication | Private peer tests plus one actual Windows Internet connection authenticated and reached real services | macOS/Linux, venue Internet, concurrency and reconnect/revocation |
| Team mapping | All 200 identities passed sequentially; revocation persisted after restart; active test peers still passed | Real external-device concurrency and WAN reconnect tests |
| Network permissions | VPN namespace tests blocked laptops, gateway management, backend and source spoofing | Controlled gVisor egress guard passed 19 checks; guarded reboot and six focused DNS checks now exercised; final checker/device routes and real-service isolation remain |
| Public endpoint | Approved temporary IP-scoped UDP endpoint used by one Windows device; rule removed and EC2 stopped afterward | Final endpoint, venue and device-scale rehearsal |
| Defensive access | RAM-backed pilot passed 13 checks; disk-backed SSH passed 19/six resets; real reboot fixture passed seven | Four unsafe-container refusals and reset-fault recovery now exercised; actual agent/X11/Unix-socket/TUN and missing requested-runtime cases also passed; interactive Windows access/restart now verified; manual reset, further devices and final compatibility remain |
| Bounded storage | Eight Linux/gVisor disk checks passed: limits, restart/reset/remount, no cleanup errors; 99 local tests pass | Disk-backed SSH passed 19 checks; actual three-team reboot/ordered activation passed seven; remaining: real-service and final-scale recovery |
| Challenges | First real service received privately; seven core gVisor/SSH/storage/guard checks and 15 checker runs pass | Pressure probe failed with stopped disposable app; cause/recovery, engine runner, further services and final acceptance remain |
| AWS quota | Earlier Sydney console check: applied quota 32 Standard On-Demand vCPUs, 2 then utilized | Instance eligibility/availability and final measured allocation |
| Billing | Refreshed credit estimate inspected privately on 2 November; estimated amounts lag usage | Reconcile final usage/service charges and institution invoice details before launch; keep INR 5,000 total envelope |
| Venue/runbook | Procedures and open gates recorded | Venue network, backup connectivity, solo-operator procedures and final rehearsal |

## Inputs that determine the final deployment

1. Venue/network availability for the confirmed 14 November event.
2. Final number of services, their protocol/ports/images, persistence and resource measurements.
3. Existing Unstop team ID/name export; reserve device slots and organizer-issued shared team SSH keys without collecting member details.
4. Further participant devices and a venue connectivity window; one Windows device now passed the first public VPN check.

Do not launch the proposed fleet merely because its vCPU total fits quota. Choose placement after service profiles are available. The short diagnostic can establish engine plumbing and expose operational failures; it cannot certify arbitrary challenge services.

## Operational sequence

1. Keep original practice data; generate a fresh project for each isolated diagnostic.
2. Confirm image IDs, free memory/disk and shutdown deadline before starting a bounded run.
3. Record initial and final clock, complete per-tick checks, checker durations, restarts/OOM, scoring duration and storage growth.
4. Test one disposable service outage with automatic restart cleanup; distinguish RECOVERING from retained data.
5. Take a snapshot-consistent dump, verify isolated restore and checksums, then copy backup privately off the host.
6. Stop test gateway before stopping/removing its game network; retain named volumes and evidence.
7. Repeat with final challenge services, defensive access and participant networking before a full five-hour rehearsal.
8. Freeze images, rules, peer assignments, recovery instructions and organizer contacts after the full rehearsal passes.

Current checkpoint: EC2 **Stopped** independently verified after the latest
private access/submission batch. Protected real boot passed within a failed DNS-
control report; focused DNS passed six, private protocols passed 18. Cleanup errors
empty, original ten preserved. All raw statuses retained. See the
[pre-challenge handoff](../docs/PRE_CHALLENGE_HANDOFF.md).

Keep compute stopped during author/local preparation. Routine bounded existing-host
sessions are delegated; ask before significant/unexpected spend, expanded resources
or billing changes. Use finite independent shutdown/test deadlines and verify stop.

Latest real-service session ended with EC2 Stopped independently verified. Both
12-minute independent deadlines and seven-minute test limits stayed finite; no
third run or allowance reset. [Sanitized evidence](evidence/real-service-gvisor-20261103-analysis.md)
retains the failed raw status and pending pressure diagnosis. Current code/core
compatibility evidence does not certify final limits or event capacity.


Mumbai is the preferred migration target, but read-only account inspection found
the new-sign-up project pinned to Sydney. The console requires a Paid Plan upgrade
and irreversible advanced-feature activation for other Regions; activation also
removes project spend limits. No account change or destination resource was made.
See the [migration access gate](../docs/MUMBAI_MIGRATION.md) before any launch.
