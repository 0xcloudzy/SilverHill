# One-hour SilverHill rehearsal — 11 November 2026

## Outcome and scope

The organizer supplied the final status and a read-only copy of all 146 saved
measurement snapshots plus the session, cleanup and storage-discard reports.
The scheduled scoring window was 13:28:17–14:28:17 IST. Measurements cover
13:09:20–14:28:18 IST, including setup, with median spacing 32.34 seconds.

Automatic teardown completed: `finished-disposable-rehearsal`, no cleanup errors,
original inventory preserved, original host network state restored, temporary
private keys retired, and disposable data deleted. The discard receipt confirms
120 team filesystem-image files and two platform filesystem-image files removed;
other SilverHill data was untouched. These are bounded storage files, not shared
Docker application images. The planned disposable allocation was 3456 MiB
(3.375 GiB). Post-cleanup host disk/RAM was not sampled.

This result is cleanup acceptance and resource evidence. It is not event capacity
certification or a verified complete participant solve/submission/scoring result.

## How automatic cleanup works

The uploaded, checksum-bound friends_rehearsal.py matches the inspected source.
Its worker checks the recorded session end on each sampling loop. At the end it
exits; the systemd service's ExecStopPost invokes scoped cleanup. That stops and
removes the session platform and owned team containers, retires temporary access
and networking, and verifies the preserved baseline. For this explicitly
disposable 60-minute package, it then verifies, detaches and deletes only the
newly allocated team/platform stores. Reports and measurements remain.

Cleanup begins around the end, not exactly at its timestamp; polling, sampling
and stopping services take additional time. A separately armed platform stop
deadline and the outer supervisor expiry provide additional bounds. The final
report does not record the exact second cleanup finished. Its completed status
is authoritative; the stored session phase `running` is stale session metadata.

The VM itself is not shut down. Docker images/software and retained earlier test
data remain. Azure's externally configured UDP ingress rule is not removed by
this cleanup; it was deliberately retained for the friends rehearsal. The
120-minute friends package retains source/data/scores until explicit deletion.

## Actual workload and timing

- Ten teams and six services were configured: 60 application containers plus ten
  common workspace containers, initially with applications stopped.
- Scoring began at 13:28:17 while all applications were stopped. Early checks
  consequently failed and subsequent historical checks could show recovering.
- First sample showing 54 opponent applications: 13:35:16.
- First sample showing those 54 plus Team01 ArchiveRoom: 13:35:51.
- Every later saved sample showed 55 applications; Team01's other five remained
  stopped. The 55-application period lasted about 52.4 minutes, not a full hour.
- The final 76 running containers were 55 applications, ten workspaces and
  eleven platform/checker containers. Those readings precede cleanup.
- The organizer externally connected over VPN/SSH, downloaded/uploaded source,
  and restarted the reviewed ArchiveRoom repair. Accepted opponent capture and
  final checker/SLA totals are not established by these resource reports.

## CPU and memory

Host: two vCPUs, 7916 MiB (7.73 GiB) total memory. Host CPU is normalized across
both vCPUs: 100% means the whole two-vCPU host was busy. It is distinct from
Docker's per-container CPU convention, where 100% represents one CPU core.

| Measurement | Result |
|---|---:|
| Quiet baseline, ten workspaces before platform startup | 0.86% mean host CPU; 930 MiB mean host RAM |
| Whole scoring hour, time-weighted mean CPU | 48.63% |
| 55-application period, time-weighted mean CPU | 49.03% |
| Whole-hour highest interval CPU | 100% |
| Whole-hour time in intervals at least 80% CPU | About 11.26 minutes |
| Whole-hour time in intervals at least 90% CPU | About 7.44 minutes |
| Whole-hour mean sampled host RAM | 3220 MiB |
| 55-application period mean sampled host RAM | 3416 MiB (3.34 GiB) |
| Sampled host RAM peak | 4170 MiB (4.07 GiB), at 13:36:23 |
| Minimum sampled available host RAM | 3746 MiB (3.66 GiB) |
| Last pre-cleanup host RAM | 3312 MiB |
| Last pre-cleanup Docker-reported total RAM | 2216 MiB |
| Highest sampled Docker-reported total RAM | 3214 MiB |

CPU averages integrate each /proc/stat counter interval, clipped to the selected
time window. Threshold durations refer to those interval averages, not exact
instantaneous busy time. RAM figures are snapshots; brief peaks can be missed.
Host used RAM is MemTotal minus MemAvailable, rather than simply treating all
filesystem cache as unavailable. Docker's reported aggregate is not the complete
host requirement; host services, runtime processes and accounting differences
matter.

