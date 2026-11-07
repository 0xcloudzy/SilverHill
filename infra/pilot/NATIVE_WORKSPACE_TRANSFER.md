# Optional workspace source transfer

Status, 8 November: **candidate only; native acceptance failed**. The accepted
common SSH fixture and its byte-pinned dependencies remain unchanged. The new
path is disabled unless the organizer explicitly enables its separate policy
flag. Do not enable it for participants based on the local results.

`transfer_gate.py` recognizes only the exact configured SFTP subsystem request.
Other requests go to the unchanged shell gate. The root `team_transfer.py`
derives team identity from the authenticated operating-system account, verifies
the assigned workspace/storage/runtime/mount profile, and attaches to its
immutable container ID as UID1000. It does not run a host SFTP server or expose
the Docker socket. No new listening port or permanent transfer container exists.

The copy-only workspace derivative includes Debian's verified standalone
OpenSSH SFTP server and its license. It adds a non-login UID1000 account record.
The protocol starts in `/workspace/challenges`; only assigned source mounts are
writable. Symlink/hardlink/copy-data requests are denied. Transfers have a
300-second guest deadline and two aggregate transfer slots per team, held by
inherited lock descriptors during Docker attachment. These slots are separate
from shell sessions; a combined shell-plus-transfer limit is still pending.

## Evidence and limitations

- Five actual local amd64/runc protocol checks passed: byte-exact transfer and
  rename, team isolation, protected paths, denied links and reconnect retention.
  These do not validate SSH authentication or native gVisor behavior.
- The local suite passed 284 tests under Linux/root; Windows passed 255 with 29
  platform skips. This is the preparation checkpoint, not native acceptance.
- Native revision 1 failed before its first completed checkpoint with
  `Unexpected authenticated SFTP result: Connection closed`. The server's
  `-Q requests` query and preceding common shell step had completed, but this
  does not prove an actual SFTP protocol exchange worked.
- The organizer supplied complete failed-run output: no operation checkpoints,
  empty cleanup errors, originals/images preserved, zero running containers,
  temporary SSH accounts/keys/rule/configuration removed. The later read-only
  tail of the ERROR-level SSH log returned no text. Root cause is unconfirmed.
- Failed report: `native-workspace-sftp-0a5757b4f285ab4c/report.json` beneath the
  existing private ARM workspace report directory. Preserve the failed package.
  Its imported workspace image remains available; revision 1 intentionally
  refuses a blind rerun because its tag now exists.
- `native_sftp_startup.py` is a separate, small diagnostic using that exact
  already-imported image. It sends a binary SFTP INIT while keeping stdin open
  until the version reply, captures stderr, and removes its own container.
  No SSH accounts, ports, network, mounts, team files or Docker settings change.
  It requires the named ARM host and 46 stopped originals. One UID1000,
  network-none, read-only runsc-workspace container has a 128 MiB memory ceiling,
  0.25 CPU quota and 64 PID slots. Its internal alarm is 20 seconds; host attach
  timeout is 35 seconds. Original inventory and zero running containers are
  checked afterward. Local amd64/runc diagnostic execution passed and cleaned
  up; the organizer-run native diagnostic also passed with UID1000, a valid version reply, empty stderr/failures/cleanup errors, preserved originals and zero running containers. [Evidence](../evidence/azure-arm-sftp-startup-20261108-1.json).

File-transfer memory peaks have **not** been measured. Guest processes share the
workspace ceiling; host SSH, sudo, broker and Docker attachment processes also
consume resources outside that ceiling. Neither this pilot nor the two-team
game samples establish event-size capacity. No VM scaling or cloud access was
performed to prepare the diagnostic.

## Focused SSH handoff diagnostic

`native_sftp_handoff.py` reuses the exact already-loaded candidate image after
verifying its immutable identity, architecture, layers and user. It does not
import or rebuild images. It uses the original accepted helper bytes, with
separately generated diagnostic copies of the outer gate and transfer broker.
Access checks are unchanged; binary stdout remains untouched. Broker stderr and
function/exception markers go to a root-owned mode-0600 private report log. The
loopback listener logs session events; complete client stderr is also retained.

