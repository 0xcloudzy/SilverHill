# Fresh 60-minute scoring rehearsal

Prepared package: `self-rehearsal-60-20261111-7`.
Project: `silverhill-rehearsal-multi-9019ab9396e8`.
Archive SHA256: `1d2938061bb40b7972f1f1ad07839c01ed31d27c11186faa9b399ad887ebf679`.
This fresh package is independent of the completed original run and the retained
friends package. It allocates 960 MiB team filesystems plus 576 MiB platform
filesystems. All applications initially remain stopped; starting scoring does
not implicitly start them. The official public website stays online and gated.

## 1 Upload and prepare

In Windows PowerShell:

```powershell
scp -r "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\deploy\self-rehearsal-60-20261111-7" hackon0013@4.187.169.60:silverhill/artifacts/
```

In the organizer VM terminal:

```bash
recheck() {
  bash "$HOME/silverhill/artifacts/self-rehearsal-60-20261111-7/silverhill.sh" "$@"
}
recheck setup
recheck status
```

Repeat only `recheck status` until `ready-for-participants`. Do not repeat setup
after a partial failure. The game clock has not begun. This reuses the installed
VPN listener permission; no public challenge port needs opening in Azure.

## 2 Download fresh participant credentials

In Windows PowerShell:

```powershell
python "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\self-rehearsal-60-20261111-7\friends_rehearsal_client.py"
```

Extract Team01.zip from the returned new project folder. Deactivate the expired
VPN profile. Import the new Team01 Device1 profile; rename its local file before
import if the old tunnel has the same name. Activate only the new profile.
Follow the pack's SSH-key permissions instructions and connect using its new
`ssh_config`. Old rehearsal keys will not authenticate.

## 3 Prepare and check the application path

In the Team01 participant SSH workspace, start BitVault:

```text
silverhill start bit-vault
silverhill status bit-vault
```

From Windows PowerShell in the new extracted Team01 folder:

```powershell
python check_connection.py --team 1 --service bit-vault
```

This opens one TCP connection and sends no application request. A timeout here
must be investigated before interpreting an application client's error. The
current client inspected after its 13:31:04 UTC update has a matching 16-byte
header. The older header warning does not apply to this version. TCP success
alone does not establish application behavior or a successful solve. A later
user-reported status-2 reply means the requested record was not found.

## 4 Start the full hour and all applications

After VPN/SSH and the own-team connection check succeed, in the VM terminal:

```bash
recheck start --minutes 60
recheck start-apps
recheck status
```

Use both commands: the second explicitly starts all 60 applications. The start
result gives the actual scoring start/end. Initial cold startup may overlap a
checker round; document it rather than resetting the scoring database. Existing
historical checks can take several further rounds to recover after missed data.

From participant PowerShell:

```powershell
python check_connection.py --team 2 --service bit-vault
```

Open `http://10.78.0.20:8080/competition/scoreboard/` while connected to the VPN.
This is the rehearsal board, separate from the official public board. Its new
script checks the real engine feed every 15 seconds and reloads on a newer tick;
it shows a notice when updates are unavailable. Scoring rounds are 120 seconds,
so polling does not make rounds finish every 15 seconds. Teams with identical
results can remain tied even while their scores and round number advance.

Keep the board open across at least three completed rounds. Check that the round
number and SLA/total values advance and every team/service cell remains visible.
For a controlled service interruption, stop and later restart only a service
assigned to Team01. Record the round and compare its later status/SLA with other
services. Do not erase history to force recovery or fabricate capture scores.
An offense-score update requires a legitimate accepted capture; this document
and the assistant do not execute or supply an attack.

In the VM terminal, inspect:

```bash
recheck health
recheck metrics
```

For a fully completed healthy round expect 60 finished checker pairs, 60 OK and
zero non-OK. Pending rows during a round are normal. A row count alone does not
prove a participant completed a solve or patched a vulnerability.

## 5 Natural finish, preserved reports and cleanup

Let the full hour finish naturally. Before disposable database removal, this
package closes scoring writers, runs the same native final-score calculation
and event-end capture cutoff used by the public publisher, and preserves an
immutable final JSON/native HTML snapshot. It also saves per-round checker
counts, raw capture-row count, live score history and resource measurements.
These rehearsal snapshots do not publish to the official website.

The normal cleanup removes this disposable run's containers, networking, keys
and bounded data while preserving reports. It refuses data deletion if a started
run lacks its required final export. In that case inspect the recorded failure;
do not delete its database to make cleanup appear successful. Early manual end
is an exceptional path and may require retained-data inspection.

After the cleanup interval:

```bash
recheck status
```

Require `finished-disposable-rehearsal`, empty `cleanup_errors` and
`disposable_data_deleted: true`. Record any failure verbatim. Final score exports
remain under the installed stage's `scoreboard-report/`; metrics, score history
and `scoring-summary.json` stay alongside them. The private VPN board closes
with rehearsal access; the independent official public website remains visible.
The saved frozen rehearsal board can be downloaded for local inspection.

## Preparation evidence

The Linux bundle/CLI validator checks all checksums, stage contracts and missing
final-export deletion refusal. Focused score-report tests cover live export,
writer shutdown before final export, immutable final data and pre-start gating.
JavaScript checks cover newer-round reload, unchanged rounds and update outage
recovery. Actual local Nginx HTTP smoke verifies the new script is served and
injected while private routes/writes remain blocked. These are local checks;
the VM run and laptop path still need their actual execution results.

## Observed cleanup outcome — 11 November 2026

The organizer supplied the latest run's final VM status:
`finished-disposable-rehearsal`, empty `cleanup_errors`,
`disposable_data_deleted: true`, and `storage_retained: false`.
Platform status shows expired, zero running containers and zero containers.
Original inventory and host networking were preserved/restored, and temporary
private keys were retired. This confirms automatic cleanup for the latest
60-minute, ten-team, six-service 8+8 MiB run; no manual cleanup is required.

The stored session `phase: running` and `public_ports_opened: true` are historical
session fields, not evidence of active access after this completed cleanup.
The VM remains available. The independent public website is outside this cleanup;
its current uptime was not checked. Final score exports, full checker history
and resource measurements still need collection/review before reporting run-wide
results or capacity. Earlier preparation-only statements above retain their
original scope. Evidence: `infra/evidence/recheck-cleanup-20261111.json`.

The organizer subsequently collected 114 saved resource snapshots read-only.
Full-hour CPU averaged 49.35%, with a 95.88% interval peak; host RAM averaged
3584.65 MiB and peaked at 5015.49 MiB. All 60 applications were visible for
approximately 59 minutes. The 8+8 MiB profile therefore has native one-hour
resource evidence; final-roster/five-hour/participant-pressure acceptance remains
open. See [resource report](RECHECK_RESOURCE_REPORT_11_NOVEMBER.md).
