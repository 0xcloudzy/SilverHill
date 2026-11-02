# Disk-backed SSH pilot

**Completed and passed, 2 November 2026.**
[Report](../evidence/disk-access-20261102-1-report.json): 19 checkpoints, six resets,
72.72 seconds, no operation/cleanup errors, ten original containers preserved.
Report downloaded and EC2 Stopped independently verified. Procedure below records
that completed session; do not automatically rerun or reuse its state. This joins the previously tested SSH broker and bounded
disk backend in one disposable three-team workflow. It uses a fresh state/report
prefix, `silverhill-disk-access-20261102-1`, and storage root
`/var/lib/silverhill-storage/access-20261102-1`. Prior evidence is not overwritten.

## Bound and scope

Existing development instance, installed gVisor and loaded neutral image only.
Six 64-MiB ext4 filesystems (384 MiB total), 512 inodes each, three non-root
containers, private temporary keys/accounts and a loopback-only SSH listener on
22222. Five-minute command plus 60-second termination allowance; independent
ten-minute poweroff timer. No new cloud resource, package install, Docker restart,
public ingress, live participant enrollment or host reboot.

The organizer delegates routine bounded testing and has already authorized the
operator to manage instance start/test/report/shutdown using existing access.
No automatic repeat or timer extension. A failure is saved and compute stopped.

## Performed checks to record

- Installed gVisor, bounded disk filesystems and required storage policy.
- Three authenticated accounts reach their own app as UID 1000; edits, logs,
  status and restart work; repeat restart is rate-limited.
- A forced terminal reaches the application shell. Actual direct TCP and remote
  TCP forwarding requests must be refused for the correct reason, rather than
  counted as rejected because SSH authentication or transport failed.
- Cross-team target, injection, team override and SFTP-style requests are refused.
- Two source-reset cycles for every team restore starter HTTP content, remove
  edits, retain distinct data and permit logs.
- The real broker refuses a mismatched pinned image policy.
- After all fixture containers are removed and storage detached, real SSH refuses
  unmounted backing directories before attempting container access.
- Verified reattachment and container recreation restore each team's status,
  data, starter content and logs through SSH.
- Scoped cleanup removes only fixture accounts/keys/listener/containers/volumes/
  images; original running containers are preserved. Report is downloaded and
  EC2 Stopped independently verified afterward.

## Build and execution

```text
python -B infra/pilot/build_access_pilot.py --disk-access
```

Verify the archive manifest against current source. Upload to a fresh directory,
schedule poweroff first, then run:

```text
sudo -n timeout --signal=TERM --kill-after=60s 5m python3 /home/ubuntu/silverhill-disk-access-20261102-1/run_access_pilot.py --disk-access
```

Save `~/silverhill-disk-access-20261102-1-report.json` as
`infra/evidence/disk-access-20261102-1-report.json`, even on failure. Stop promptly
without extending the timer. On cleanup failure retain uncertain disk state for
review rather than deleting unidentified storage.

## Scope still open after a pass

This is an on-server loopback SSH test, not participant-device/venue connectivity.
TCP forwarding and terminal probes do not test every agent/X11/tunnel mechanism.
The image-policy check does not exhaust unsafe runtime/mount/policy mutations.
Interrupted-helper recovery, real host reboot/boot ordering, final services and
event-scale load remain separate gates. S14 is closed within this actual loopback pass;
S15/F05 remain open until their complete requirements pass.
