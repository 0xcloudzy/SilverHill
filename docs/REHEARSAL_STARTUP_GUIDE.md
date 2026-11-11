**Latest completed session:** package `self-rehearsal-60-20261111-10` finished
its 2+4 MiB hour at 12 November 00:15:53 IST with 1,800 OK checker results and
successful automatic cleanup. Old keys are retired; do not rerun its setup.
See [the final report](SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md). The
[2+4 MiB guide](REHEARSAL_2_4_MIB_11_NOVEMBER.md) and sessions below are historical;
a later rehearsal needs fresh preparation and issued access.

**Earlier extra run:** the organizer requested a separate fresh complete
60-minute scoring recheck. Use
[FULL_REHEARSAL_RECHECK_11_NOVEMBER.md](FULL_REHEARSAL_RECHECK_11_NOVEMBER.md)
for package `self-rehearsal-60-20261111-7`. The original disposable self-test below
remains completed; do not reuse its keys or restart its setup.

# SilverHill rehearsal startup guide

**11 November review:** the disposable self-test below has completed with clean
automatic teardown; do not run its setup again. The next friends rehearsal uses
`friends-rehearsal-120-20261111-5`, with **8 MiB source + 8 MiB data** per instance
and **1.5 GiB total allocation**, including the 576 MiB shared platform. It is
locally validated and prepared, not yet native-executed. Version 3 and the old
self-test sections remain historical references. The public website is now
independent at http://4.187.169.60:8080/ and remains running until manually stopped;
its official leaderboard does not display rehearsal results. See
[public website operations](PUBLIC_WEBSITE.md) and
[connection troubleshooting](CONNECTION_TROUBLESHOOTING.md).

This guide runs the prepared ten-team, six-challenge rehearsals on `hack0n2025-vm` at `4.187.169.60`. You are Team 01; friends use Team 02–10. Each team has two separate VPN device profiles, two simultaneous interactive shells and two simultaneous file transfers. The shell and transfer limits are separate.

The completed 60-minute self-test and next 120-minute friends run have separate storage, keys and scoring databases. The self-test's disposable data has been deleted using its recorded storage identities. After the friends run closes, its source, application data and scores remain until you explicitly request deletion. Existing SilverHill test disks are excluded from both runs. Sections 3–6 below retain the completed self-test procedure for reference; use sections 1/2/7 for the next friends run.

The next friends version 5 reserves 8 MiB source plus 8 MiB data per challenge instance: 960 MiB for ten teams, plus 576 MiB platform storage, or 1.5 GiB total. Journal and metadata overhead leave about 3.43 MiB usable per 8 MiB filesystem in the local test. The completed self-test used 16+32 MiB and 3.375 GiB total. Both profiles preserve journaling; the new profile passed local remount, source reset, inode exhaustion and SQLite disk-full/recovery checks. Its first combined VM setup remains native validation. This is a rehearsal deployment, not final-event capacity certification.

Both packages refuse new access after **13 November 2026 at 02:00 IST**. Finish tomorrow's two-hour session before that expiry. An individual session closes at its own end even if this overall access window has time left.

## 1 Upload the packages once

In **Windows PowerShell**:

```powershell
$root = 'C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\deploy'
scp -r -o ConnectTimeout=10 `
  "$root\friends-rehearsal-120-20261111-5" `
  'hackon0013@4.187.169.60:silverhill/artifacts/'
```

Enter the VM password only in the terminal when requested. Uploading the package does not start it or allocate its storage.

The upload contains only three files: the compressed deployment archive, the setup launcher and `silverhill.sh`. Server/checker copies inside the archive freeze the reviewed source for this deployment; they are not additional running services. Existing Docker images are reused. Once uploaded, starting, stopping or resuming does not require another upload. Do not upload the local review/input/build directories.

Participant ZIPs contain VPN profiles, the team SSH key/configuration, known_hosts, START_HERE.md and the neutral check_connection.py. They do not contain checkers, author solutions or exploit scripts. The connection helper opens one declared TCP port and sends zero application bytes. The flag-submission example in START_HERE.md sends an already obtained flag to the scoring endpoint; it does not obtain flags. Participant guidance explains access, service controls, editing, targets, submission and rules without distributing challenge solutions.

