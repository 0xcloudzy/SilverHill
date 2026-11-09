# Organizer setup for the manual laptop rehearsal

9 November: revision1 established an external Windows WireGuard handshake,
but its homepage returned HTTP 500 and its web process hit an old 540-second
container deadline. The organizer ended it and cleanup passed. It is not a
participant-game pass. The original HTTP 500 has no captured application
traceback; database/proxy expiry is a plausible related cause, not proven.

Revision2 is the corrected manual follow-up to the accepted private revision6 combined run.
The participant solves the challenge; no diagnostic flag signer, reference patch
application or automatic capture is invoked by this session.

## Approval and exposure

The organizer approved a temporary UDP 51820 endpoint on the existing Azure VM,
restricted to the laptop's current public IPv4. No new server, image pull/build,
resize, restart, reboot, shutdown or deallocation. The game, scoreboard and team
SSH remain on private VPN addresses. The normal Azure admin SSH listener stays
unchanged. This package does not connect to Azure APIs or modify cloud rules.

Before starting, disconnect Cloudflare One/WARP and other VPNs on the laptop.
Get the current IPv4 from Windows PowerShell:

```powershell
(Invoke-RestMethod -Uri 'https://api.ipify.org').Trim()
```

In Azure Portal, open the existing `hack0n2025-vm` network security group/inbound
rules. Add one temporary rule named `SilverHill-Laptop-UDP`: source **IP Addresses**,
the current laptop IPv4 with `/32`, source port `*`, destination the VM/Any,
destination port `51820`, protocol **UDP**, action **Allow**. Use an unused rule
priority and preserve existing rules. Do not create an Any-source or TCP rule.
If a higher-priority deny prevents this rule, inspect it rather than removing it.
Remove only this temporary rule when the session ends.

The session additionally installs a temporary host rule allowing this same /32
to IPv4 UDP 51820 and dropping other sources to that port. IPv6 UDP 51820 is
blocked outright. It is below the owned game
bridge's strict INPUT prefix and above unrelated rules. Exact content/priority
are checked during the session; changes fail explicitly. Cleanup removes only
the recognized owned rule chain/jump. Other host ports/policies are untouched.

## Delivery and startup

The private folder is `infra/private/native-laptop-session-20261109-2` in the
operational mirror. It includes the frozen archive and a launcher. Transfer it
in Windows PowerShell:

```powershell
scp -r -o ConnectTimeout=10 "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-laptop-session-20261109-2" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Inside the existing **Azure administration SSH terminal**:

```bash
bash "$HOME/silverhill/artifacts/native-laptop-session-20261109-2/run-native-laptop-session-20261109-2.sh" start
```

Paste only the current laptop IPv4 when prompted, then enter sudo's password in
your terminal. Preflight requires the original 46 stopped containers, accepted
images/runtime/Compose, bounded storage, starter source, fresh private paths and
resource reserve. It refuses unknown retained source edits.

Readiness now requires HTTP 200 for actual homepage/scoreboard HTML and the
scoreboard/team JSON through the participant proxy. These checks repeat during
the session and after begin. Trusted database/web/proxy processes, plus game
roles after begin, must remain running and healthy. Team applications are not
included in this platform-health assertion: participant service outages belong
to game checks. A platform failure is recorded and ends the fixture. No restart
or substituted page hides it. Django request errors go to stderr with DEBUG off;
bounded private database/web/proxy logs are retained on failure.

The launcher returns after readiness, normally within several minutes. It prints
the root-private stage and a pickup file such as
`/home/hackon0013/silverhill/artifacts/SilverHill-Laptop-SESSION.tar.gz` with its
SHA256. This file is readable only by the admin account. It contains only Team 1
participant material, not the checker, opponent SSH key or reference solution.
The operator supplies an exact download command after seeing the generated ID.
Keep the archive/access folder private and outside public Git.

If startup fails or readiness is not printed within four minutes, use **status**
and preserve the output. Do not repeat start: the detached unit and its deadline
may still be active. A frozen setup directory also prevents blindly rerunning it.

## Begin, status and finish

The participant follows [the laptop walkthrough](../../docs/LAPTOP_WALKTHROUGH.md),
connects VPN/SSH and starts Team 1 SecretBin. Team 2 is an automatic synthetic
opponent. The game clock is initially paused. Only when the participant is ready,
run this in the **Azure administration terminal**:

```bash
bash "$HOME/silverhill/artifacts/native-laptop-session-20261109-2/run-native-laptop-session-20261109-2.sh" begin
```

This refuses if Team 1 is stopped; it does not silently start it. A fresh clock
starts once with one-minute rounds and the real controller/checker/submission.
Flags remain valid for five rounds. No flag value is fetched or reconstructed
for the participant. The 20-minute practice window does not restart when scoring
begins. After begin, status will show `game_started: true` once startup completes:

```bash
bash "$HOME/silverhill/artifacts/native-laptop-session-20261109-2/run-native-laptop-session-20261109-2.sh" status
```

Status records current checker outcomes, observed handshake and a real Team 1
offense increase if one occurs. These are observations, not an automatic claim
that the participant completed every manual step. Record their submission reply,
scoreboard change, file workflow, latency and patch/history observations too.

To finish early:

```bash
bash "$HOME/silverhill/artifacts/native-laptop-session-20261109-2/run-native-laptop-session-20261109-2.sh" finish
```

The worker sees the finish request, exits and triggers independent cleanup.
Run status again after cleanup to obtain the merged result. `failures` remain
failures even if cleanup succeeds. An ended session without a solve is not a pass.

## Timing, storage and cleanup

The practice lasts at most **20 minutes from readiness**. A separate transient
systemd unit has a **25-minute total worker limit**, covering up to roughly five
minutes of setup plus practice. Startup that consumes its reserve fails instead
of offering a shorter session. Stop and cleanup grace are each three minutes.
The worker group retains 512 MiB / 256 tasks, no core files and host-admin FSIZE
infinity. Team and platform image, disk, CPU, memory and PID limits are unchanged.
Workspaces, keeper, controller watchdog and listener get finite 25-minute lives.
Individual transfer/SSH connections retain their own existing shorter limits.

Revision2 verifies the actual nine-role generated configuration and replaces
only its exact known 540-second Python supervisors and PostgreSQL/Nginx timeout
entrypoints with finite 1500-second limits before the unit starts. Unknown role
sets or wrappers are refused; source configuration is not partially rewritten.
Every existing image, CPU/memory/PID/storage/network policy stays unchanged.

The accepted runtime setup is reused through `prepare_runtime`; the old
automated worker still uses its original 540-second fixture defaults. Both
internal bridges precede guard installation. The public WireGuard transport is
the already-supported host-born UDP mode; no application/SSH public port is
published. A source-restricted host ingress chain is owned and journaled.

`KillMode=control-group` retires host worker descendants before `ExecStopPost`.
Cleanup closes the gateway, removes only temporary labelled containers/networks/
RAM volumes/accounts/keys/owned rules, and checks exact original inventory,
images, networking/modules, storage and zero running containers. The downloaded
pickup archive on the VM is removed only if its identity/content still match.
Unknown changes are preserved with a cleanup error. Persistent application data
and participant source edits are retained; no silent source reset is performed.
Root-private backups/reports remain. The normal shared VM is never stopped.

**The Azure NSG rule is removed manually by the operator.** Remove it after the
run, deactivate the laptop tunnel and delete local credentials after saving any
source patch separately. The package has no permission to edit Azure cloud rules.

## Acceptance boundaries

Local test/source/package validation is preparation only. This new manual mode
must be run on Azure and the actual laptop before claiming external acceptance.
It does not establish final event capacity, rate-limit guarantees, durable
revocation/reboot recovery or complete denial-of-service protection.

Prepared revision2 package: 140,601 bytes / 42 archive members. SHA256:

```text
3384d19e6d55ef93a3669d84f99979185dbf16d11505c63d0274365b761db793
```

All 388 Linux/root tests pass, including actual generated configuration and the pre-systemd launch boundary. Thirteen focused Windows tests pass. An isolated kernel test used actual UDP
listeners to confirm the selected IPv4 source works, another IPv4 source and
IPv6 are blocked, priority drift is refused and both firewall-family baselines
are restored. Its guard prefix is synthetic; it is not an Azure/WireGuard test.
The packaged Windows key-permission script ran on a synthetic temporary key;
the packaged submission client preserved actual loopback TCP `OK`, `OLD` and
`DUP` replies without echoing the flag. Frozen private input composition and
shell syntax checks passed. No cloud resource has been started by these checks.


## Recorded first attempt and retry

[First native attempt](../evidence/azure-arm-laptop-session-20261109-1.json): the
assigned laptop authenticated WireGuard and reached the web endpoint, but the
homepage returned 500 and the web supervisor later reported its 540-second
timeout. Controller/scoring never began; no external SSH/SFTP/solve acceptance.
The old worker did not detect this failure. Organizer finish produced empty
cleanup errors, preserved all originals/images, restored networking, retired
keys and removed access. The old tunnel was deactivated. Preserve this result.

[Revision2 preparation](../evidence/native-laptop-session-preparation-20261109-2.json)
aligns all independent container deadlines and adds rendered-page readiness,
ongoing trusted-platform health and private failure logs. It keeps the same
approved session/worker bounds and existing single-IP cloud rule. Native retry
remains pending. Never rerun revision1 or extend its timer to work around this.