### Application and platform breakdown

Per-instance Docker memory after a two-minute settling period:

| Role | Mean MiB | Highest sampled instance MiB |
|---|---:|---:|
| SecretBin | 28.68 | 29.61 |
| ArchiveRoom | 30.03 | 33.40 |
| TelemetryHub | 28.26 | 28.46 |
| KVS-Net | 28.32 | 28.53 |
| ByteCalc | 28.34 | 28.64 |
| BitVault | 28.39 | 28.64 |
| Common workspace | 15.04 | 17.86 |

At the final sample, application containers accounted for 1583.87 MiB,
workspaces 151 MiB, and the shared platform/checkers 480.84 MiB. Checker processes
vary with rounds: individual sampled checker-container peaks reached roughly
128–188 MiB. Do not sum individual peaks as though they all happened together.

The repeating CPU and memory bursts are consistent with periodic checker rounds.
Docker's short CPU snapshots also point toward the six checkers: their combined
mean snapshot CPU was about 57.84% of one core, versus about 13.86% for all 55
application containers. These short, asynchronously collected samples are useful
for locating work; they are not a precise time-integrated attribution of host CPU.

## Storage

| Area | Initial reported use | Final reported use | Highest sampled use |
|---|---:|---:|---:|
| All 60 source filesystems | 2.148 MiB | 2.152 MiB | 2.152 MiB |
| All 60 application data filesystems | 1.406 MiB | 7.250 MiB | 7.926 MiB |

Application data grew by 5.844 MiB between the first and last observations.
Usage fluctuated during play, so final size is not the peak or a direct measure
of cumulative bytes written. These are filesystem readings, not pure flag bytes.
They exclude the platform database, host logs, Docker images and other host files.

Reservation: 10 teams × 6 services × (16 MiB source + 32 MiB data) = 2880 MiB,
plus 512 MiB database and 64 MiB static storage = 3456 MiB. Filesystem metadata,
journaling and reserved blocks mean not all provisioned capacity is usable for
application files. Low file usage does not automatically release preallocated
host space. This run's disposable teardown subsequently removed those stores.

The final 8.381 GiB host-free reading precedes deletion; it is not the present
post-cleanup free-space measurement. The collector did not sample actual platform
filesystem use, inode high-water marks or disk latency/IOPS.

## What the run supports

1. Automatic scoped shutdown, access retirement, preservation checks and
   disposable storage removal worked in this run.
2. These applications have low ordinary memory footprints, around 28–30 MiB
   per running instance. The 128 MiB cap is headroom, not observed reservation.
3. RAM stayed broadly stable after startup; this hour shows no sustained rising
   memory trend. It cannot rule out slower leaks or behaviour under attack/load.
4. Application data was tiny relative to the rehearsal's 32 MiB-per-instance
   data bounds. This strengthens the case for measured smaller final quotas,
   rather than the historical unmeasured 128 MiB defaults. Five-hour writes,
   participant traffic, temporary SQLite files and exhaustion recovery still
   need consideration before reducing limits again.
5. CPU needs more attention than RAM in this small-host rehearsal: about half
   of the two-vCPU host on average with recurring near-saturation, not only one
   startup spike. Investigate checker concurrency/timing before extrapolating
   to 50 or 104 teams. Any tuning must preserve complete, timely checker rounds.
6. Start applications during an unscored preparation period before starting
   scoring. Keep historical checks; late startup should remain visible.

## What the run does not establish

- All 60 services running, all ten teams actively playing, or concurrent device
  capacity. Only one external player and 55 running applications were observed.
- Final healthy checker counts, SLA totals, accepted captures or leaderboard
  correctness for this whole hour. The disposable scoring database was removed;
  the downloaded reports do not contain its final rows. Save a final game-result
  summary before disposable deletion in a future rehearsal.
- OOM/restart counts, complete request latency, disk performance, final-event
  network load, attack-pressure resilience, five-hour reliability or host reboot
  recovery. Container visibility at 32-second intervals cannot prove no brief crash.
- A final VM size, or a mandatory 256 GiB disk. Caps and linear multiplication
  are planning tools; they are not measured full-event capacity.

Evidence is retained privately under
infra/private/one-hour-report-20261111-9c83e7eb/:
report.json, discard-result.json, sessions.json, metrics.jsonl and analysis.json.
The verified plot is resource-timeline.png in that folder. No credentials or
live flags were collected. Collection and analysis made no VM changes.