Open the organizer VM connection if it is not already open:

```powershell
ssh hackon0013@4.187.169.60
```

In that **VM terminal**, define these short commands. Repeat this block whenever you reconnect; these are functions for the current shell.

```bash
art="$HOME/silverhill/artifacts"
self() {
  bash "$art/self-rehearsal-60-20261111-3/silverhill.sh" "$@"
}
friends() {
  bash "$art/friends-rehearsal-120-20261111-5/silverhill.sh" "$@"
}
```

## 2 Permit the participant VPN in Azure

Use the Azure portal for this VM. Under Networking and Network settings, inspect the effective inbound rules. If UDP 51820 is already allowed, use that rule. Otherwise add one inbound rule for **UDP destination port 51820 only**, action Allow, named `SilverHillFriendsUDP51820`. Use a free priority that takes precedence over any conflicting deny rule. A temporary Any source is suitable for friends whose public addresses change; the VPN still authenticates the separately issued device keys. Do not expose game-container ports or participant SSH directly. The separate public website is the read-only host service described below.

If both subnet and network-interface security groups filter the VM, both must allow the traffic. The setup package does not change Azure rules. The organizer's existing SSH access remains separate. The independent public website has its own host TCP8080 allow at priority290; it exposes read-only web pages, not game-container or participant-SSH access. See Microsoft's network filtering guidance: https://learn.microsoft.com/en-us/azure/virtual-network/diagnose-network-traffic-filter-problem.

Leave this temporary UDP rule available for both rehearsals. After the friends run, remove only the temporary rule you added, unless you deliberately retain it for the final deployment.

## 3 Prepare today's disposable self-test

In the **VM terminal**:

```bash
self setup
self status
```

Setup runs independently after the launch message. Check `self status` again until it reports `ready-for-participants`. Creating the bounded filesystems and seeding 60 application sources can take several minutes. Do not run setup twice. A launch acknowledgement is not a readiness result.

If setup fails, use the troubleshooting section. Scoring is still stopped; no one-hour game clock has begun.

Download the numbered packs in a **second Windows PowerShell window**:

```powershell
$root = 'C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private'
python "$root\self-rehearsal-60-20261111-3\friends_rehearsal_client.py"
```

The helper asks for the VM password without saving it and prints the download folder under `C:\Users\sidsh\SilverHill-Rehearsal-Packs`. Open that folder, extract `Team01.zip`, and keep the extracted files together. Never share the entire set of ten packs with a participant.

Install WireGuard on the participant laptop. Import `SilverHill60-Team01-Device1.conf` from your extracted Team01 pack and activate it. Device2 is for a second laptop, not a second copy of the same profile.

In **PowerShell opened inside the extracted Team01 folder**:

```powershell
icacls .\team-key /inheritance:r
icacls .\team-key /grant:r "$($env:USERNAME):(R)"
ssh -F ssh_config -t silverhill-team
```

The first two commands are needed once for this extracted Windows key. Linux/macOS participants instead use `chmod 600 team-key` before SSH. The common shell should show `/workspace/challenges` and the six challenge folders. A VPN tunnel being shown as active alone does not prove connectivity; this SSH connection is the first external access check.

## 4 Start the one-hour session

In your **organizer VM terminal**:

```bash
self start --minutes 60
self start-opponents
self status
```

The start command initializes this run's scoring database once and returns the actual UTC start/end. Play starts roughly 30 seconds after initialization succeeds. `start-opponents` starts the six applications for Teams 02–10 so that, while testing alone, you have working opponent targets. It does not solve challenges or submit flags for you.

In your **Team01 participant shell**, start your own six applications:

```bash
for service in secretbin archiveroom telemetry-hub kvs-net byte-calc bit-vault
do
  silverhill start "$service"
  sleep 2
done
```

