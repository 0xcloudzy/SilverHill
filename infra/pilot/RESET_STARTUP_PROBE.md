# Reset-helper startup comparison — prepared, not approved to run

The second live report is saved as
`infra/evidence/reset-diagnostic-20261102-1-report.json`. All three source resets
failed in cycle 1. Team 1 helper exited 2; teams 2/3 returned Docker exit 125 with
gVisor `containerManager.StartRoot ... EOF`. Applications resumed afterward,
cleanup reported no errors, and the organizer confirmed the instance Stopped.
The second cycle was correctly skipped. Do not rerun that old diagnostic.

## Hypothesis and purpose

The reset helper has `--pids-limit 32`; successful service containers use 64.
gVisor's [resource model](https://gvisor.dev/docs/architecture_guide/resources/)
says Sentry threads/memory and platform stub processes are subject to container
resource limits. A low PID ceiling could explain startup failure. This is a
hypothesis; current evidence does not establish PID exhaustion or rule out
memory pressure, a runtime fault or another startup problem. The old report's
`OOMKilled: false` describes the application container, not the reset helper.

The existing reset command deletes its helper on exit (`--rm`), losing its
inspect/log state. The new standalone probe retains only its own helper until
that case's state/log/resource samples are recorded, then removes it.

## Exact proposed test

- Same existing development host and already-loaded image/runtime; no packages,
  runtime update, Docker restart, accounts, listener or network changes.
- Four sequential synthetic reset-helper startups: PID ceilings **32, 64, 64, 32**.
  Hold memory at 128 MiB, CPU at 0.25, no network, read-only root, dropped
  capabilities except the same three reset permissions, and source-only writable
  mount. The production broker/helper/limits remain unchanged.
- Use the exact unchanged reset helper (verified SHA-256) with disposable starter/
  edited files. A separate data marker is never mounted into the helper.
- Each case has a 20-second startup/client limit. Record stdout/stderr, helper
  inspect state and logs, reset result and untouched data marker. Best-effort
  sampling retains peak observed cgroup usage/PID/OOM counters; absent samples
  cannot establish absence of pressure.
- Bound storage to a 16-MiB temporary RAM mount. Remove only named experiment
  containers/volume/mount and check original running containers remain up.
- Independent host shutdown deadline **10 minutes**, command limit **3 minutes**
  plus at most 60 seconds for forced termination. Save the report and stop promptly.
  Failure does not authorize an extra run or timer extension.

Even a clean 32-fails/64-passes comparison supports a candidate fix only; the
three-team authenticated reset/data test must pass before closing checklist A08.
Mixed/all-pass results leave the earlier issue unresolved.

## Preparation completed locally

`probe_reset_startup.py --prepare` creates
`silverhill-reset-startup-20261102-1.tar.gz` with the probe, unchanged helper and
checksum manifest. It has no private keys or enrolled participants. Twenty-one
offline tests pass, including counter preservation and conservative interpretation
of incomplete/mixed experiment results. The real experiment has not run.

## After explicit approval

The organizer starts the existing Sydney instance and copies its new DNS. Use
absolute private-key paths and single commands, one at a time. Avoid pasting a
`Read-Host` prompt together with subsequent command lines: it consumed script text
in the previous manual session. Do not run on stale addresses.

1. Schedule `sudo -n shutdown -P +10` over SSH with BatchMode/connection timeout;
   if this fails, stop through AWS immediately.
2. Upload the prepared archive and extract only if the fresh directory
   `/home/ubuntu/silverhill-reset-startup-20261102-1` is absent.
3. Run `sudo -n timeout --signal=TERM --kill-after=60s 3m python3
   /home/ubuntu/silverhill-reset-startup-20261102-1/probe_reset_startup.py --run`.
4. Copy `~/silverhill-reset-startup-20261102-1-report.json` to
   `infra/evidence/reset-startup-20261102-1-report.json`, including on a failed test.
5. Shut down immediately and confirm EC2 Stopped. Preserve all reports/older bundles.

No start or remote action is authorized by creating this document. Ask before
this further use of AWS resources, as requested by the organizer.
