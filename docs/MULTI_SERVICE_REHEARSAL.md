# Two-challenge rehearsal

10 November 2026. Local stack acceptance and the scoped native private two-service rehearsal pass. Full event readiness remains open.
Revision4 passed native storage, common SSH/SFTP, private VPN, both-service startup and themed-page checks, then failed the complete checker-round gate. Its final report records clean cleanup. The organiser final revision5 report now passes all seven groups, real checker/history rounds and cleanup. External participant solve and event-scale capacity remain open.

## What is implemented

`infra/rehearsal_stack.py` turns the frozen review inputs into a fresh combined
game project. It includes the approved Terminal Home/Guide and the **original
FAUST scoreboard**, with its stylesheet-only silver-wave skin. The engine keeps
its own service ordering, scores, columns and scripts.

The rehearsal uses fresh teams **3 and 4**, two challenges, four application
containers, two common source-only workspaces and one checker master per service.
Applications begin stopped. Every team/service pair has its own bounded source
and data volumes. Revision4 allocated **768 MiB across 8 volumes**. The corrective revision5 explicitly reuses those exact retained disks and allocates **0 additional MiB**.
Accepted teams 1/2 and their existing disks are excluded.

The organiser approved these sizes provisionally for this bounded two-team test.
The 64 MiB source / 128 MiB data defaults are not measured service requirements.
Before final deployment, measure source and database/WAL usage, growth across
checker rounds and representative participant writes; review quotas per service
and recheck disk-full behaviour. This approval does not approve fleet allocation.

`infra/native_multi_service.py` is the separate operator-run native adapter. It
checks the reviewed hostname, all 46 stopped original container identities,
loaded native image identities, the existing pinned Compose binary, available
memory/disk, absent access paths/accounts, required tools and clear private ranges.
It refuses existing/changed state rather than replacing it.

The first native smoke profile requires Python `/workspace/server.py` and HTTP
`/health`. Other protocols/languages need an explicit acceptance adapter; do not
claim that this smoke profile validates an arbitrary future challenge.

## Bounded private native test

The prepared entry point uses a **900-second worker** with bounded stopping and
cleanup (130 seconds each). A separate stop timer targets only that unique worker
unit at 1,080 seconds. Component clocks use a fixed launch expiry; a reconnect
does not extend the test. The longer 60-minute play plan is input for a later
participant rehearsal, not an already running public session.

The private run:

1. Provisions only fresh bounded filesystems, or explicitly verifies the exact previously approved retained store; reused source is checked read-only without reseeding.
2. Creates the private bridges before installing the production network guard.
3. Installs the unchanged team broker, source-transfer gate and two temporary
   key-only team accounts behind a loopback-only SSH listener.
4. Uses two encrypted WireGuard peers in isolated namespaces. The UDP transport
   stays in a private namespace; no public host port or Azure rule is opened.
5. Checks both source folders through authenticated common SSH/SFTP, refuses the
   wrong team's key, and explicitly starts each assigned service.
6. Runs the actual controller and separate checkers, checks all four team/service
   results, edits/restarts matching source, resets source and checks later history.
7. Removes owned containers, accounts, keys, code, sockets and network state,
   checking original inventories and host snapshots. New bounded disks and the
   imported challenge image are deliberately retained for the next rehearsal.

No VM resize, reboot, shutdown, Docker restart, old-container changes, image prune
or global firewall flush is performed. Uncertain ownership or incomplete cleanup
is an error that preserves evidence. A worker success without its final cleanup
report is shown as `cleanup-pending`, not accepted as complete.

## Local verification

- Real local FAUST/PostgreSQL/Nginx and both actual private challenge checkers ran
  for teams 3/4. All four team/service pairs passed in a completed checker round.
- Both networkless source-only workspaces showed both challenges. Source edits
  and application restarts retained historical checker flags; neighboring team
  source did not change. The themed original scoreboard exposed both columns.
- The final feed check verifies FAUST's alphabetical `Service.name` order,
  separately from the deployment's explicit address/checker order. The first
  attempt's overstrict order assertion is retained privately as a failed test.
- 89 focused Windows Python checks executed: 83 pass, 6 platform skips. The new
  10-check stack suite also passed on Linux, including the POSIX journal and
  mocked independent-timer ordering check.
- Owned local fixtures were removed and original Docker container/image
  identities preserved. No images were pulled or built for this verification.

The local test uses an **explicit runc/RAM-volume adapter**. It does not establish
native gVisor, host filesystem quotas, SSH/VPN, interrupted cleanup or final fleet
acceptance. Unit tests of timer commands do not establish live systemd cleanup.
Native execution is the next separately approved test.

Evidence: [local two-service result](../infra/evidence/local-two-service-stack-20261110.json).

## Private operator package and challenge handoff

