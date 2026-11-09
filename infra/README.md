# SilverHill infrastructure

This directory continues the AWS/FAUST work. Challenge authoring is intentionally outside this implementation; see [handover.md](../handover.md).

**New local preparation:** [team-container setup and access](WORKSPACES.md) covers the 110-team planning update. Diagnostic generators now accept up to 250 teams; VPN enrollment supports actual per-team counts of 1..6 devices. After the earlier failed diagnostics and measured helper PID-limit correction, the corrected three-team SSH/gVisor pilot passed all six source resets and 13 checkpoints. Durable storage and remaining isolation gates stay open; see the root checklist.

[Bounded team storage](STORAGE.md) is implemented, with a completed
[384-MiB disk pilot](pilot/STORAGE_PILOT.md), now passed on Linux/gVisor with all
eight checks. Disk-backed SSH passed 19 checks and a real storage-first reboot
passed seven controlled-fixture checks. All 52 local tests pass. Final real-service
recovery, isolation and event-scale storage remain unverified. New workspace plans
require storage verification, Docker restart stays `no`, and a reviewed systemd
startup template attaches/verifies storage before starting declared team services.

The generated deployment is an **isolated diagnostic rehearsal**, not the final multi-host event. It uses the already-tested, pinned FAUST image and its upstream Practice Store example. No cloud fleet is purchased by these tools. It never resets `silverhill-dev`.

## Rehearsal

On the AWS development host, with this directory uploaded:

```bash
python3 infra/generate.py --teams 3 --out ~/ad-ctf/silverhill-rehearsal-3
cd ~/ad-ctf/silverhill-rehearsal-3
sudo docker compose config --quiet
sudo docker compose up -d --wait db
sudo docker compose run --rm init
sudo docker compose up -d --wait
sudo docker compose exec -T web python /demo/start_game.py --minutes 16
sudo docker compose exec -T web python /demo/status.py
```

The website binds **127.0.0.1:19091**, separate from the existing demo's 9090. Forward it over SSH to a free laptop port. The generated app has no administrator login until one is explicitly created. Team website users have unusable passwords; this is synthetic data.

Game duration must contain whole rounds. With two-minute rounds, use an even minute count; the clock helper rejects odd counts so a test cannot end halfway through a round's distributed checker launches.

The generator refuses an existing output directory. Use a fresh directory/project per run; overlapping generated runs use the same game subnet and cannot run simultaneously. Stop the preceding rehearsal before moving from three to 50 teams, then remove its containers/networks with `docker compose down` **without `-v`**. Its database remains available for recovery.

`infra/operate.py --project-dir PATH status|backup|restore-check|stop` provides bounded organizer operations. `restore-check` validates a fresh backup in a separate no-network PostgreSQL container and compares exact row counts. Backups contain secrets; keep them private. Copy a completed backup off the server before treating recovery as protected against host loss.

`recover.py --backup BACKUP_DIR --out NEW_PROJECT_DIR --port 19092` restores a verified archive into a fresh database/web/static project and checks the original snapshot's exact row counts and HTTP endpoints. It rejects reused output directories, path traversal, links and unexpected archive members. It intentionally leaves engine workers and target services stopped: real service data recovery needs the authors' persistent-data backup, and game-clock recovery must be deliberate. Required image IDs must already be loaded from the existing private image bundle.

## Participant networking

`vpn_lab.py` exercises real WireGuard handshakes and forwarding rules in temporary Linux network namespaces. It installs no host firewall rules and leaves the existing Docker networks alone. Requires root, `ip`, `iptables`, and `wg` (`wireguard-tools` on Ubuntu).

The model assigns one WireGuard key and one exact /32 per participant device. Each team has a /24 address range. The gateway translates each team's traffic to a **different** game address ending `.254`, preserving team identity for FAUST. No participant-to-participant forwarding, management access or generic Internet forwarding is permitted. This lab is a routing/policy test; it does not establish a public endpoint, venue connectivity or final multi-host isolation.

`peers.py` creates private per-device bundles using `wg`, with a preshared key per peer, split routing and a 1380-byte MTU. Use `--roster` for actual variable counts (2..250 teams, 1..6 devices each); the old uniform mode remains available for diagnostics. Keep output outside this workspace and distribute each device's file only to its assigned team. `gateway.py start|stop` attaches its namespace to a generated game bridge; `vpn_integration.py` tests two generated peers against real services/submission using local UDP transport. Stop the gateway **before** removing its Docker game network. Gateway startup must be repeated after a host reboot; no boot service or public ingress is installed by these tools. The completed live test remains 50 teams/four devices; raising generator bounds is not a larger live-capacity result.

