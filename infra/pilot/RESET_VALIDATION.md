# Corrected reset validation — completed and passed

The startup probe captured PID ceiling pressure: a failed 32-slot helper recorded
20 limit events. Both 64-slot cases passed; one used 34 slots. Another 32-slot
attempt passed, so startup demand varies. The local broker now gives the trusted
source-reset helper a finite ceiling of 64. All other restrictions remain.
See [evidence interpretation](../evidence/reset-startup-20261102-1-analysis.md).

## Recorded outcome — 2 November 2026

[Downloaded report](../evidence/reset-validation-20261102-1-report.json): **passed**,
13 checkpoints and six of six resets (three teams × two cycles). Starter files
restored, edits removed, per-team data retained and logs accessible. No operation
or cleanup errors; all ten original containers preserved. Organizer downloaded
the report and confirmed EC2 Stopped. Checklist A08/A09/A16 are closed within
this neutral-fixture scope; durable disk storage and remaining isolation are open.

The following setup/commands document the completed session. Do not reuse the
completed state directory or rerun under its prior approval.

## Completed test procedure

Use the same three-team private fixture, real authenticated SSH and real gVisor.
Verify login/UID, command restrictions, edits and own-service restart, then perform
two source-reset cycles for all three teams. Each cycle must remove source edits,
restore the original HTTP starter and keep the team's data marker. Collect each
result and confirm logs still work. If a cycle fails, check the remaining teams
but do not automatically retry it. Preserve errors and perform scoped cleanup.

The new bundle/state/report prefix is `silverhill-reset-validation-20261102-1`.
It does not overwrite any prior experiment. It uses the already-installed runtime,
with no package changes, Docker restart, public listener, new instance or billing
upgrade. Temporary storage is 64 MiB RAM; it does not prove disk/reboot durability.

Approved bound: **three-minute command, ten-minute shutdown timer**. The organizer
starts/runs/stops the existing Sydney server and copies the report before shutdown.
The organizer approved this single session on 2 November. No repeat or timer
extension is authorized. The completed result is recorded above.

Local preparation:

```text
python -B infra/pilot/build_access_pilot.py --reset-validation
```

After approval, use individual commands with the new instance DNS and absolute
private-key path. Avoid `Read-Host` in pasted command blocks. Schedule shutdown
first. The runner command, after fresh extraction, is:

```text
sudo -n timeout --signal=TERM --kill-after=60s 3m python3 /home/ubuntu/silverhill-reset-validation-20261102-1/run_access_pilot.py --reset-validation
```

Save `~/silverhill-reset-validation-20261102-1-report.json` as
`infra/evidence/reset-validation-20261102-1-report.json`, including a failed result.
Shut down promptly and confirm EC2 Stopped; do not extend the deadline or rerun.

Twenty-two local tests pass, including regression coverage for the helper's
finite 64-slot ceiling, source-only mount and application restart on helper failure.
The runtime validation above now satisfies checklist A08/A09/A16 for this
fixture. The local suite and pilot do not replace remaining event readiness tests.