From your **VPN-connected laptop browser**, open:

- Home and guide: `http://10.78.0.20:8080/`
- Scoreboard: `http://10.78.0.20:8080/competition/scoreboard/`

In the **organizer VM terminal**, check game and resource health:

```bash
self health
self metrics
```

Rounds last 120 seconds. A fully completed healthy round has `finished_checks: 60`, `ok: 60` and `non_ok: 0`. During a round some checks may still be pending. Stopped applications legitimately produce non-OK checks. Metrics include host CPU samples, sampled host memory peaks, container RAM, remaining host disk and actual source/data filesystem use including ext4 overhead. First CPU measurement needs two samples, about 30 seconds apart; the readings are not event-scale capacity proof.

Use the hour to exercise source download/upload, a real opponent solve, flag submission, scoreboard changes and a defensive patch. The participant pack includes the target map and a TCP flag-submission example. The editing workspace itself has no general network access; run attack clients from the VPN-connected laptop.

## 5 Common participant commands

In the **participant shell**, replace `secretbin` with any service slug:

```text
silverhill status secretbin
silverhill logs secretbin
silverhill restart secretbin
silverhill stop secretbin
silverhill start secretbin
silverhill reset-source secretbin
```

Wait 30 seconds before changing the same service again. If an operation reports busy, wait a few seconds and retry that operation. Reset-source discards that service's source edits and preserves its application data. It is not a score or database reset.

In **participant PowerShell**, from the extracted pack folder:

```text
scp -F ssh_config silverhill-team:secretbin/server.py ./server.py
scp -F ssh_config ./server.py silverhill-team:secretbin/server.py
ssh -F ssh_config silverhill-team restart secretbin
sftp -F ssh_config silverhill-team
```

Use your editor on the downloaded file between download and upload. Inside SFTP, use `ls`, `get secretbin/server.py server.py`, `put server.py secretbin/server.py`, then `bye`. Only source folders are exposed through transfers; close transfers before a source reset.

Target addresses follow this table. TEAM is the target team number 1–10, without leading zeros in the IP address. Your own team is 1.

| Service | Target address | TCP port |
|---|---|---:|
| secretbin | 10.78.TEAM.2 | 8080 |
| archiveroom | 10.78.TEAM.3 | 8081 |
| telemetry-hub | 10.78.TEAM.4 | 8084 |
| kvs-net | 10.78.TEAM.5 | 8082 |
| byte-calc | 10.78.TEAM.6 | 8088 |
| bit-vault | 10.78.TEAM.7 | 8085 |

Example: Team02's SecretBin is `10.78.2.2:8080`. Flag submission is `10.78.0.10:6666`. Keep activity within these assigned challenge endpoints.

## 6 Stop resume or close today's run

In the **organizer VM terminal**, temporary service interruption and recovery use:

```bash
self stop
self resume
```

Stop preserves the current scores and data and leaves the supervisor running. The game clock continues; resume must happen before the original end. Resume does not create a fresh game or extend the hour.

To finish early, while the platform is running:

```bash
self end
```

The session also finishes automatically at its returned end time. After a short cleanup interval, run:

```bash
self status
```

Require `finished-disposable-rehearsal`, `cleanup_errors: []` and `disposable_data_deleted: true` before starting the friends deployment. Only this self-test's newly allocated images/volumes are deleted. Earlier SilverHill resources remain excluded. Metrics and organizer reports remain available even though the disposable game data is gone.

`self shutdown` immediately closes the entire self-test supervisor and invokes the same scoped disposable cleanup. Use it if you need to close before scoring has started. Disconnect and remove the old `SilverHill60` tunnel from the laptop after this run; it will not authenticate to the friends run.

## 7 Tomorrow start the retained two-hour friends run

Reconnect to the VM and repeat the short-function block from section 1 if necessary. In the **organizer VM terminal**:

```bash
self status
friends setup
friends status
```

Start this setup only after the self-test cleanup succeeded. Wait for `ready-for-participants`. The friends run has fresh source/data and a fresh scoring database; your self-test edits, flags and scores do not carry over.

