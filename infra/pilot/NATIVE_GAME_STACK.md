# Native game wiring rehearsal

Prepared and organizer-run 8 November. **All six native game wiring checks passed
with complete cleanup.** This organizer-only game/controller/checker gate is separate from the
accepted common SSH pilot and later participant VPN/solve rehearsal.

[Accepted native evidence](../evidence/azure-arm-game-wiring-20261108-2.json):
empty failures/cleanup errors, bundled Compose 2.40.3, originals/images preserved
and zero running containers. Do not repeat this accepted pilot. Commands below
retain the exact historical procedure. No participant solve is implied.

## Scope and checks

Two disposable SecretBin apps use the accepted ARM image and ordinary runsc,
UID1000, read-only roots, no added capabilities/Docker socket, 128 MiB, 0.25 CPU
and 64 PID slots each. Trusted database/web/controller/submission/checker
components use the imported ARM game images. No images are pulled or built.

Two fresh internal bridges are used only by this fixture. **No host ports are
published.** Actual participant scoreboard/team HTTP endpoints are queried
through the restricted participant Nginx inside the private fixture. This does
not prove external connectivity or production egress/network guards. No VPN,
SSH accounts, cloud rules, Docker daemon settings or VM power change. The 46
old containers and existing bounded pilot storage stay intact.

Six disposable RAM volumes have a combined 896 MiB filesystem-size ceiling:
database 512 MiB, static assets 128 MiB and four 64 MiB source/data volumes.
A non-networked holder keeps mounts alive across application restart. All are
removed after the test; this does not certify durable storage. Components have
memory/CPU/PID limits and bounded logs. Preflight requires at least 4 GiB
available RAM, disk reserve and no overlapping network routes.

1. Initialize native database/schema/web, two bounded services and real HTTP scoreboard.
2. Execute the new root-default reset supervisor without source/data/host mounts.
3. Place real engine flags through the SecretBin checker; both teams must pass.
4. Submit an organizer-reconstructed engine-issued opponent flag from team1's
   game identity; require OK, one capture and leaderboard offense increase.
5. Require the actual completed-round opponent flag ID in the participant HTTP feed.
6. Apply the private defensive patch and restart; later complete legitimate
   service/history checks must pass for both teams.

Step 4 is a wiring diagnostic, not a participant exploit or proof of the intended
solve. No flags/secrets are printed in the summary. Detailed diagnostics stay
in the root-only report.

## Deadlines and cleanup

Operations have a 450-second budget and the main process an eight-minute alarm.
Before containers start, an independent systemd timer is armed for ten-minute
owned-fixture cleanup. Engine, database and HTTP processes also have execution
lifetimes. Inspect the cleanup report rather than assuming a deadline succeeded.

Cleanup checks unpredictable labels and exact allowed names. Only this fixture's
containers/networks/volumes are removed. Original container identities/states
and images are verified afterwards. The timer stops after clean cleanup.
Reports, root-only generated configuration/code and the pinned tool remain for
review. No image prune or shared-VM shutdown occurs. Abrupt watchdog recovery,
persistent storage, final network and fleet capacity remain separate gates.

## Revision 1 stopped before service startup

The organizer's first run stopped at `docker compose version`, before game
fixtures were created. Follow-up confirmed Docker 29.1.3 and `unknown command:
docker compose`. Preserve the failed attempt; do not repeat its launcher.

Revision 2 bundles official Compose 2.40.3 Linux ARM64, SHA256
`d26373b19e89160546d15407516cc59f453030d9bc5b43ba7faf16f7b4980137`.
The driver verifies checksum/ARM64 ELF, copies it into its root-owned bundle and
uses an explicit per-fixture Docker CLI configuration. Exactly version 2.40.3
is required before containers start. No package install, engine upgrade/restart,
global configuration or legacy-tool fallback. Native tool execution and game
wiring subsequently passed in revision 2.

Sources: [official release](https://github.com/docker/compose/releases/tag/v2.40.3),
[Docker manual plugin installation](https://docs.docker.com/compose/install/linux/).

## Run revision 2 once

Windows PowerShell (about 18.4 MiB; existing images are not resent):

```powershell
scp -r -o ConnectTimeout=10 "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-game-stack-20261108-2" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Connect if needed:

```powershell
ssh hackon0013@4.187.169.60
```

Inside the VM:

```sh
bash "$HOME/silverhill/artifacts/native-game-stack-20261108-2/run-native-game-stack-20261108-2.sh"
```

The launcher checks the archive, refuses an existing revision-2 setup directory,
extracts under the organized setup folder and runs the verified manifest under
sudo. Enter passwords in the terminal. Expected duration: three to five minutes.

Success: `passed-native-game-wiring`, six checks, empty failures/cleanup errors,
original inventory/images preserved and zero running containers. Report:

```text
/opt/silverhill-pilots/arm-game-20261108/rehearsal-<token>/report.json
```

Paste the final summary/path. After failure or disconnect, preserve output/state
and review before retrying; do not blindly repeat either launcher.

## Local validation

Fourteen boundary tests cover configuration, ownership, cleanup refusals, tool
identity, routes, payload integrity, process identity and deadlines. Full suite:
272 Linux/root passes; Windows 246 passes and 26 platform skips. The complete
local amd64/runc adapter passed all six wiring checks and cleaned fixtures while
preserving originals. That adapter does not certify ARM images, runsc, native
preflight or systemd. Earlier host-side HTTP and Windows encoding failures remain
recorded. The official x86 Compose sibling passed version, isolated-plugin,
read-only daemon and frozen-configuration checks. The launcher passes Bash syntax.

[Evidence](../evidence/native-game-stack-preparation-20261108.json),
[master checklist](../../checked_test.md).
