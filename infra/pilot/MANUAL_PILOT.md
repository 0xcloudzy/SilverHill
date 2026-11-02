# Manual three-team access pilot

Prepared locally on 2 November 2026. The first organizer-run AWS execution reported
seven passed checkpoints, then failed at team 2 source reset (helper exit 2).
Cleanup reported no errors and preserved ten original containers. Its stderr
was truncated, so the underlying cause is unconfirmed. Local reporting was fixed
afterward; no repeat execution is authorized. Preserve the first report and stop
the host. Existing pilot directories are retained evidence and prevent reuse;
a repeat requires a separately reviewed fresh setup, not rerunning these commands.

The organizer asked to
operate AWS and run commands themselves, with guidance. A request to resume work
is not approval for the operator to start the instance remotely.

Only use the existing `silverhill-dev` instance in Sydney. No new instance,
billing-plan change, public listener or security-group rule is needed. The SSH
access rule must still allow the organizer's current IP.

## Before starting compute

Build the source-only bundle locally:

```powershell
python -B infra/pilot/build_access_pilot.py
```

The bundle contains no enrolled participant keys or credentials. The builder
uses current access scripts, normalizes line endings, and includes a SHA-256
manifest. Fast offline tests are not proof of live runtime/SSH compatibility.

## Start, connect and establish the shutdown first

In AWS EC2, region Sydney, select the existing `silverhill-dev` instance and
start it. Copy its **new Public IPv4 DNS** when it is Running. Open Windows
PowerShell and replace `PASTE_PUBLIC_DNS_HERE` below with that address:

```powershell
$silverhillHost = 'PASTE_PUBLIC_DNS_HERE'
ssh -i "$env:USERPROFILE\Downloads\silverhill-dev-key.pem" "ubuntu@$silverhillHost" 'sudo shutdown -P +15'
```

This schedules power-off after 15 minutes. Confirm that AWS instance-initiated
shutdown behaviour is **Stop**, as configured previously. Do not extend the
timer to make an unsuccessful pilot fit. If SSH cannot connect, stop the instance
from EC2 instead of leaving it running while debugging.

## Transfer and run only this reviewed fixture

From the same local PowerShell, in the project directory:

```powershell
scp -i "$env:USERPROFILE\Downloads\silverhill-dev-key.pem" .\infra\pilot\silverhill-access-pilot.tar.gz "ubuntu@${silverhillHost}:silverhill-access-pilot.tar.gz"
ssh -i "$env:USERPROFILE\Downloads\silverhill-dev-key.pem" "ubuntu@$silverhillHost"
```

Then in Ubuntu, each line separately:

```bash
test ! -e "$HOME/silverhill-access-pilot"
tar -xzf "$HOME/silverhill-access-pilot.tar.gz" -C "$HOME"
sudo timeout --signal=TERM --kill-after=90s 10m python3 "$HOME/silverhill-access-pilot/run_access_pilot.py"
```

**Only extract if the first command succeeds.** A previous pilot directory or
partial installation needs review, not an overwrite/retry. Running the pilot can
briefly restart Docker and the original demo. It installs gVisor from the official
signed Debian repository if missing. The package and its repository remain
installed; exact runtime version is recorded. Production must freeze a tested
version rather than relying on the moving release channel.

The test creates only three neutral HTTP fixture containers. It uses a separate
internal Docker network (`10.180.0.0/16`) and 64 MiB of temporary RAM storage,
three temporary team accounts, and a dedicated SSH server listening only on
`127.0.0.1:22222`. Real temporary keys are generated on the server, never synced
to this workspace or distributed to participants. The organizer SSH daemon's
configuration is untouched. Pilot access is enabled only in the disposable local
test policy; ordinary generated policies remain disabled.

Checks cover effective SSH restrictions, real key authentication, UID 1000,
source edits visible over HTTP, separate source/data markers for each team,
rejected management requests targeting another team, malformed commands/SFTP,
own-service restart, immediate rate limiting, starter-source reset, data retention
across those operations, and bounded log access.

This does not establish durable disk quotas, server-reboot persistence, hostile
service egress restrictions, forwarding-request rejection end to end, remote
participant login, venue connectivity or real challenge compatibility. It is a
small private functional test, not a production security approval or load test.

On normal success, failure or a caught interrupt, cleanup attempts to remove only
the pilot listener/accounts/keys/containers/volumes/network and RAM mount. It checks
whether the previously running containers are still running. Failed cleanup is
reported as failure. Abrupt power loss or a forced kill may require manual cleanup;
do not claim otherwise. Existing databases/backups/rehearsal volumes are retained.

## Save evidence, then stop the instance

The runner prints its report and writes
`~/silverhill-access-pilot-report.json`. In local PowerShell, copy it before the
shutdown timer expires:

```powershell
scp -i "$env:USERPROFILE\Downloads\silverhill-dev-key.pem" "ubuntu@${silverhillHost}:silverhill-access-pilot-report.json" .\infra\evidence\access-pilot-report.json
```

Stop `silverhill-dev` in EC2 as soon as the report is saved. Verify its state is
Stopped. Do not cancel the shutdown timer and leave the host idle. If time expires
before evidence is copied, keep it stopped and report the incomplete evidence;
ask before another runtime session. A failed result does not authorize retries or
timer extensions.

Sources: [official installation](https://gvisor.dev/docs/user_guide/install/),
[Docker runtime registration](https://gvisor.dev/docs/user_guide/quick_start/docker/).
