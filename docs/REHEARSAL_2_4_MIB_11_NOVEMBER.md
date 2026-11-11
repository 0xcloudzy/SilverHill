# Fresh 2+4 MiB rehearsal — 11 November 2026

**Completed:** final exports and cleanup receipts confirm all 30 rounds had
60/60 OK results. Team01 finished first with +8 offense and four captures;
automatic cleanup completed without errors. Old access is retired: do not repeat
this package's setup or reuse its keys. Commands below document the completed run.
See [the final resource and scoring report](SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md)
and [the next testing plan](WRAPUP_12_NOVEMBER.md).

Package: `self-rehearsal-60-20261111-10`.
Project: `silverhill-rehearsal-multi-86125b9bb1b7`.
Archive SHA256: `79b1d8598adc813c2fb2232fa3933d1ecba01225b534db4a837fb24c9df65d95`.

Ten teams, six applications per team, two device VPN profiles per team. Each
service receives 2 MiB source and 4 MiB data with explicit 1024-byte filesystem
blocks and a verified 1 MiB journal. Team stores reserve 360 MiB; shared platform
storage adds 576 MiB: **936 MiB total**. The organizer supplied successful native
`ready-for-participants` status with these exact source/data allocations. All 60
apps were subsequently started before scoring. Actual laptop VPN connectivity,
key-authenticated own-service status and protocol README download passed.
The scored session ran from **11 November 23:15:53 IST to
12 November 00:15:53 IST** (17:45:53–18:45:53 UTC). Its initial private board
was reachable during play. The first completed scoreboard round (tick 0) shows all 60 service
cells up and positive SLA points for all ten teams, independently read through
the participant VPN feed. Source download of TelemetryHub's protocol README
matches the prepared package. Initial startup recovery did not occur in that
published round.
The observed hour and final cleanup passed; deliberate quota pressure,
five-hour growth and final-roster capacity remain separate acceptance gates.

## 1. Upload and setup — organizer

Windows PowerShell:

```powershell
scp -r "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\deploy\self-rehearsal-60-20261111-10" hackon0013@4.187.169.60:silverhill/artifacts/
```

VM terminal:

```bash
again() {
  bash "$HOME/silverhill/artifacts/self-rehearsal-60-20261111-10/silverhill.sh" "$@"
}
again setup
again status
```

These setup steps have already been executed for this package. Do not repeat
setup. `armed`/`running` describe preparation; check only `again status` until
`ready-for-participants`. In a new VM terminal, redefine `again` and use status,
not setup. Existing or partially created stores are preserved, never reformatted.

## 2. Download fresh credentials — organizer laptop

```powershell
python "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\self-rehearsal-60-20261111-10\friends_rehearsal_client.py"
```

Enter the VM password only in that terminal. The ten numbered ZIPs download to:

```text
C:\Users\sidsh\SilverHill-Rehearsal-Packs\silverhill-rehearsal-multi-86125b9bb1b7
```

Give each team only its matching ZIP. Extract Team01.zip once into Team01 in
that folder. Deactivate old WireGuard profiles; import and activate the new
Team01/SilverHill60-Team01-Device1.conf. Old keys/profiles are retired. Each
additional laptop must use its own supplied device profile.

## 3. Connect and prepare applications — participant and organizer

Participant laptop PowerShell, inside the new Team01 folder:

```powershell
icacls .\team-key /inheritance:r
icacls .\team-key /grant:r "$($env:USERNAME):(R)"
ssh -F ssh_config -t silverhill-team
```

Source folders under `/workspace/challenges/` now include a normal-protocol
README for each service. Saving code loads it only after a service restart;
an image rebuild is not needed. Keep dependencies and large unrelated files
outside the small source filesystem.

Organizer VM terminal:

```bash
again start-apps
again metrics
```

This explicitly starts all 60 apps during unscored preparation. It verifies
the real storage identities and small filesystem journals before starting
containers. Expect count 60 and scoring_started false. If storage validation
fails, preserve its actual error; never reformat or repeat setup to bypass it.

