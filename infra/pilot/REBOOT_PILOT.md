# Storage-first host reboot pilot

**Completed, 2 November 2026:** seven reboot checks passed in 47.91 seconds.
[Captured verification JSON](../evidence/reboot-20261102-1-stdout-report.json) and
[provenance/lifecycle](../evidence/reboot-lifecycle-20261102.json) record the result.
All six markers survived automatic storage-first boot; ten originals recovered;
fixture cleanup reported no errors; EC2 Stopped independently verified.

The SCP report fetch failed after `shutdown -P +2` enabled PAM nologin for new
connections. The complete JSON was recovered from recorded existing-channel
stdout, not a separate file download; no remote file-byte checksum was verified.
The wrapper's transport exit was 1 although the reported test result passed.
Future framed/checksummed streaming is locally tested only. The frozen executed
archive is retained; a future run needs a reviewed fresh state/report prefix. This uses a fresh three-team neutral fixture
and an actual reboot of the existing development host. It does not create cloud
resources, change Docker configuration, install packages or expose public ports.
Original development containers will stop during reboot and must return running.

## What is being tested

`startup.py` validates root-owned project/policy/storage identities and safe Compose
settings. New generated projects include a reviewable systemd service template.
Docker restart stays `no` for team services. The service runs after Docker,
attaches/verifies existing disk images, then starts only its declared containers.
It refuses foreign volume consumers, wrong identities and missing storage beneath
running apps. Stopped, previously validated project containers can be recreated
without deleting their volumes. Startup never allocates or reformats storage.

The pilot uses six 64-MiB images, 512 inodes each, distinct source/data markers and
the existing loaded image/gVisor. It installs only three specifically named pilot
units and a root-owned pilot project. The main game's configuration is untouched.

## Budget and reboot safeguard

Schedule the ordinary ten-minute poweroff before preparation. The pilot reads that
exact absolute deadline and installs an enabled `OnCalendar` timer with
`Persistent=true` under `/etc/systemd/system`. It confirms the timer's next expiry
matches the original deadline. This guard survives reboot; the test does not
extend the budget or replace it with a fresh relative ten-minute timer.

After reboot, rearm an ordinary **two-minute** poweroff before verification and
cleanup. Cleanup refuses to remove the persistent guard unless the ordinary
poweroff is no later than the original deadline. Finally download the report and
request immediate shutdown, then independently verify EC2 Stopped. There is one
planned reboot, no automatic repeat or deadline extension.

## Recorded two-phase procedure and reporting correction

1. Build `python -B infra/pilot/build_reboot_pilot.py`, verify its manifest and
   upload/extract into a fresh directory. With the ten-minute timer active, run
   `sudo -n timeout --signal=TERM --kill-after=30s 3m python3 /home/ubuntu/silverhill-reboot-pilot-20261102-1/run_reboot_pilot.py prepare`.
2. Download the `-prepare.json` report. Only on `ready-for-reboot`, issue the one
   planned `sudo -n systemctl reboot`. Keep monitoring within the original deadline.
3. Reconnect using the same known SSH host key, schedule `shutdown -P +2`, then run
   the runner's `verify` action with a two-minute command bound. This checks that
   host boot ID changed, the boot service activated in this boot, correct disks
   were mounted before containers, all markers survived and original containers
   returned running. It then performs ownership-checked fixture cleanup.
4. **Correction for future runs:** keep verify, report streaming and final poweroff
   in the same authenticated SSH connection. A fresh SCP/SSH login may be rejected
   once poweroff is less than five minutes away. Updated `publish` emits the exact
   JSON file between markers plus SHA-256; `infra/capture_report.py --out PATH`
   captures and verifies it locally. Do not claim this new framing was live-tested
   in the completed run. If a new login is rejected, stop through the EC2 console;
   do not remove/bypass PAM nologin. Preparation failures use `abort`
   only for cleanup; uncertain state is retained and reported, never blindly pruned.

Reports are stored under `infra/evidence/`. The root-only original-container IDs
and unit checksums are kept outside the public report. The runner refuses reused
state/unit/image paths. Any changed ownership/unit hash blocks destructive cleanup.

## Limits

A successful three-team reboot establishes this controlled storage-first startup
path and marker retention. It does not prove abrupt-power-loss recovery, real
challenge migrations/backups, final scale, host replacement or multi-host failover.
S15/F05 remain open for their remaining real-service/final-scale scope.

References: [systemd service ordering](https://www.freedesktop.org/software/systemd/man/255/systemd.service.html),
[persistent calendar timers](https://www.freedesktop.org/software/systemd/man/255/systemd.timer.html),
[scheduled shutdown login behaviour](https://www.freedesktop.org/software/systemd/man/255/shutdown.html).