In **Windows PowerShell**:

```powershell
$root = 'C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private'
python "$root\friends-rehearsal-120-20261111-5\friends_rehearsal_client.py"
```

Give each friend only their matching numbered ZIP. Keep Team01 for yourself. These are new packs: use the `SilverHill120` profiles, key and known_hosts from the friends download folder. Each team assigns a different Device1/Device2 VPN file per laptop. Friends follow their included START_HERE.md; nobody needs the organizer's VM password.

Allow an unscored preparation period before starting the two-hour clock. Participants connect over VPN/SSH and start their own applications using the loop in section 4. The workspace and service controls already work after setup reports ready; scoring does not need to be running first. Verify application status and legitimate application access from the laptops. The scoreboard platform becomes available when the scoring platform starts.

This ordering prevents an on-time team's first checker rounds from failing merely because its applications were never started. Keep historical-flag checks enabled. A service started late or with lost historical data can legitimately remain recovering for up to five further two-minute rounds and receives half SLA credit under the current engine. Do not reset the game or erase history to hide this state during a live session.

When the teams' services are ready, in the **organizer VM terminal**:

```bash
friends start --minutes 120
friends status
friends health
friends metrics
```

If some teams are unattended, you may explicitly start all 60 applications with `friends start-apps` after the session starts; late applications may then show recovery while earlier missing flag history ages out. You can repeat status, health and metrics throughout play.

For a temporary interruption, use `friends stop` and `friends resume` before the original end; the clock continues. To finish early while the platform is running, use `friends end`. At the normal two-hour end, the supervisor closes automatically and removes temporary access, containers and networking while retaining the bounded source/data and scoring database disks.

After cleanup, require `finished-retained-rehearsal`, `cleanup_errors: []`, `storage_retained: true` and `disposable_data_deleted: false` from `friends status`. Disconnect the VPN. **There is no command in this guide that deletes the retained friends data.** Keep it until you explicitly decide to delete it.

## 8 Troubleshooting without restarting setup

Run the matching `self status` or `friends status` first. Do not run setup or start repeatedly after an error: those operations intentionally refuse existing state and repeated database initialization.

For the supervisor logs in the **VM terminal**, use the appropriate unit shown by setup:

```bash
sudo journalctl -u UNIT_FROM_SETUP -n 60 --no-pager
sudo docker ps --format 'table {{.Names}}\t{{.Status}}'
free -m
df -h /var/lib
```

Replace `UNIT_FROM_SETUP` with the printed `sh-multi-...` value. These commands are read-only. Keep the report and the error text. If cleanup_errors is nonempty, preserve its files and do not start the other package; investigate the named failure instead of deleting files or globally pruning Docker.

If VPN SSH times out, check: the correct run's tunnel is active, its latest handshake exists in WireGuard, the VM reports ready, UDP 51820 is allowed by Azure, and the laptop network permits UDP. A raw TCP Test-NetConnection on port 51820 cannot test a UDP VPN. If only one laptop fails, compare with a hotspot. If SSH refuses a third shell, close one of the two existing team shells. If key permissions fail on Windows, run the key preparation commands in the extracted pack folder again.

A host reboot is outside the accepted recovery scope of this rehearsal supervisor. Do not reboot or resize it as a recovery shortcut. The guarded production start/resume operations preserve data but do not silently re-create a missing access supervisor after a VM reboot.

## 9 What to repeat before the final event

Create the final roster and team environments, provision storage and generate separate final-event access packs before play starts. Use check-in to assign those prepared packs and map Team01–TeamNN to registrations. Initially leave applications stopped, then allow teams to start them during an announced unscored setup period. Verify VPN, SSH, sources and application readiness before starting scoring separately at the announced time.

Do not reuse these rehearsal keys or the disposable cleanup policy for the final event. The final event uses its own five-hour window, persistent game/team data, confirmed final roster, measured host capacity and documented recovery. This ten-team exercise provides player/operator evidence; it does not certify 50 or 104 teams.
