# Native common-workspace SSH pilot

**Organizer-run native test passed all four checks on 7 November.** Failures and
cleanup errors are empty; temporary SSH accounts, keys, sudo rule, listener and
configuration were removed. All 46 stopped originals were preserved; zero
containers running, bounded storage retained. Do not rerun the passed test.
[Native evidence](../evidence/azure-arm-common-ssh-20261107-1.json).

This closes only the two-team loopback common-SSH gate. No VPN/public access,
external participant device, scoreboard or event-capacity acceptance is implied.
A later client disconnect happened after the full report; it does not invalidate
the test or establish VM power state.

The package reuses the verified two-team bounded storage and ARM64 images.
Applications start stopped. Two temporary key-authenticated accounts enter their
assigned common workspace at `/workspace/challenges`, containing `secretbin/`.
The application and workspace remain separate containers.

## Scope and safeguards

- Dedicated SSH listener on `127.0.0.1:22222`; independent five-minute deadline.
  No normal SSH configuration/reload, cloud firewall or VPN changes.
- Fresh fixed accounts/group only; refuse existing names, IDs, paths or listener.
  Password login, forwarding, user environment and user startup files disabled.
- Root-owned empty account homes, per-account public keys, forced command and
  scoped broker-only sudo rule. No host shell or Docker socket for participants.
- Real authenticated terminals, wrong-team authentication and command rejection,
  source edit, app stop/start and exact source reset with retained data.
- Original reset implementation; no injected reset fault in this pilot.
- Eight-minute main deadline, seven-minute controller deadline, bounded guest
  lifetime and guarded cleanup. Only unchanged, owned temporary accounts, keys,
  rule, listener, containers and configuration are removed. Preserve state on
  ambiguity. Existing 46 stopped containers and persistent pilot storage remain.
- No image build, provider resize, VM restart or shutdown.

Success requires `passed-native-common-ssh`, four passed checks, empty failures
and cleanup errors, `native_common_ssh_tested: true`, original inventory preserved,
zero running containers, temporary configuration removed, and temporary SSH
accounts/keys/rule removed. A participant device and routed VPN remain untested.

## Frozen package and completed commands (reference only)

`native-common-ssh-20261107-1.tar.gz`, 42,393 bytes, 12 reviewed members including
manifest; no challenge source, solutions or credentials.

```text
6b23868491e829ad9e6f85d154879ab46db91eb0c722914197ff73d196981e38
```

Upload the archive and guarded launcher from Windows PowerShell:

```powershell
scp "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-common-ssh-20261107-1\native-common-ssh-20261107-1.tar.gz" "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\native-common-ssh-20261107-1\run-native-common-ssh-20261107-1.sh" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Then run this single line in the existing VM SSH terminal:

```sh
bash "$HOME/silverhill/artifacts/run-native-common-ssh-20261107-1.sh"
```

The launcher verifies the archive checksum, refuses an existing extraction path,
extracts only into `~/silverhill/setup/` and executes the frozen pilot. Avoid
duplicating a pasted multi-line shell block. On failure, retain the output and
report; do not blindly rerun. Reports stay under
`/opt/silverhill-pilots/arm-workspace-20261107/reports/native-common-ssh-TOKEN/`.

## Local preparation evidence

Complete suite: 242 Linux/root passes; Windows 218 passes and 24 platform skips.
Thirteen SSH preparation tests cover frozen input, effective settings, scoped
sudo, client authentication/command handling, real key generation/removal,
permission handling, listener collision, changed-account/credential preservation,
independent timeout and helper-bytecode suppression. The local Linux environment
has no SSH server installed, so actual SSH runtime acceptance remains native.

[Preparation evidence](../evidence/native-common-ssh-preparation-20261107.json).
