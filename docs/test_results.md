# Test results and limits

## Common workspace and local game wiring, 6 November

133 offline tests pass on Windows/Linux. A local runc workspace trial passed five
source/control/persistence/refusal checkpoints. Separate real-service engine
wiring passed five checkpoints using an organizer-reconstructed flag, not a
participant attack. Five of six service checks were UP; one deliberate restart
DOWN was followed by UP next round. Successful cleanup preserved nine originals.
Earlier failures and a targeted sender-cleanup follow-up remain recorded.
[Evidence](../infra/evidence/common-workspace-local-20261106.json).
New SSH, ARM/gVisor, production control/reset-pause and participant solve remain open.

**Participant practice, 4 November:** one Windows participant completed VPN,
challenge SSH, source editing, restart and source reset in a fresh bounded Sydney
session. Independent final verification found the exact frozen starter source
and retained data marker. The TCP_NODELAY relay fix was deployed, but no latency
improvement was measured. Cleanup had no errors, removed the VPN namespace and
two temporary access rules, preserved ten originals and host filter/module state,
and ended with console-verified EC2 **Stopped**. This used locally delivered
participant files; final HTTPS check-in, concurrent friends and final game
acceptance remain open. [Practice evidence](../infra/evidence/participant-practice-20261104-summary.json).

Updated 2 November 2026. [checked_test.md](../checked_test.md) is the detailed
performed/planned checklist. An implemented feature is not automatically a pass.

## Engine rehearsal

[50d report](../infra/evidence/50d-final-report.json): 50 teams, one diagnostic
service, six complete two-minute rounds. All 300 tasks/flags/checks completed,
with 50 OK results per round and no missing checks, checker restarts or OOM kills.
Peak checker memory was 1,144,057,856 bytes; maximum/p95 duration was
10.415/10.262 seconds. This run did not submit attack captures.

Earlier attempts remain recorded: checker OOM at 768 MiB, an incomplete final
round (390/400 checks), and an organizer-interrupted run (268/300 checks).
They are not counted as successful full rehearsals.

## Team access and source reset

The [first pilot](../infra/evidence/access-pilot-report.json) passed seven
checkpoints covering gVisor startup, authenticated restricted SSH, UID 1000,
source/data writes, management command rejection, restart retention and cooldown.
It failed during team 2's reset; its error reporting truncated the causal output.

The [second diagnostic](../infra/evidence/reset-diagnostic-20261102-1-report.json)
retained full bounded errors. All three resets failed in the first cycle; the
second cycle was skipped. Two failures included gVisor StartRoot EOF. Applications
were running afterward and cleanup reported no errors.

The [startup comparison](../infra/evidence/reset-startup-20261102-1-report.json)
tested PID ceilings 32, 64, 64, 32. One 32-slot helper failed with 20 PID-limit
events, both 64-slot helpers restored source, and a later 32-slot helper passed.
A successful 64-slot helper used 34 slots. The raw automated finding is mixed;
the observed limit pressure supports correcting the helper ceiling locally to 64.
See the [interpretation](../infra/evidence/reset-startup-20261102-1-analysis.md).

The [corrected validation](../infra/evidence/reset-validation-20261102-1-report.json)
passed all 13 checkpoints and all six resets: three authenticated teams, two cycles,
real SSH and gVisor. Each restored the HTTP starter, removed source edits, retained
its data marker and allowed logs. No operation or cleanup errors were recorded;
all ten original running containers were preserved. The organizer copied the
report and confirmed EC2 Stopped. This completes checklist A08/A09/A16 within the
neutral fixture scope. Its 64 MiB RAM storage does not establish host-reboot
persistence, disk quotas, real-service compatibility or full event isolation.

## Local suite

Eighty-five tests cover roster bounds, actual-device enrollment, separate storage
plans, disabled access, caller/command/runtime/mount guards, data/source separation,
cooldown, error preservation, diagnostic cycle/timeout handling, resource-counter
retention and safe app restart on reset-helper failure. New coverage adds storage
plan/allocation/reserve bounds, mount/image/UUID/volume refusal, in-use detach,
storage-aware broker routing, isolated module loading and bounded pilot/shutdown
handling. Docker and privileged
operations are mocked. This does not certify a hostile production environment.

The 85-test checkpoint above used the older restart-after-reset-failure policy.
It is superseded on 7 November: helper failure/timeout now leaves a stopped app
stopped, and restart requires confirmed helper success plus cleanup. See the
[current failure policy](FAILURE_BEHAVIOR.md); native fault acceptance is pending.

