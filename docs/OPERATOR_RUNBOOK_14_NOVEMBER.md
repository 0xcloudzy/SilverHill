# SilverHill operator runbook — preparation copy

Event: **14 November 2026, 12:00–17:00 IST**. This is an operator reference for
the supported lifecycle, not approval to install the provisional candidates.
The final challenge set, device policy, host resources and live acceptance are
still pending. Participant credentials have not been generated for this release.

## Before native installation

- Select one final team roster and challenge set. The current private 75/104-team
  packages use the six rehearsed services provisionally; 75 is a capacity fixture,
  not a decision to admit only the first 75 registered teams.
- Verify owner-approved VM size/architecture, static public endpoint, disk type/
  free space and budget after resize. Preserve existing disks/configuration.
- The test candidate reserves 4 GiB DB plus 256 MiB static and 2+4 MiB per
  team/service. Accept the DB candidate with real scoring/submissions before
  freezing it. The generic builder's default remains 8 GiB.
- Verify the final package/archive hashes. Do not reuse the older two-service
  packages, expired rehearsal packages or retired participant keys.
- Prepare the actual team mapping, distinct device profiles and private captain
  distribution. Do not label registered participants as confirmed VPN devices.
- Confirm check-in/setup timing, source-reset effects, round/flag lifetime, ties,
  allowed traffic/targets and outage handling before public release.

The event installer only copies files. Team storage seeding/mount verification,
network guard, common-workspace runtime/control, SFTP gate, VPN enrollment and
restricted SSH must be installed/verified separately before initializing the
platform. Do not enable access by editing a policy before those checks.

## Native lifecycle reference

After the exact final installation is approved and its prerequisites are ready,
set `EVENT_STAGE` to the actual installed root-owned event path. Do not substitute
a rehearsal stage. Example stage names are not a deployment instruction.

```bash
EVENT_STAGE=/opt/silverhill-events/ACTUAL_APPROVED_EVENT_NAME
event() {
  sudo python3 -I -B "$EVENT_STAGE/event_runtime.py" "$@" \
    --stage "$EVENT_STAGE" --expected-host hack0n2025-vm
}
event status
```

Supported operations are `provision-platform`, `initialize`, `start`, `status`
and `stop`. For the explicit 4+0.25 GiB candidate, provisioning uses
`event provision-platform --max-total-mib 4352`. This creates bounded storage
only on a fresh approved stage and refuses existing/conflicting state.

Use `event initialize` exactly once for a new event DB after storage/guard/team
prerequisites pass. It refuses existing game data. `event start` requires prior
initialization and rechecks prerequisites; it never resets the database or
automatically starts participant applications. Use `event status` to verify.

The official package's scoring window is fixed to tomorrow. Today's scaled
rehearsal must use a separately prepared fresh test stage and test clock. Do not
change the official window in place to simulate the load test.

## Final participant check

Use an issued event pack on an external laptop/venue network. Verify VPN/SSH,
all distributed protocol READMEs, download/edit/upload/restart, permitted opponent
connectivity, a real accepted capture and score update. Confirm a loaded defense
blocks the intended flaw while legitimate/history checks remain healthy. Check
wrong-team management and forbidden infrastructure targets remain blocked.

Prepare workspaces and service access before the common start. If the scored
window is 12:00–17:00, unscored setup must finish before 12:00. Never restart setup
or rerun initialization to repair a startup error; preserve the error and state.

## Bind and monitor scores

After the actual official stage exists, use the separately installed publisher:

```bash
sudo python3 -I -B /opt/silverhill-public-site/public_site_install.py link \
  --event-stage "$EVENT_STAGE"
sudo systemctl status silverhill-public-site.service --no-pager
sudo systemctl status silverhill-score-publisher.service --no-pager
```

Verify the actual native private board and public schedule/live-source state.
The publisher refuses rehearsal dates. Before game time the public board should
remain gated. During play confirm real updates, not synthetic preview results.

Monitor `event status`, `free -m`, `df -h /var/lib`, bounded `docker stats
--no-stream`, checker/submission failures, missed rounds and response latency.
Watch the DB filesystem separately from host free space. Record WireGuard
traffic, loss/reconnects and venue symptoms during capacity testing. Do not expose
private feeds, admin endpoints, `.env` or participant packs on the public site.

## Backup and recovery acceptance

Before release, take a consistent PostgreSQL dump using the native `pg_dump`
inside the validated event DB container. Back up the original `.env`, locked
configuration, team mapping and required team persistent data privately. A live
recursive copy of PostgreSQL files is not a consistent database backup.

Restore the dump to a separate isolated scratch database and verify team/flag/
capture counts and expected scoring state before marking backup acceptance.
Team-data consistency needs a coordinated snapshot/quiesce policy. Keep backup
files outside the same failure domain and account for their disk use.

For a supported restart, preserve the original secrets, DB and team stores;
restore mounts and guards before access, then use the existing initialized
lifecycle. Do not regenerate `.env` or reset the DB. Outage compensation and any
pause/resume behavior require the agreed event policy; no new pause command is
assumed by this runbook. Assign a primary operator, backup operator and owner
contact before participants arrive.

## End of event

At 17:00 the bound publisher closes scoring writers and freezes final results.
Confirm successful final export before stopping remaining event services or
retiring access. `event stop` stops only validated/bound event containers and
does not remove volumes/files. The independent deadline currently has a
30-minute grace; it is not proof that credentials are revoked at exactly 17:00.

Retire event VPN/SSH access through the approved enrollment process, retain
final results/backups and leave the independent public final board running as
agreed. Rehearsal-style disposable deletion is not the production stop action.
Arrange owner-approved downsize afterward without deleting retained event data.