Two temporary common workspaces test existing source downloads only. No app
container starts, source/data writes, service operations or public network changes.
The main diagnostic deadline is two minutes; existing listener/container lifetime
guards and ownership-checked cleanup remain. Two real Linux logging tests verify
byte-exact stdout and refusal of linked or permissive logs. Organizer-run native handoff revision 1 failed after accepted key authentication
and forced-command startup. Broker log empty; the supplied 100-line client tail confirms authentication and subsystem
acceptance followed by remote exit 1, without error text. Root cause remains
unconfirmed. Cleanup passed, temporary accounts/listener/
configuration were removed, originals/images preserved and zero containers
running. [Evidence](../evidence/azure-arm-sftp-handoff-20261108-1.json).
A later success would establish only authenticated shell/download,
not full transfer, reset-concurrency, memory or participant-device acceptance.

### Client error visibility

The supplied client tail confirms remote exit 1 after authentication/subsystem
acceptance. OpenSSH 9.6 session.c passes its subsystem flag as ignore_fderr into
session_set_fds, selecting CHAN_EXTENDED_IGNORE. A disposable local Debian SSH
reproduction likewise discarded subsystem stderr. This explains why a verbose
client still lacks the underlying message; it does not identify the failure.
Primary source: [OpenSSH session.c](https://github.com/openssh/openssh-portable/blob/V_9_6_P1/session.c).

After correcting local fixture-only setup issues (Windows path rendering and a
missing system-Python interpreter path), the exact outer gate/sudo entry worked
with a synthetic root broker and real SFTP download. This tests dispatch only;
the real storage/runtime-verifying broker was not exercised locally. All local
reproduction containers were removed and original container states preserved.
No Azure access, public listener or production permission/runtime change. Read
the existing native sudo audit before another native run; preserve all failed
reports. A future handoff diagnostic should also use an ordinary SSH exec probe
so pre-broker stderr is visible, without bypassing any access checks.

## OpenSSH command-format correction and revision 2

The supplied sudo audit covers both failed attempts: workspace broker invocations
are present, but no transfer broker invocation or sudo denial is recorded.
OpenSSH 9.6 `servconf.c` assembles a no-argument subsystem with `"%s %s"`, leaving
one trailing ASCII space; 10.0 omits the separator when the argument string is
empty. The original gate rejected this spelling before invoking sudo.
Primary sources: [9.6 formatter](https://github.com/openssh/openssh-portable/blob/V_9_6_P1/servconf.c),
[10.0 formatter](https://github.com/openssh/openssh-portable/blob/V_10_0_P1/servconf.c).

A disposable local authenticated SSH/SFTP fixture supplied the same padded
command to the unchanged gate and then the corrected gate: old client exit 255
with Connection closed; corrected download succeeded with exact synthetic bytes.
The broker was synthetic; this emulates the command formatting, not an actual
9.6 daemon or the real runtime/storage broker. [Local evidence](../evidence/local-sftp-gate-compat-20261108-1.json).
Native confirmation remains pending. No real challenge material is published.

The correction accepts only each existing exact subsystem command and that
command plus one ASCII space. Leading spaces, repeated spaces, tabs, newlines,
arguments and injected commands remain rejected. There is no generic strip or
shell parsing, extra sudo permission, alternate runtime or host SFTP fallback.

Revision 2 is a fresh approximately 52-KB package with no image archive. The
explicit `--reuse-verified-image` mode requires the already loaded exact image,
native platform/layers, UID1000 and no implicit volumes, checks again before
fixtures, and refuses absence/mismatch without importing a replacement. The
original fresh-import path still refuses an existing tag. Frozen revision 1
and its failure are preserved.

The full transfer pilot checks both exact older/newer spellings through normal
SSH exec before a real subsystem transfer. This preserves pre-protocol errors.
It saves each SFTP result privately. While two transfer slots are occupied it
checks that a third SFTP fails, then verifies the same admission refusal through
an ordinary SSH exec request whose stderr is visible. OpenSSH subsystem stderr
is not used as the reason assertion. No application/checker/game tests are
repeated except service operations needed to validate the changed transfer path.

Seven functional checkpoints cover shell/download, negative authentication and
commands, binary upload/rename/download and protected paths, modern SCP, live
transfer admission, stopped-app source access and source reset retaining data.
Eight-minute main deadline and prior listener/container cleanup guards remain.
Active-transfer/reset overlap, actual peak overhead, final participant networking
and event-size capacity remain separate gates even if this pilot passes.
