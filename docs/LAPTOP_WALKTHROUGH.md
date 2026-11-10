# SilverHill: play SecretBin from your laptop

The Terminal UI package adds a participant guide at `/guide/`, linked from Home
and Scoreboard. It covers the common-shell/SFTP workflow without exposing team
credentials. Use the addresses and commands in this pack for this timed practice;
the shared guide uses the event alias `silverhill-team` as its example.

This guide covers the infrastructure steps. It does not contain the vulnerability,
solution, checker credentials or reference patch. You are **Team 1**; Team 2 is a
synthetic opponent created for this rehearsal. Use only these test targets.

The earlier automated rehearsal finished and removed its containers. This guide
needs the separate **manual laptop session** to be started first. An imported old
WireGuard configuration will not reconnect to it.

Each retry generates fresh credentials. Keep an earlier access folder separate
rather than overwriting it. Deactivate the old tunnel and, if WireGuard reports
that the tunnel name already exists, remove that inactive old entry before
importing the new configuration. Use only the new session's files together.

## 1. Prepare your laptop

Disconnect Cloudflare One/WARP and any old SilverHill/other VPN tunnel for this
test. Leave your normal Internet connection active. You can use college Wi-Fi,
home Internet or a hotspot. Changing connection mid-test may change the public
IP that is allowed through the temporary firewall rule.

You need WireGuard, Windows OpenSSH (`ssh`, `scp`, `sftp`) and Python 3 for the
small submission client. Open **Windows PowerShell** and check:

```powershell
ssh -V
py -3 --version
(Invoke-RestMethod -Uri 'https://api.ipify.org').Trim()
```

The last line is your public IPv4 address. Keep it for the operator's start
command and the temporary Azure rule. Do not send passwords or private keys.

## 2. Receive and unpack your fresh access files

After server setup prints `ready-for-laptop`/its pickup information, download the
**exact** `SilverHill-Laptop-SESSION.tar.gz` file it names. The server generates a
different session ID each time. The operator will give you the filled-in `scp`
command; do not reuse the earlier private automated-test archive.

Extract the downloaded archive into your Downloads folder. It creates:

```text
SilverHill-Laptop/
  SilverHill-Laptop.conf   WireGuard connection for this device
  team-key                your team's private SSH key
  ssh_config              SSH address, username and key settings
  known_hosts             the expected SSH server identity
  prepare-key.ps1         restricts the SSH key to your Windows user
  submit_flag.py          submits a flag you found; does not solve anything
  START_HERE.md           this guide
```

Keep this folder private. It does not contain the opponent's key, checker,
reference patch or infrastructure credentials.

In **Windows PowerShell**, enter the folder and prepare your key:

```powershell
Set-Location "$env:USERPROFILE\Downloads\SilverHill-Laptop"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prepare-key.ps1
```

All following laptop commands assume this is your current folder.

## 3. Connect WireGuard

Open WireGuard, choose **Import tunnel(s) from file**, select
`SilverHill-Laptop.conf`, then activate it. Do not activate an older tunnel.

This is a split tunnel: the `10.189.0.0/16` game network goes through the VPN;
your ordinary Internet connection is not forwarded through the game server.

Open this participant page in your browser:

```text
http://10.189.0.11:8080/
```

If it does not load, stop here and report the WireGuard handshake status/error.
Do not disable host-key checking, remove firewall guards or repeatedly restart
the server as a troubleshooting shortcut.

## 4. Enter your team's common shell

In **Windows PowerShell**:

```powershell
ssh -F .\ssh_config -t silverhill-team
```

You are now in the **team shell**, not the Azure management shell. Check:

```sh
id
pwd
ls
cd secretbin
ls
```

Expected: UID 1000, the common directory `/workspace/challenges`, and a
`secretbin` folder containing `server.py`. Each challenge has its own folder;
there is only one finished challenge in this rehearsal. The workspace shares
your editable source with your application. It does not mount the app's private
database, the host filesystem or other teams' source files.

## 5. Start your own service

In the **team shell**:

```sh
silverhill status secretbin
silverhill start secretbin
```

Team 1 begins stopped so you can practise startup. The synthetic Team 2 service
is already started. Your own health endpoint is:

```text
http://10.189.1.2:8080/health
```

