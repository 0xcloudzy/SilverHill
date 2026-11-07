# SilverHill

Attack–defence CTF infrastructure built around the
[FAUST Gameserver](https://github.com/fausecteam/ctf-gameserver).

SilverHill provides isolated diagnostic deployments, WireGuard team identities,
restricted application access, backup/recovery and measured rehearsal tooling.
Latest registration is **90 teams and 206 participants**. Today's deployment
target is SecretBin's full participant flow. The current 80-team tooling limit
must be raised and capacity verified before provisioning the event roster.

**Status: under development.** A short 50-team synthetic rehearsal passed; final
challenge capacity and a complete five-hour event have not been validated.
The corrected reset helper passed all six resets across three teams and two
cycles. Three-team bounded disk, storage-aware SSH and controlled host reboot
have passed; final isolation, real-service storage/recovery and scale remain open.

Local AWS-to-Azure preparation now supports explicit amd64/arm64 image locks,
native-platform startup refusal, read-only host checks and private stdlib-service
builds. Native ARM/gVisor smoke and bounded files/persistence probes have passed;
final Azure deployment remains open. See [portability and access gates](docs/CLOUD_PORTABILITY.md).

The [common team workspace](docs/COMMON_WORKSPACE.md) is implemented locally.
A two-team runc fixture passed source sharing, stopped-service access and scoped
controls. Separate engine/checker/submission/scoreboard wiring passed using an
organizer test flag. Native ARM source sharing and persistence also passed. New
SSH, the separate B27 RPC-parent pipe path and a participant solve remain open.
Native service controls and scoped reset-fault recovery have passed. The workspace
runtime is registered; all four [native transport checks](infra/pilot/NATIVE_CONTROL_TRANSPORT.md)
passed with synthetic status replies, retained restrictions and clean fixture
removal. Real service-worker results are recorded below; both earlier failed
transport runs are retained in the evidence history.
The [real service-worker/clean-reset package](infra/pilot/NATIVE_SERVICE_CONTROLS.md)
passed all six native functional checks in revision 2, including live reset pause
and data retention. Controller shutdown timed out; the original run remains
failed-cleanup in history. Subsequent [targeted recovery](infra/pilot/SERVICE_CONTROL_RECOVERY.md)
passed: temporary configuration removed, all 46 stopped originals preserved,
zero containers running and source/data volumes/images unchanged. The subsequent
[shutdown-only check](infra/pilot/NATIVE_CONTROL_SHUTDOWN.md) passed natively:
idle and in-flight disabled-request cases exited normally, removed their sockets
and preserved the 46 stopped originals. The subsequent
[native reset-fault/request-limit run](infra/pilot/NATIVE_RESET_FAULTS.md) passed
six checks with complete cleanup, including explicit error/timeout/TERM and
direct-worker KILL recovery. RPC-parent inherited-pipe acceptance remains B27.

[Failure behavior](docs/FAILURE_BEHAVIOR.md) requires explicit errors for failed or
uncertain critical operations. A failed reset now leaves a stopped app stopped;
restart requires confirmed helper success and successful cleanup. Native fault
acceptance passed within the package's declared two-team scope. The revised
controller was included, but its RPC signal-killed-worker output branch remains
separate under B27; the direct-worker KILL fixture does not test that pipe path.
That pipe bug is now reproduced/fixed locally; the [single B27 native package](infra/pilot/NATIVE_RPC_PIPE.md)
is ready. Native execution remains pending, followed by common SSH entry.

## Components

- Docker Compose diagnostics using pinned, already-loaded images and private backends.
- Per-device WireGuard enrollment with per-team source mapping and revocation tests.
- Restricted participant website routes, separate from organizer administration.
- Verified challenge-bridge allowlists, host/IPv6 restrictions and guarded startup.
- gVisor team workspaces: application-user source editing, logs, restart and source reset.
- Bounded source/data storage with measured disk/inode limits and mount identity guards.
- Disabled-by-default participant access and reviewed storage-first startup templates.
- Consistent database snapshots, isolated restore checks and private off-host backup tools.
- Monitoring, complete-round guards, expiry checks and synthetic scoring benchmarks.

FAUST supplies the game engine; real event services/checkers are provided separately
by challenge authors. The bundled Practice Store and HTTP fixture are diagnostics.

Authors: start with the self-contained [Challenge Author Guide](challenges/CHALLENGE_AUTHOR_GUIDE.md)
or its [shareable PDF](challenges/SilverHill_Challenge_Author_Guide.pdf) for the runtime,
network/storage contract, checker API, packaging examples and acceptance checklist.

## What has been verified

| Check | Result | Scope |
| --- | --- | --- |
| Local automated suite | 229 tests: all pass on Linux/root; 210 pass and 19 Linux/root-specific skips on Windows | RPC descendant-pipe cleanup/ownership and B27 package guards; reset-fault, pidfd/listener, shutdown/deadline, recovery, supervisor, socket and installer checks |
| Short engine rehearsal | 300/300 checks OK; zero missing results/restarts/OOM | 50 teams, one synthetic service, 12 minutes |
| VPN identity integration | 200 test identities passed sequentially | Private transport; not concurrent Internet clients |
| Team access pilot | Login, UID, edit, restart and access restrictions passed | Three private neutral fixtures |
| Corrected source reset | Six of six resets passed; data and logs retained | Three teams × two cycles; RAM storage, neutral fixture |
| Reset startup comparison | PID pressure observed at 32; two passes at 64 | Standalone helper; earlier failures retained |
| Bounded disk pilot | Eight checks passed; block/inode limits and restart/reset/remount retention | Three neutral teams, 384 MiB; later SSH/reboot results below |
| Disk-backed SSH | 19 checkpoints and six resets passed; forwarding/storage/identity refusals verified | Three loopback teams; final WAN access still open |
| Real host reboot | Seven fixture checks passed; disks attached before automatic app startup; data retained | Three teams; report preserved from SSH stdout; SCP transfer issue recorded |
| Reset fault recovery | Four unsafe refusals, locking and SIGTERM/SIGKILL recovery passed; focused timeout/normal-reset tail passed | Attempt 2 retains failed assertion status; attempt 3 passed 12 checks; [scope](infra/evidence/access-faults-20261102-analysis.md) |
| Service egress guard | 19 live checks passed; intended attacks/checking work, live negative TCP/UDP sentinels blocked | Two neutral teams, one synthetic backend/laptop/API; final routes/devices and real-service integration open |
| Guarded real reboot | Actual boot, automatic bridge/guard/storage-first startup, retained data and refusals passed | Raw combined report remains failed at DNS control; [separate follow-up](infra/evidence/guarded-boot-dns-20261102-analysis.md) passed |
| DNS containment | Six focused checks passed; upstream/detector positive controls, zero guarded escapes | Synthetic single-host UDP/TCP DNS; all team apps stay gVisor |
| SSH edge/submission protocols | 18 checks passed; actual forwarding refusals, INV/OWN/OLD/OK/DUP and exact captures | Loopback fixture and fresh database; [scope](infra/evidence/prechallenge-batch-20261102-analysis.md) |
| First real-service integration | Seven core gVisor/SSH/storage/guard checks and 15 checker runs passed | Overall stress run failed; [pressure evidence and limitations](infra/evidence/real-service-gvisor-20261103-analysis.md); final acceptance open |
| Actual Windows VPN and SSH | Authenticated real-device service access, team shell and restart retention; host-management/cross-team refusals passed | Two bounded sessions; manual reset pending; [evidence](infra/evidence/participant-vpn-20261103-summary.json) |
| Backup/recovery | Consistent snapshots, exact-count restores and off-host checksums | Diagnostic DB/config; final service recovery pending |

The [bounded disk-storage pilot](infra/pilot/STORAGE_PILOT.md) passed all eight
checks. Disk-backed SSH passed 19 checks and a real three-team reboot passed seven.
Real-challenge recovery, final network isolation and event volume scale remain open.
The [network guard](infra/NETWORK_GUARD.md) passes a controlled single-host fixture;
its [evidence](infra/evidence/network-isolation-20261102-analysis.md) distinguishes
that result from final event isolation.
Live reset-fault checks also verify existing-channel report checksums and final
poweroff, closing the later transport gate without changing earlier provenance.
See the [operator walkthrough](docs/operator_walkthrough.md) for the data path and
[pre-challenge handoff](docs/PRE_CHALLENGE_HANDOFF.md) for what is ready and what follows.

See [test results](docs/test_results.md), the living [checklist](checked_test.md)
and [remaining readiness gates](infra/READINESS.md). Failed/partial runs are retained.

## Run the local checks

Use Python 3.11 or newer from the repository root:

```text
python -B -m unittest discover -s infra/tests -v
```

The local suite does not start Docker, connect to AWS or generate real VPN keys.
Linux/root runtime tests are separate organizer-run operations with explicit
approval, bounded runtime, cleanup and a host shutdown deadline.

## Runtime prerequisites

Operational tools target Linux with Docker/Compose, Python, OpenSSH/sudo and,
where applicable, WireGuard and an installed gVisor runtime. Some engine-specific
diagnostics run inside the pinned FAUST image rather than on the laptop.

The recorded image IDs identify tested local artifacts. Images and private backups
are not distributed by this repository; operators must supply compatible approved
images and review the deployment settings. Do not assume a fresh clone is a ready
event deployment. Example paths/hostnames in documentation require local adjustment.

Keep generated secrets/configuration and backup archives outside this checkout.
Do not add host credentials, participant VPN keys, live flags or private dumps.
No cloud provisioning or paid test workflow runs automatically from this repository.

## Project records

- [Architecture](docs/architecture.md)
- [AWS credit/runtime budget](docs/aws_budget.md)
- [Mumbai migration preparation](docs/MUMBAI_MIGRATION.md)
- [Participant enrollment and private delivery](docs/PARTICIPANT_ONBOARDING.md)
- [Implementation/import stages](docs/implementation_stages.md)
- [Infrastructure operations](infra/README.md)
- [Team workspaces](infra/WORKSPACES.md)
- [Participant VPN integration](infra/PARTICIPANT_VPN.md)
- [Challenge-author contract](handover.md)
- [Decisions](decisions.md) and [technical reference](tech.md)
- [Third-party attribution and licenses](THIRD_PARTY_NOTICES.md)

The initial import uses seven logical commits with current timestamps, rather
than invented historical dates. The earlier broker comes from the saved first
pilot artifact so the actual one-line PID-limit correction remains reviewable.