The frozen native package, image archive and credentials are kept only in the
operational workspace. Its operator guide records checksums, the expected image
config ID and the exact commands. The organiser approved the scoped native test; the corrective retry stays within that scope and still requires execution in their terminal.

The clean **organiser-source ZIPs** are in the operational workspace's
`ChallengeHandoffs/20261110-1/`, with `START_HERE.md` and an archive checksum
manifest. Each includes its vulnerability notes, reference patch, checker and
author demonstration. Build caches, image archives, local databases and
credentials are excluded. These are trusted-organiser handoffs, not player packs.
Only a challenge's `service/release/` belongs in a participant source workspace.

Still open: native multi-service acceptance; the external-device participant
solve/submission/leaderboard/defensive-patch rehearsal; connection/traffic and
recovery limits; final 5-6-service load/capacity acceptance on the intended host.

## Native preflight correction

The organiser ran revision3. Image import reported the expected ARM64 ID and
UID1000 default. Preflight then stopped on a null Docker IPAM Config value,
before the worker, test disks or application containers were created. The old
archive/extraction are preserved. No full native acceptance is claimed.

Revision4 handles no-subnet metadata for built-in host/null drivers explicitly.
A bridge or other ordinary network with missing/malformed subnet data still
refuses, and every declared subnet remains included in collision checks. The
11-test suite passes on Linux (Windows: 9 pass/2 POSIX skips); real local Docker
inspection parsed 14 networks including the built-in null entries. The fresh
private retry retains the same provisional storage, approved theme and deadlines.
The already imported image/archive can be reused; upload only the small bundle
and launcher. See infra/evidence/native-multi-preflight-null-ipam-20261110.json.


## Native checker-round failure and corrective retry

Revision4's organiser-supplied journal records four successful setup/access groups,
then `No complete successful two-team/all-service round before deadline`.
Cleanup reports no errors and preservation of original containers/network state,
with temporary keys retired. This is operator-supplied evidence, not a fresh
independent host audit; no native scoring pass or capacity claim follows from it.
The old failed report and storage remain intact.

A concrete installer defect was found: every regular file was set to mode0644,
including checkers that FAUST executes directly. A Linux test reproduces the
permission denial and proves that only the declared checker paths receive0755.
Both actual private checker scripts in the frozen retry also reach their CLI
argument validation under Linux after the correction. Their old0644 mode fails
before launch. Native checker logs were not retained by revision4, so this is a
confirmed code defect and likely cause, not a retrospectively proven sole cause.

Revision5 captures a bounded private status matrix, role state and checker log
tails before cleanup on failure. Diagnostic errors cannot replace the primary
failure or skip cleanup. These private logs can contain game flags; never publish
them or the bundle. No timeout, checker-success rule or security guard was relaxed.

Storage reuse must be selected explicitly from the frozen revision4 bundle.
Preflight requires its clean final report, exact original container/image list,
matching plan/source identities, trusted current store state, filesystem UUIDs,
mounts and volume labels, and no consuming containers. Source verification mounts
only source and seed read-only, and refuses edits, extra paths or links. It never
reformats, clears data, or silently reseeds existing source. Normal test actions
later exercise scoped edits/resets and checker-history retention.

Validation: 20 focused tests on Windows (15 pass, 5 POSIX skips); all20 pass in
Linux, including actual executable-mode semantics, source refusal, explicit
no-provision reuse and diagnostic timeouts. A separate Linux run validates the
frozen50-member archive, launcher Bash syntax and actual checker CLI startup.
These checks do not establish live Azure reuse, scoring, systemd cleanup or load
capacity; the next native retry must establish its own result.

Evidence: [native checker-round failure and local correction](../infra/evidence/native-multi-checker-exec-20261110.json).


## Accepted native revision5 result and release boundary

The organiser supplied the final passed-native-private-multi-service report.
All seven checkpoint groups and cleanup pass. All four team/service targets have
status0 in both ticks0 and1. Exact retained storage was reused; no additional
768 MiB allocation occurred. Original inventory/network preservation and retired
keys are reported true, with no cleanup errors. This is the supplied execution
record; the current host was not accessed or independently audited afterwards.

This accepts the two-team/two-challenge private rehearsal, including common
SSH/SFTP, real encrypted peers, independent service starts, approved theme,
scoped edits/restarts/source resets and legitimate/history checks. It does not
accept an external participant solve or the 100-plus-team, 5-6-challenge event.
The fixture is temporary and timed, with automatic teardown. Event deployment,
final challenge delivery, host sizing/load, actual access distribution and a
rehearsed operational recovery plan remain release work. See READY01-READY05 in
the main checklist and the existing event capacity plan.

Evidence: [native private multi-service final pass](../infra/evidence/native-multi-service-pass-20261110.json).