`vpn_integration.py --all-devices` checks all 200 device identities sequentially; this is not a 200-client concurrency benchmark. `--check-web` also checks the participant scoreboard and blocked organizer route. `revoke_peer.py` removes one device's key from both persistent server configuration and the live gateway; test its rejection again after a gateway restart. The test bundle's team 50/device 4 has deliberately been revoked and must not be assigned to a participant.

The participant proxy at **10.78.0.20:8080** exposes only the public home/scoreboard/status/team-ID routes and static files. All other routes and write methods return 403; cookies are stripped. It runs without root or capabilities, with read-only application/config/static mounts and bounded temporary storage. It publishes no host port. `add_participant_web.py` adds this service to an older generated diagnostic; `participant_web_check.py` verifies allowed/denied routes. `gateway.py reload-policy` applies the tested route policy only inside the owned gateway namespace.

The namespace design follows [WireGuard's documented UDP-socket behaviour](https://www.wireguard.com/netns/). The isolated namespace keeps its forwarding rules separate from [Docker's host firewall rules](https://docs.docker.com/engine/network/firewall-iptables/). These references explain the design; executed test reports establish its current validation scope.

`fault_test.py` intentionally stops only the last synthetic team's service, observes a fresh DOWN result, restarts it in a `finally` block and observes OK/RECOVERING. Run it only during an explicitly disposable rehearsal. The example is in-memory: recovery does not demonstrate persistent challenge data.

`expiry_check.py`, run inside the pinned FAUST image with no network, tests the actual master flag-generation path and expiration boundary using synthetic inputs and a mocked database/clock. It confirms that the model's `Currently unused` description of `valid_ticks` is stale; the master really uses that field.

`scoring_benchmark.py` creates the **actual migrated FAUST schema** in a temporary no-network PostgreSQL instance, seeds 50 teams × 150 ticks (five hours of data at two-minute rounds), and records real scoring duration plus correctness. The default worst-case dataset gives every opponent one capture of every flag: 367,500 captures for one service. It removes the temporary containers afterwards. This tests accumulated data volume, not five hours of elapsed operation, real challenge traffic or venue capacity.

`guard_check.py` verifies that odd-minute duration, existing-clock reset and output-directory reuse are rejected without changing the clock/configuration/secrets. `final_report.py` records per-tick totals, missing checks and checker OOM/restart/memory evidence. `export_evidence.py` prepares redacted reports for download. `save_private_backup.py`, run on the laptop, copies a backup and peer bundle into an already restricted folder outside OneDrive and verifies checksums without printing private contents.

## Pending event gates

Real services/checkers and their resource profiles; final defensive-access model; current AWS credit/quota confirmation; multi-host placement; public VPN endpoint and real-device onboarding; persistent service recovery; full five-hour rehearsal; venue failover; final rules and release freeze. The existing host shutdown timer must not be silently extended to fit a test.


8 November gateway integration preparation: the native common SSH/SFTP and
separate encrypted-peer scopes have passed. Actual gateway startup/stop and real
relay bytes now pass a local kernel component check; the
[native lifecycle package](pilot/NATIVE_GATEWAY_LIFECYCLE.md)
now passes all three native checks with clean restoration. Full combined VPN/workspace/game acceptance,
external devices and the aggregate connection/memory budget remain open. The
current Linux/root offline suite passes all 375 tests.

9 November combined rehearsal: revision5 passed its first four groups, including
real checker flags and diagnostic capture/scoreboard changes, then stopped on
guard-priority drift. Cleanup restored the host. Revision6 is prepared with both
bridges created before strict guard installation, phase diagnostics and explicit
backup/recovery of only known prior source edits. Combined patch/history/reset,
external participant solve and event capacity remain open. See
[the current rehearsal instructions](pilot/NATIVE_PARTICIPANT_STACK.md).

9 November update: revision6 now passes all seven combined native groups and
independent cleanup, including encrypted SSH/SFTP, actual controller/checker,
diagnostic accepted capture/scoreboard, defensive patch/history and retained-data
source resets. All six strict guard checkpoints pass. [Native evidence](evidence/azure-arm-participant-stack-20261108-6.json).
The earlier preparation entry is historical. External-device intended solving,
traffic/connection limits, durable recovery and final capacity remain open.

Next: [manual laptop session](pilot/NATIVE_LAPTOP_SESSION.md), with the [participant walkthrough](../docs/LAPTOP_WALKTHROUGH.md). Prepared locally; actual external-device/participant solve remains pending.

9 November: external laptop VPN handshake observed, but first manual web rehearsal failed on old nine-minute container limits; cleanup passed. [Corrected revision2](pilot/NATIVE_LAPTOP_SESSION.md) is prepared with aligned finite deadlines and rendered-page/process health checks. Participant play remains pending.
