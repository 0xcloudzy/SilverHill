# Latest one-hour rehearsal resources — 11 November 2026

## Evidence and actual workload

The organizer downloaded the latest run's saved reports using the read-only
collector with `--latest`. Source stage:
`/opt/silverhill-pilots/silverhill-rehearsal-multi-9019ab9396e8`.
The earlier original run is a different stage and is not substituted here.

There are 114 snapshots, from 18:45:14 to 19:55:21 IST, with median spacing
35.68 seconds. Scoring ran from 18:55:12 to 19:55:12 IST. All 60 applications
first appear at 18:55:56 and remain visible in every later snapshot, about
59.26 minutes through the scored end. This does not rule out brief interruptions
between samples. Ten workspaces and eleven platform/checker containers accompany
them: 81 observed containers after startup. Ten prepared teams do not mean ten
concurrently active human teams.

The automatic sampler calls its measurement routine, then sleeps 30 seconds;
collection time makes the actual interval longer. A mid-run organizer output
already showed 23 saved samples, including an early 4910.79 MiB host-memory
peak. Final saved data now establishes the later/higher peaks below.

## Whole-host usage

The host has two vCPUs and about 7916 MiB RAM (7.73 GiB). Host CPU 100% means
both CPUs are busy; Docker's container CPU 100% means one core. Host used RAM
is total minus available, rather than counting all filesystem cache as used.

| Measurement | Latest run |
|---|---:|
| Quiet baseline, ten workspaces and no game platform/apps | 0.76% mean CPU; 965 MiB mean host RAM |
| Whole scored hour, time-weighted mean CPU | 49.35% |
| Highest interval CPU | 95.88% |
| Time in sampled CPU intervals at least 80% | 7.47 minutes |
| Time in sampled CPU intervals at least 90% | 3.22 minutes |
| Whole-hour mean sampled host RAM | 3584.65 MiB (3.50 GiB) |
| Highest sampled host RAM | 5015.49 MiB (4.90 GiB), at 19:01:33 IST |
| Lowest sampled available RAM | 2900.54 MiB (2.83 GiB) |
| Last saved host RAM, before cleanup | 3446.25 MiB (3.37 GiB) |
| Last Docker-reported container RAM | 2345.43 MiB (2.29 GiB) |

All recorded CPU percentages were independently compared with their saved
`/proc/stat` counter deltas. CPU averages integrate intervals clipped to the
scored hour; all 3600 seconds are covered. RAM means/peaks are snapshots and can
miss brief events. The earlier 114-sample count includes setup; 94 sample
timestamps fall inside the scored window.

After two minutes of application settling, ordinary per-instance Docker memory
averages were 28.21–29.44 MiB for applications and 14.84 MiB for workspaces.
At the final saved sample, applications account for 1714.09 MiB, workspaces
148.55 MiB and platform/checkers 482.79 MiB. Docker totals exclude additional
host/runtime accounting and cannot replace whole-host measurements.

CPU bursts continue throughout play. Their pattern is consistent with checker
rounds; individual Docker snapshots also identify checkers as substantial CPU
users. That is evidence to inspect checker scheduling, not proof of exact
time-integrated CPU attribution. Individual checker RAM snapshots reached
293–329 MiB; those per-container peaks must not be summed as simultaneous usage.
The host-memory peak occurred early, and later memory is broadly stable.

## Disk usage and allocation

| Across all 60 team/service filesystems | First saved use | Last saved use | Sampled peak |
|---|---:|---:|---:|
| Editable source | 2.148 MiB | 2.148 MiB | 2.148 MiB |
| Application data | 1.406 MiB | 9.527 MiB | 9.527 MiB |

Data growth was 8.121 MiB across the run. These are filesystem readings, not
pure flag bytes. They exclude the scoring database, shared images, host logs
and backups. Per-service high-water marks/inode usage were not collected.

This native run used 8 MiB source plus 8 MiB data per service. Reservation was
960 MiB for team filesystems plus 576 MiB for platform storage: 1536 MiB total,
or 1.5 GiB. That is allocated capacity, not the tiny amount of occupied team-file
space above. The final host-free reading was 10.224 GiB before cleanup, not a
post-cleanup measurement. The final discard receipt reports removal of 120 team
filesystem files and two platform filesystem files; other SilverHill data was
untouched. Automatic cleanup was successful, as separately recorded.

The 8+8 profile now has a completed native one-hour workload observation. It
still needs five-hour/participant-write pressure and exhaustion/recovery
acceptance; this run does not justify reducing quotas further on its own.

## Comparison and limits

| Measurement | Earlier original run | Latest recheck |
|---|---:|---:|
| Observed full workload | 55 apps for about 52 minutes | 60 apps for about 59 minutes |
| Mean CPU over scored hour | 48.63% | 49.35% |
| Mean host RAM during loaded period | 3416 MiB | 3585 MiB |
| Highest sampled host RAM | 4170 MiB | 5015 MiB |
| Highest sampled host CPU | 100% | 95.88% |
| Reserved team plus platform storage | 3.375 GiB | 1.5 GiB |

These runs differ in startup and activity; this is a comparison, not a controlled
scaling benchmark. CPU remains the main visible pressure on the small two-vCPU
host. RAM has headroom in these measurements, and team data usage is small.
Maximum-roster capacity, realistic concurrency, checker completion deadlines,
submission latency, sustained disk performance and five-hour reliability remain
separate acceptance gates. Resource samples alone do not establish the final
checker/SLA/capture totals. Final score exports were not collected in this step.

Raw reports, calculated analysis and the verified timeline remain private under
`infra/private/recheck-report-20261111-ce6640a1/`. Collection changed nothing on
the VM; analysis was local. Public website uptime and post-cleanup baseline
were not measured by this collection.
