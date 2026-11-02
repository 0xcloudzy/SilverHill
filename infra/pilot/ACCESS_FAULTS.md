# Access refusal and reset-recovery pilot

This is a disposable three-team, loopback-only test on the existing Ubuntu
development host. It requires installed gVisor, loaded fixture images and an
independent poweroff deadline 5–15 minutes away. It does not install packages,
restart Docker, open public ports or touch the original development containers.

Build with `python -B infra/pilot/build_access_pilot.py --fault-access`. The
builder refuses an existing archive or invalid storage host label. Preserve
completed archives/reports; a subsequent attempt requires a reviewed fresh
prefix. The current fixture uses 384 MiB fully allocated ext4 disk across six
source/data filesystems, each 64 MiB with 512 inodes.

The runner reuses the authenticated disk-access setup and then:

- Recreates only team 3's neutral fixture with ordinary runtime, wrong ownership
  label, read-only source, or an extra read-only organizer bind. The actual broker
  must refuse shell access for the expected reason, then the safe fixture returns.
- Makes the root-owned fixture reset script exit 23; checks helper removal,
  application recovery and persistent data.
- Delays that fixture script and sends SIGTERM to the exact reset broker matched
  by command, action and authenticated caller UID. Same-team and cross-team
  mutation attempts must fail while its operation lock is held.
- Sends SIGKILL to a second exact broker, verifies the app stays stopped with its
  identifiable helper, respects cooldown and checks recovery through the next
  authenticated restart.
- Exercises the production 60-second helper timeout and a normal source reset
  after the failures. Never lower the production timeout to make this test pass.

Reset helpers now have fixed target-derived names and ownership/image labels.
Creation completes before starting the helper, so a delayed create request can
only leave a stopped container. Recovery removes a verified helper by immutable
container ID and confirms absence before starting the app. Unknown ownership,
Docker errors or uncertain cleanup prevent application restart. A hard-killed
broker requires the next locked restart/reset or organizer recovery; this is not
an unattended background recovery daemon. Partial source edits after a failed
reset are possible; a subsequent successful reset restores the starter. Data is
never mounted in the reset helper.

Run the remote command with a four-minute bound and keep report streaming plus
final poweroff in that same SSH connection, with a shell EXIT trap for poweroff.
The runner emits one exact JSON frame and SHA-256. Capture it with
`infra/capture_report.py`; do not depend on a fresh login close to shutdown.
Independently verify EC2 Stopped and record report status, transport status and
cleanup separately. Do not automatically repeat a failed or completed run.

First attempt `access-faults-20261102-1` refused an overlong storage host label
before disk creation or fault execution. Its report, verified output checksum,
successful cleanup and confirmed stop are retained. The builder now checks this
label locally. Attempt 2 passed 18 checkpoints, including all four unsafe
container refusals, failed-helper recovery, locking, SIGTERM and SIGKILL recovery.
Its overall status remains failed: the timeout assertion matched the exact text
`60 seconds`, whereas Python reported a fractional remaining deadline. The
actual timeout, helper removal and app start appear in captured output, but its
post-timeout health checks and normal reset were skipped. Cleanup had no errors;
ten originals were preserved, checksum capture worked and EC2 Stopped was verified.

Fresh attempt 3 uses `--fault-tail` to run only the remaining timeout/recovery and
normal-reset checks after the common authenticated fixture setup. Completed
unsafe-container and signal cases are not repeated. The assertion now requires
nonzero exit, the timeout cause and measured elapsed time between 59 and 85
seconds; a local regression accepts the observed fractional error and rejects
wrong causes, success codes and a ten-second timeout. The production helper
timeout remains 60 seconds. Reports retain each attempt's individual status.

Attempt 3 passed all 12 checkpoints in 94.73 seconds, with the timeout operation
measured at 60.868 seconds. All helpers were absent, all three apps running and
all data markers intact after normal source reset. No operation/cleanup errors;
ten originals preserved. Report checksum and same-connection poweroff succeeded,
SSH exit 0; EC2 Stopped independently verified. See the
[combined interpretation](../evidence/access-faults-20261102-analysis.md).

These checks do not establish all SSH tunnel mechanisms, missing-runtime daemon
registration, abrupt power loss, malicious-kernel escape resistance, real-service
compatibility, final network isolation or event capacity.

References: [Docker force removal](https://docs.docker.com/reference/cli/docker/container/rm/),
[Python child timeout semantics](https://docs.python.org/3/library/subprocess.html#subprocess.run),
[Docker attached start exit handling](https://github.com/docker/cli/blob/master/cli/command/container/start.go).
