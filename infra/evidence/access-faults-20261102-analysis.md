# Access refusal and reset recovery — 2 November 2026

The broker recovery change was exercised against three private neutral fixtures
with six bounded disk filesystems. Docker/gVisor, authenticated loopback SSH and
the actual privileged broker were used. This is separate from the 64-test local
suite, whose privileged/Docker operations are mocked.

| Attempt | Raw result | What ran | Cleanup and reporting |
| --- | --- | --- | --- |
| [1 report](access-faults-20261102-1-report.json) | Failed; 1 checkpoint | Runtime present; fixture setup refused overlong storage label before disk creation/fault cases | No cleanup errors; originals preserved; checksum frame captured and final poweroff requested in same SSH connection |
| [2 report](access-faults-20261102-2-report.json) | Failed; 18 checkpoints | Common authenticated setup; four unsafe shell refusals; failed helper; operation locking; SIGTERM cleanup; SIGKILL leftover recovery | No cleanup errors; originals preserved; exact checksum frame captured; overall SSH exit 1 retained |
| [3 report](access-faults-20261102-3-report.json) | Passed; 12 checkpoints | Common authenticated setup, then focused timeout/data recovery and normal reset; prior unsafe/signal cases skipped | No operation/cleanup errors; originals preserved; checksum frame captured; SSH exit 0; final poweroff in same connection |

Attempt 2's final assertion expected the exact phrase `60 seconds`. The actual
error was a Docker attached-start timeout after `59.99998301299999 seconds`.
Captured stdout records helper removal and application start. The script then
stopped before post-timeout health/data checks or its final normal reset. Those
unexecuted checks are not claimed for attempt 2 and its raw report remains failed.

The corrected assertion checks nonzero failure, timeout cause and measured
elapsed time between 59 and 85 seconds, with regression coverage for fractional
remaining deadlines, wrong causes, success codes and a ten-second timeout.
The production helper limit remains 60 seconds. Fresh attempt 3 measured
**60.868 seconds** for the authenticated timeout operation, verified the helper
absent and app running, retained team 3 data, then restored the normal helper.
A successful team 1 reset restored the frozen HTTP starter; subsequent checks
confirmed all three helpers absent, apps running and distinct data intact.

Actual unsafe cases in attempt 2 were ordinary `runc`, another team's ownership
label, read-only source volume and an extra read-only organizer bind. Each was
rejected by the expected broker restriction before shell access. The safe
fixture was restored. Missing gVisor registration was **not** tested; the shared
Docker daemon was not reconfigured or restarted.

Reset writers now use identifiable names and ownership/image labels. A separate
create phase finishes before starting the helper; a delayed create can only leave
a stopped helper. Cleanup removes its verified immutable ID and confirms absence
before starting the app. A SIGKILL cannot execute finally blocks; the app stayed
stopped and the next authenticated, locked restart recovered its leftover helper
after cooldown. The global lock refused same-team and cross-team concurrent
mutations without restarting the other app. Unknown ownership or daemon/cleanup
errors refuse app recovery; those error paths have local mocked coverage.

Each test used the existing server, already-installed runtime and already-loaded
image, 384 MiB allocated disk and a four-minute command limit under an independent
ten-minute shutdown deadline. No new server, public ingress or billing change.
Ten originally running containers were preserved before each final shutdown.
Failed attempts and frozen archive hashes are retained; completed fault cases
were not automatically repeated in the focused tail run.

Lifecycle records:
[attempt 1](access-faults-lifecycle-20261102-1.json),
[attempt 2](access-faults-lifecycle-20261102-2.json),
[attempt 3](access-faults-lifecycle-20261102-3.json).
These distinguish test result, report checksum, SSH exit and independently
observed EC2 state. The final stream transport is now live-tested; the earlier
reboot report's failed SCP provenance remains unchanged.

Remaining gates: missing-runtime registration, agent/X11/tunnel mechanisms,
compromised-service egress/host/metadata/backend isolation, real devices, final
multi-host mapping, real-service storage/recovery and event scale. A host reboot
or abrupt loss during an active reset was not exercised. Failed source reset may
leave partial source; a subsequent successful reset restores the starter.