Once your shell and health endpoint work, tell the operator you are ready. The
operator starts the real game controller/checker using the separate **begin**
command. Until then, scoring is paused and there are no new engine flags to find.

## 6. Check the real game and solve it yourself

After the clock begins, allow about one or two rounds for checks/public flag IDs.
The practice uses one-minute rounds. Your displayed team name is **Rehearsal01**;
the opponent is **Rehearsal02**.

| Purpose | Address |
| --- | --- |
| Your SecretBin application | `http://10.189.1.2:8080` |
| Opponent's SecretBin application | `http://10.189.2.2:8080` |
| Participant scoreboard | `http://10.189.0.11:8080/competition/scoreboard/` |
| Scoreboard JSON | `http://10.189.0.11:8080/competition/scoreboard.json` |
| Opponent/team information and published flag IDs | `http://10.189.0.11:8080/competition/teams.json` |
| Flag submission | TCP `10.189.0.10:6666` |

Inspect your source, understand the application and solve against the synthetic
opponent. The published IDs identify challenge objects, not flag values. The
checker places real engine-issued flags through the application. No flag is
supplied in the access package, and this manual session does not reconstruct or
submit one for you.

## 7. Submit a flag and see the result

Open another **Windows PowerShell** window, enter the access folder, then run:

```powershell
Set-Location "$env:USERPROFILE\Downloads\SilverHill-Laptop"
py -3 .\submit_flag.py
```

Paste a single flag at the prompt. Input is hidden while you paste/type it.
The client connects through your VPN, submits exactly that flag and prints the
server's response. `OK` means the capture was accepted. Expired, duplicate or
invalid flags receive their actual server response; the client does not fake a
successful result.

Refresh the scoreboard after the next scoring update and check Team 1's offense.
A valid capture need not change the displayed rank immediately. Keep the
submission result and before/after scoreboard values as test evidence.

## 8. Download source and edit locally

Leave your team shell with `exit`, or open a second **Windows PowerShell** window
in the access folder. Download your source:

```powershell
scp -F .\ssh_config silverhill-team:secretbin/server.py .\server.py
```

Edit `server.py` in your preferred local editor. Upload it to a temporary name
and rename it into place using SFTP:

```powershell
sftp -F .\ssh_config silverhill-team
```

At the **SFTP prompt**, enter:

```text
put server.py secretbin/server.py.new
rename secretbin/server.py.new secretbin/server.py
bye
```

Reconnect to the team shell:

```powershell
ssh -F .\ssh_config -t silverhill-team
```

Then, in the **team shell**:

```sh
silverhill restart secretbin
silverhill logs secretbin
```

Wait at least 16 seconds between service-changing actions. They are rate-limited
to prevent restart/reset storms. SFTP has two simultaneous slots per team and a
five-minute connection limit; reconnect if an idle transfer session expires.

After your defensive patch, check fresh legitimate service checks on the
scoreboard. A successful health request alone is not the full correctness test.
You may keep your application stopped temporarily for testing; the common
workspace and SFTP remain available.

## 9. Source reset and finish

Save a local copy of any patch you want to keep before resetting. In the **team
shell**, this deliberately replaces your source with the frozen starter:

```sh
silverhill reset-source secretbin
```

Application account/paste data stays in its separate bounded data volume.
Resetting source removes your source changes. If you prefer to retain those
changes on the server, do not reset; tell the operator they remain there.

Exit SSH, close SFTP, deactivate WireGuard and tell the operator to **finish** the
session. The practice window also expires automatically after 20 minutes from
readiness. Individual SSH relay connections can close sooner; reconnect while
the session is active.

The server cleans up its own temporary containers, gateway, host rules and keys;
it preserves the existing VM and old containers. The operator separately removes
the temporary Azure NSG rule. Automatic VM-fixture cleanup does not edit Azure
cloud rules. Old downloaded access files cease to authenticate after cleanup;
delete the local access archive/folder after saving your source patch separately.

## What we record

- VPN connection and interactive SSH responsiveness on the actual laptop.
- Common folders, local-editor download/upload and controlled restart.
- Your real opponent capture, actual submission response and scoreboard change.
- Your defensive patch preserving legitimate checks/history.
- Clear failure messages, source/data persistence and final cleanup.

This two-team practice does not establish final 110-team/six-challenge capacity.
