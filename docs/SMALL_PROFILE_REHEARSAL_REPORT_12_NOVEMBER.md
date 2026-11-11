# Completed SilverHill rehearsal — 11–12 November 2026

The ten-team, 2+4 MiB rehearsal completed its scored hour. All **1,800 recorded
checker results were OK**, final scores were frozen, and automatic cleanup
reported no errors. This accepts the observed ten-team hour; larger-roster,
five-hour and deliberate quota-pressure acceptance remain open.

## Evidence and workload

Rehearsal: `silverhill-rehearsal-multi-86125b9bb1b7`.
Session: `silverhill-event-friends-86125b9bb1b7-s01`.
Scoring: **11 November 23:15:53 to 12 November 00:15:53 IST**
(11 November 17:45:53–18:45:53 UTC).

The organizer downloaded saved reports read-only from the matching pilot stage.
There are 182 resource samples including preparation; 95 timestamps fall within
the scored hour. Median spacing is 35.19 seconds. CPU counter intervals cover
all 3,600 scored seconds. RAM and filesystem snapshots can miss brief peaks.
Every scored-window sample contains 60 applications, ten workspaces and eleven
platform/checker containers (81 total). All apps started before scoring.
Ten prepared teams and twenty issued device profiles do not establish ten
simultaneously active human teams or twenty active devices.

## Final game results

Final publication froze tick 29 at **00:16:07 IST**, about 14 seconds after the
scheduled end. Each round from tick 0 through 29 has 60 OK results: **30 × 60 =
1,800**, with no recorded DOWN, FAULTY, FLAG_NOT_FOUND or RECOVERING results.
All 60 final service cells are also OK. This is 100% successful recorded checker
results, rather than continuous monitoring of every request.

| Final Team01 result | Value |
|---|---:|
| Rank | 1 |
| Offense | +8 |
| Defense | 0 |
| SLA points | 569.209979 |
| Total score | 577.209979 |
| Recorded captures across the game | 4 |

All offense was credited to Team01; Teams02, 08, 09 and 10 each finished with
-1 defense. Four captures produced eight offense points; these use different
units. The native final export is retained privately.

Participant VPN connectivity, key-authenticated service status and an actual
protocol README transfer were verified. The organizer reported successful
attacks, and accepted submissions changed the real board. Team01's downloaded
TelemetryHub source matched the reviewed defensive patch; independently proving
the loaded process contents and repeating a live exploit-blocking test remain
separate acceptance work.

## Whole-host resources

The host has two vCPUs and about 7,916 MiB RAM. Host CPU 100% means combined CPU
capacity is busy. Used host RAM is total minus available memory.

| Measurement | Result |
|---|---:|
| Quiet preparation baseline: ten workspaces, no apps/platform | 0.59% mean interval CPU; 970.40 MiB mean RAM |
| Scored-hour CPU, time-weighted mean | **48.86%** |
| Highest sampled CPU interval | **95.93%** |
| CPU intervals at least 80% / at least 90% | 5.85 / 2.59 minutes |
| Scored-hour sampled mean host RAM | **3,634.73 MiB (3.55 GiB)** |
| Highest sampled host RAM | **5,103.27 MiB (4.98 GiB)**, at 23:20:18.875 IST |
| Lowest sampled available RAM | **2,812.76 MiB (2.75 GiB)** |
| Final pre-cleanup host disk free | 10.774 GiB |

Saved CPU percentages were checked against `/proc/stat` deltas; rounding error
is below 0.005 percentage points. CPU averages integrate intervals clipped to
the actual scoring window, excluding preparation. RAM means are means of
scored-window snapshots, rather than time-integrated measurements.

At the last pre-cleanup sample, Docker reported 1,728.63 MiB for applications,
150.78 MiB for workspaces and 494.35 MiB for platform/checkers. These exclude
other host/runtime accounting. This sample occurred four seconds after scoring
ended, before final export and cleanup; it is not post-cleanup container status.

![Scored-hour CPU, RAM and team filesystem usage](../infra/evidence/small-profile-resource-timeline-20261112.png)

## Disk allocation and observed use

Each service had a 2 MiB source image and a 4 MiB data image using the small
journaled format. Allocation includes filesystem structures and a 1 MiB journal
per image. Reported occupied files and usable free space therefore do not sum
to nominal image size.

| Across 60 service instances | Reserved images | First preparation use | First scored sample | Scored peak / final use |
|---|---:|---:|---:|---:|
| Editable source | 120 MiB | 1.602 MiB | 1.602 MiB | 1.602 MiB |
| Application data | 240 MiB | 0.820 MiB | 4.141 MiB | 8.676 MiB |

Data grew **7.855 MiB** from the first preparation sample, including **4.535 MiB**
between first and last scored-window samples. These filesystem readings exclude
the platform database, shared images, host logs and backups.

Individual samples cover all 60 source and 60 data stores:

- Largest source store: 35 KiB reported occupied. Smallest observed source free
  space: 673 KiB (0.657 MiB). At most 13/1,024 inodes were occupied.
- Largest data store: KVS-Net, 224 KiB (0.219 MiB) reported occupied. Smallest
  observed data free space: 2,475 KiB (2.417 MiB). At most 14/1,024 inodes were
  occupied. No sampled store reached byte or inode exhaustion.

Team reservation was **360 MiB**, with **576 MiB** for platform storage:
**936 MiB total (0.914 GiB)**. This is 600 MiB below the preceding 8+8 profile's
1,536 MiB total, a **39.1% reduction**. That run's mean CPU was 49.35% and sampled
RAM peak 4.90 GiB; this run measured 48.86% and 4.98 GiB. Activities differ, so
this does not establish a causal CPU/RAM benefit from smaller disks.

The 2+4 profile had headroom in this observed hour. Keep it for the next measured
test; aggregate averages alone do not justify another quota reduction.
Five-hour growth, participant edits/uploads and deliberate exhaustion/recovery
still need acceptance. Earlier pressure checks recorded temporary full-disk HTTP
failures with recovery; this run does not establish uninterrupted full-disk access.

## Automatic cleanup confirmed by saved receipts

The final report says `finished-disposable-rehearsal`, with an empty
`cleanup_errors` list. It confirms original inventory preservation, original
host-network restoration, private-key retirement and disposable-data deletion.
The discard receipt reports removal of **120 team filesystem images and two
platform images**, with other SilverHill data untouched. Required final scores
and the checker/capture summary survived cleanup and were collected successfully.

`sessions.json` retains its original row's `phase: running`; that saved metadata
is stale. The frozen board and cleanup/discard receipts establish completion.
The generic report's `participant_solve_tested` and `native_capacity_tested`
fields remain false: observed participant scoring is distinct from an automated
solve suite and final-event capacity certification.

The shared VM and independent public website were outside rehearsal shutdown.
This collection did not measure their current uptime or a post-cleanup RAM
baseline. Retired session keys should not be reused; later play needs fresh access.

## Next acceptance work

Measure checker deadlines, VPN/SSH and file-transfer concurrency, participant
traffic and submissions on intended hardware during the planned larger test.
CPU remains the main visible pressure: even ten teams produced intervals above
90%. Do not infer supported team count from mean CPU alone. Complete five-hour
growth, pressure/recovery and live defensive-patch acceptance before event release.

Raw reports and calculated analysis remain private under
`infra/private/session-report-20261111-24b01d82/`. Sanitized evidence is in
`infra/evidence/small-profile-final-report-20261112.json`.
