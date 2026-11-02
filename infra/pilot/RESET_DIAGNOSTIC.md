# Focused source-reset diagnostic — run 20261102-1

Prepared locally after the first access pilot failed on team 2 (helper exit 2).
The actual cause is still unknown. The organizer said to proceed and continues
to operate AWS/run the commands themselves. This document covers one bounded
session on the existing `silverhill-dev`, with a 15-minute shutdown deadline and
a six-minute test command. No new cloud resources or billing changes.

The old report, old archive and remote state directory remain preserved. This
bundle extracts to `~/silverhill-reset-diagnostic-20261102-1` and uses root state
`/var/lib/silverhill-reset-diagnostic-20261102-1`; both must be absent. Reports have
a separate filename. Do not remove old directories to bypass a refusal.

The runner requires the already-installed and registered gVisor runtime. In
diagnostic mode it will not install/update packages, reconfigure/restart Docker
or start the original containers. It checks those originally running remain up.
The actual reset code/security settings are unchanged; this adds observation,
not a speculative fix. A passing repeat would not explain the original failure.

Checks repeat the small fixture's access/edit/restart preconditions, then perform
at most two cycles × three teams of source reset. Each attempt records its team,
cycle and result. Failure preserves bounded stdout/stderr (beginning and end),
the app running/exit/OOM state, helper file owner/mode/hash and starter existence.
The remaining independent teams in that cycle are checked; a failed cycle is
not retried and the second cycle is skipped. A caught timeout enters cleanup.

As before, it uses a loopback-only SSH listener and 64 MiB disposable RAM storage.
It attempts scoped cleanup on exit. Disk durability, production isolation and
crash-proof cleanup remain separate gates. If interrupted forcibly, preserve the
failed report/state and review before any new session.

## Local preparation (already performed)

```text
python -B -m unittest discover -s infra/tests -v
python -B infra/pilot/build_access_pilot.py --reset-diagnostic
```

Bundle: `silverhill-reset-diagnostic-20261102-1.tar.gz`. The builder refuses to
overwrite this diagnostic once prepared. It contains no private keys.

## Organizer's next steps

1. Start only the existing `silverhill-dev` instance in Sydney.
2. Copy its new Public IPv4 DNS.
3. Paste the following block into Windows PowerShell. It prompts for that DNS,
   schedules shutdown, uploads/runs the fixture, copies its report and attempts
   immediate host shutdown on completion/failure. Never cancel/extend the timer.

```powershell
$silverhillHost = Read-Host 'Paste the new Public IPv4 DNS of silverhill-dev'
$ctfKey = 'C:\Users\ORGANIZER\Downloads\silverhill-dev-key.pem'
$ctfRoot = 'C:\Projects\SilverHill'
if ($silverhillHost -notmatch '^ec2-\d+-\d+-\d+-\d+\.ap-southeast-2\.compute\.amazonaws\.com$') { throw 'Use the Public IPv4 DNS of the existing Sydney instance' }
if (!(Test-Path -LiteralPath $ctfKey)) { throw 'SSH key file missing; stop the instance in EC2' }
if (!(Test-Path -LiteralPath "$ctfRoot\infra\pilot\silverhill-reset-diagnostic-20261102-1.tar.gz")) { throw 'Prepared bundle missing; stop the instance in EC2' }
if (Test-Path -LiteralPath "$ctfRoot\infra\evidence\reset-diagnostic-20261102-1-report.json") { throw 'Report already exists; do not rerun this diagnostic; stop the instance in EC2' }
ssh -o ConnectTimeout=10 -i $ctfKey "ubuntu@$silverhillHost" 'sudo shutdown -P +15'
if ($LASTEXITCODE -ne 0) { throw 'Could not schedule shutdown. Stop the instance in AWS now.' }
try {
    scp -o ConnectTimeout=10 -i $ctfKey "$ctfRoot\infra\pilot\silverhill-reset-diagnostic-20261102-1.tar.gz" "ubuntu@${silverhillHost}:silverhill-reset-diagnostic-20261102-1.tar.gz"
    if ($LASTEXITCODE -ne 0) { throw 'Upload failed' }
    ssh -o ConnectTimeout=10 -i $ctfKey "ubuntu@$silverhillHost" 'test ! -e /home/ubuntu/silverhill-reset-diagnostic-20261102-1 && tar -xzf /home/ubuntu/silverhill-reset-diagnostic-20261102-1.tar.gz -C /home/ubuntu && sudo timeout --signal=TERM --kill-after=90s 6m python3 /home/ubuntu/silverhill-reset-diagnostic-20261102-1/run_access_pilot.py --reset-diagnostic'
    $ctfTestExit = $LASTEXITCODE
    scp -o ConnectTimeout=10 -i $ctfKey "ubuntu@${silverhillHost}:silverhill-reset-diagnostic-20261102-1-report.json" "$ctfRoot\infra\evidence\reset-diagnostic-20261102-1-report.json"
    if ($LASTEXITCODE -ne 0) { throw 'Report download failed; preserve remote evidence and stop' }
    Write-Host "Test exit code: $ctfTestExit. Report saved locally."
} finally {
    ssh -o ConnectTimeout=10 -i $ctfKey "ubuntu@$silverhillHost" 'sudo shutdown -P now'
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Verify EC2 is Stopped; use the AWS Stop action if needed.' }
}
```

If SSH asks about the new address's host key, it must match the existing server's
known fingerprint from the previous session; do not bypass host-key checking.
Do not launch a second run if a command fails. If the script stops before the
timer is scheduled, use AWS to stop the instance promptly. Confirm Stopped in EC2
afterward and share the printed report. It is fine to let the existing shutdown
deadline fire if the connection is lost; do not extend it to retrieve a report.

The report is `infra/evidence/reset-diagnostic-20261102-1-report.json` locally.
Update [checked_test.md](../../checked_test.md) from actual results. Keep A08/A09
open if failure persists; a non-reproducing run must be recorded as such.