Participant laptop PowerShell, inside Team01:

```powershell
python check_connection.py --team 1 --service bit-vault
python check_connection.py --team 2 --service bit-vault
```

Both should report connected. These open TCP connections and send no application
requests. Confirm VPN, SSH, source access and application connectivity before
starting the clock. Application starts may take a few seconds.

## 4. Start the scored hour — organizer

Once participants are connected and the applications are ready:

```bash
again start --minutes 60
again status
```

Record the returned real start/end times. This is one new game with fresh data
and scoring; the prior cleaned-up game is not resumed. The hour starts after
platform initialization, with a short common lead-in. Do not repeat start after
a partial failure. Apps started in preparation keep their data and running state.

With VPN active, open the rehearsal scoreboard:

```text
http://10.78.0.20:8080/competition/scoreboard/
```

This differs from the public official-event website, whose rankings remain gated
until 14 November. The public website is independent of this disposable session.
After the first completed 120-second round:

```bash
again health
again metrics
```

A completed healthy round has 60 finished checks and 60 OK results. Pending rows
inside a round are normal. Historical failures must remain visible; do not reset
the database to erase them. The board checks for newer rounds every 15 seconds.

## 5. Useful exercises during the session

- Download, edit and upload one service's source; restart it and observe the
  next completed checker result. Keep prior data intact.
- Stop and restart only your assigned service; observe its SLA status relative
  to other services. Coordinate changes and respect the service-control cooldown.
- Read the provided protocol README and test legitimate owner access. Published
  locators come from the VPN-only `/competition/teams.json` feed; they are not
  authentication tokens or secret flags and must not be inferred from the tick.
- Observe a legitimate accepted capture and its later score change. Requests
  to opponent services run from the VPN-connected laptop; the editing workspace
  intentionally has no general network access. Submission is TCP 10.78.0.10:6666.
- Check source-reset behavior: starter source returns while application data
  remains. Keep a local copy of any patch before requesting a source reset.

The run continuously records CPU/RAM, aggregate source/data use and now each
individual source/data filesystem's byte/inode use. This enables an actual
busiest-instance high-water analysis, which the older aggregate sampler lacked.
Readings remain snapshots; they cannot prove that brief events never happened.

## 6. Natural completion and report collection

Let the hour finish naturally. Final scores, per-round checks/capture counts and
resource snapshots are retained before disposable data is deleted. The run
refuses disposable deletion if the required final-score export is missing.

```bash
again status
```

Expected: finished-disposable-rehearsal, empty cleanup_errors, keys retired and
disposable_data_deleted true. The VM and independent public website stay online.
If cleanup fails, retain the database and reports for diagnosis.

Windows PowerShell, after successful cleanup:

```powershell
python "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\collect_one_hour_report.py" --package "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\self-rehearsal-60-20261111-10"
```

This downloads resource/cleanup reports read-only for this exact package.
Final score exports and scoring-summary.json remain in the VM stage for separate
review. A later fresh session requires a fresh package/keys/storage; this package
has one session and refuses reinitialization. The separate retained friends
rehearsal and all earlier stores remain distinct.

## Validation scope

47 focused Linux unit checks passed before packaging; four focused format checks
passed again after the formatter correction. Exact production provisioning,
root/private storage, UID1000 edits, save/reload, detach/attach and wrong-journal
refusal passed with actual local loop mounts and mocked Docker volume metadata.
The frozen package passed Linux checksum/CLI/contracts, start-during-preparation,
missing-final deletion refusal and session rerun/expiry checks. Six services
separately passed 180 accelerated local legitimate checker rounds on 4 MiB data
filesystems, including recovery after exhaustion. These do not establish native
gameplay or five-hour/final-roster capacity. Initial native 2+4 provisioning is
accepted from the organizer's supplied ready status; the new hour is still open.