Latest coverage includes owned-helper ID removal/absence, foreign helper refusal,
daemon failure versus absence, timeout/termination cleanup ordering, blocked app
restart when cleanup is uncertain, delayed-create safety, next-operation recovery,
exact signal-target matching and fractional timeout assertions.

## Bounded disk storage — passed within fixture scope

The [live report](../infra/evidence/storage-pilot-20261102-1-report.json) passes
all eight checks in 14.07 seconds on the existing Ubuntu/gVisor development host.
Six fully allocated 64-MiB image files backed separate source/data filesystems,
each with 512 inodes. All three teams reached data ENOSPC while own source and
neighbors remained writable. Team 1 exhausted inodes with 499 empty probe files
while blocks remained; neighbors still wrote successfully. Source/data survived
container restart, source-only reset, state reload/remount and container recreation.
Unmounted directories correctly failed verification. No operation/cleanup errors;
all ten original containers were preserved. Report downloaded and the operator
verified EC2 Stopped in the authenticated console.

This uses direct gVisor fixture operations and the trusted source-only helper.
Full storage-aware SSH/broker integration, actual host reboot/automatic boot
recovery and final volume scale were unverified at that stage. S08–S13 passed;
subsequent SSH and actual reboot results follow below. This earlier disk report
correctly retains both reboot-related fields as false.

## Disk-backed SSH — passed

[Report](../infra/evidence/disk-access-20261102-1-report.json): 19 checkpoints and
six resets passed in 72.72 seconds, no operation/cleanup errors, ten originals
preserved. Three authenticated loopback accounts used the real storage-aware
broker for UID 1000 shell/edit/log/status/restart/reset. Forced PTY, actual direct/
remote TCP refusal, changed-image policy refusal and missing-storage refusal passed.
After reattachment/recreation, all three SSH workflows and data remained correct.
Report saved and EC2 Stopped independently verified. Local suite at that stage:
43 passing tests. Later reboot results follow below; other forwarding mechanisms,
interrupted helpers and final WAN participant access remain separate gates.


## Real reboot and storage-first startup

The [captured report](../infra/evidence/reboot-20261102-1-stdout-report.json)
passes seven checks in 47.91 seconds: persistent absolute stop guard, initial
startup, changed boot ID, automatic disk attachment before three-container
startup, all source/data retained, ten original containers recovered, and owned
fixture cleanup. New workspace output includes `startup.py` and a systemd template.
No extra cloud resource or Docker reconfiguration. EC2 Stopped was verified.

[Provenance](../infra/evidence/reboot-lifecycle-20261102.json): complete JSON came
from recorded authenticated SSH stdout. The separate SCP transfer and new SSH
shutdown login failed after a short poweroff triggered PAM nologin. The wrapper
therefore exited 1 although the test report passed. No byte-checksum comparison
with the remote report file was completed. Stop used the EC2 console. Future
existing-channel report framing/checksum handling was locally tested at this stage;
the later fault runs below exercised it live without changing this earlier provenance.

Local suite: 52 tests pass. This does not establish abrupt-power-loss, real-service
migration/recovery, host replacement or final-scale performance.


## Reset failure recovery and actual refusal checks

[Analysis and all three raw reports](../infra/evidence/access-faults-20261102-analysis.md):
attempt 1 refused an overlong fixture label before fault execution. Attempt 2
passed 18 checkpoints, including four actual unsafe shell refusals, failed-helper
recovery, global locking and SIGTERM/SIGKILL recovery. It remains failed because
its timeout assertion expected an integer string; Python reported a fractional
remaining deadline. Post-timeout health and normal-reset checks were skipped.

Focused fresh attempt 3 passed all 12 checkpoints in 94.73 seconds. The real
production-limit timeout operation took 60.868 seconds, helper absence/app
recovery and data retention passed, then normal source reset restored the HTTP
starter and all three data markers remained. Earlier completed unsafe/signal
cases were skipped. All three runs report no cleanup errors and preserved ten
original containers before shutdown. Report-frame SHA-256 and final poweroff
worked in the same SSH connection; attempt 3 SSH exit was 0. Individual failure
statuses are preserved. The current local suite passes 64 tests.

## Compromised-service network fixture

[Raw reports and analysis](../infra/evidence/network-isolation-20261102-analysis.md):
the first attempt refused missing bridge filtering before rule installation;
its positive baseline and cleanup passed, overall status remains failed. A fresh
corrected run passed 19 checkpoints in 15.14 seconds. Intended opponent TCP and
host checker responses worked, while six independently live TCP and one live UDP
negative sentinels were blocked. Metadata TCP failed without fetching data.

Rule tampering caused isolated broker-module refusal; partial state was retained;
fully absent owned chains restored on an empty prepared network and recreation
retained allow/deny behavior. Original filter/module/settings snapshots matched,
ten originals preserved and no cleanup errors. Exact streamed report checksum,
SSH exit 0, final shutdown and EC2 Stopped were verified. Local suite: 73 tests.
Synthetic sentinels are not actual laptops/backends, dynamic DNS was not instrumented,
and simulated chain loss is not a guarded real reboot. N11 stays partial.

## Remaining event gates

Real challenge patch/checker compatibility, final storage scale and real-service reboot recovery,
compromised-service egress restrictions, final multi-host routing, real participant
devices over venue Internet, measured 70-team load, complete final recovery and a
five-hour elapsed rehearsal all remain open.

## Protected boot, DNS and final private protocol batch

[Boot/DNS analysis](../infra/evidence/guarded-boot-dns-20261102-analysis.md): actual
new boot, automatic module/guard/storage-first startup and retained data passed.
The raw combined report remains failed at an invalid DNS positive control, with
13 checkpoints including cleanup. The corrected independent DNS fixture passed
six checks; no reboot was repeated, positive upstream/detector controls worked
and guarded escape counts stayed zero.

[Private protocol analysis](../infra/evidence/prechallenge-batch-20261102-analysis.md):
18 checks passed in 10.56 seconds. Actual agent/X11/Unix-socket/TUN refusals and
explicit unavailable-runtime rejection passed. Actual FAUST TCP/SQL cases produced
INV/OWN/OLD/OK/DUP, rejected an unmapped source and retained exactly one legitimate
capture per team. No cleanup errors; all ten originals preserved. Exact streamed
checksums and final poweroff in the same SSH session worked; each stop was
independently verified in EC2. No final WAN/event-scale claim is made.

New local coverage includes opt-in bridge preparation/refusal and startup order,
synthetic DNS encoding/EOF handling and submission response framing. Suite: 85
passing tests. [Current author integration handoff](PRE_CHALLENGE_HANDOFF.md).

## First real service, 3 November

Seven core integration checkpoints and 15 checker containers passed under gVisor,
actual SSH/broker, bounded disks and the internal bridge guard. Raw overall status
stays failed because a disposable app stopped during the pressure probe. The
original probe error was masked by cleanup exec; OOM is not established. Both
cleanups restored original state and ten containers; EC2 Stopped independently
verified after each short session. Four image-store identity regressions bring
the local infrastructure suite to 89. [Evidence and scope](../infra/evidence/real-service-gvisor-20261103-analysis.md).


## Actual Windows participant VPN, 3 November

Two independently timed sessions used one real Windows WireGuard device and two
actual gVisor service copies. Authenticated public UDP transport, own/opponent
HTTP, listening host-management refusal, assigned-team SSH, wrong-team key
refusal and host-command rejection passed. The participant confirmed an actual
interactive UID 1000 shell and source/data retention after restart.

Participant source-reset acceptance remains pending: final source differed from
the frozen starter and the invocation/output was not captured. The persistent
data marker and application ownership were independently confirmed. This does
not establish a reset implementation failure or supersede earlier automated
reset evidence.

Both cleanup reports are empty, namespaces removed, original ten containers and
filter/module state preserved. EC2 Stopped and temporary ingress removal were
independently verified. No new server or billing change. The local suite has 93
passes. See [sanitized reports and limits](../infra/evidence/participant-vpn-20261103-summary.json).
## Local portability and Docker recovery, 5 November

116 offline infrastructure tests pass on Windows and Ubuntu WSL; ARM engine Compose
syntax validates without deployment. Both the original and newly rebuilt amd64
private service image passed six local runc checkpoints with actual checker
history, reference patch, separate data and source reseed; no cleanup errors and
existing running containers preserved. A separate ARM64 service image was built
but not executed. Native ARM/gVisor, the ARM control-stack artifact build, common
workspace and complete scored game remain open. See
[sanitized evidence](../infra/evidence/platform-preparation-20261105.json).
