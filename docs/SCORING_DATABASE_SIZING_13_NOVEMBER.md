# Native scoring database storage probe — 13 November 2026

**Result:** all 9,640,800 synthetic captures and a five-hour-equivalent record
set fitted inside a 4-GiB scratch filesystem. Sampled filesystem use peaked at
**2.938 GiB**, with **0.905 GiB usable free** remaining. This supports **4 GiB as
the next database allocation candidate**. Full live scoring/submission/duplicate
traffic and event-length operation have not been accepted by this probe.
Production code still reserves 8 GiB; no event storage quota was changed.

## What ran

The organizer started `run_db_sizing_probe.py` through their password-authenticated
terminal. It used the existing pinned ARM64 PostgreSQL 17.11 image on
`hack0n2025-vm`, in one isolated container with no network/public ports, a
0.75-vCPU ceiling and 512-MiB memory limit. The test finished in 434.53 seconds
(about 7 minutes 15 seconds), from 12:12:59.839 to 12:20:14.371 IST.
It did not start a game, contact challenge endpoints or submit real flags.

The fixture manually reproduces the pinned scoring tables' column types and
indexes, including foreign-key indexes and the duplicate composite capture
index. Minimal registration/service tables stand in for complete auth/config
tables. This is a storage fixture, not a migrated/full running FAUST deployment.
It loads:

- 104 teams, six services and 150 rounds (five hours at 120 seconds per round).
- 93,600 checker tasks, flag metadata records, status results and state records
  each. Flag identifiers use 200 characters; synthetic state text is about
  500 bytes per record. Current scoreboard rows are also included.
- Captures for successively more opponents per flag, up to all 103 opponents:
  **93,600 × 103 = 9,640,800 unique capture records**.

Rows were inserted in large SQL batches with the indexes and foreign keys
present. This is accelerated record-volume testing, not a five-hour soak or a
measurement of real TCP-submission throughput, live-score query temporary space,
random insertion order, duplicate/invalid-submit churn, autovacuum behavior or
participant concurrency. The theoretical maximum assumes one flag store per
service and every opponent capturing every flag before expiration.

## Measurements

| Accepted captures | Database including indexes | WAL | Entire PostgreSQL data directory |
|---:|---:|---:|---:|
| 0, base records loaded | 136.80 MiB | 240 MiB | 399.05 MiB |
| 93,600 | 152.67 MiB | 288 MiB | 462.92 MiB |
| 936,000 | 305.79 MiB | 736 MiB | 1,064.06 MiB |
| 4,680,000 | 1,026.26 MiB | 1,024 MiB | 2,072.93 MiB |
| 9,640,800 | 1,942.05 MiB | 1,024 MiB | 2,988.72 MiB |

The sampled filesystem peak was **3,008.61 MiB (2.938 GiB)**, slightly above the
checkpoint directory readings. Minimum usable free space was **927.11 MiB**.
Nominal image capacity includes filesystem structures, so usable free is not
simply four GiB minus occupied files.

The capture table and its indexes occupied 1,805.26 MiB at the end. Its indexes
alone occupied approximately 1,251.26 MiB. Thus row counts and small flag strings
do not directly predict total database disk usage.

The probe retained `min_wal_size=80MB` and `max_wal_size=1GB`. It used
`shared_buffers=64MB`, `work_mem=8MB`, `maintenance_work_mem=64MB` and
`max_connections=20`. The WAL setting is not a hard filesystem limit
([PostgreSQL WAL documentation](https://www.postgresql.org/docs/17/wal-configuration.html)). A final
checkpoint succeeded. Sampled PostgreSQL container memory peaked at **320.5 MiB**,
with no OOM kill. This memory figure does not certify production RAM under
concurrent submissions, score calculations or the full challenge fleet.

![Database and WAL growth](../infra/evidence/database-sizing-20261113.png)

## Host and cleanup

| Host measurement | Before | After cleanup |
|---|---:|---:|
| Total RAM | 7,916.03 MiB | 7,916.03 MiB |
| Available RAM | 7,151.91 MiB | **7,167.12 MiB (7.00 GiB)** |
| Used RAM, total minus available | 764.12 MiB | 748.91 MiB |
| Root filesystem free | 11.58994 GiB | **11.58962 GiB** |

The independent cleanup receipt reports removal of only the scratch container
and its 4-GiB filesystem image, no errors, and retained reports. Original
container inventory was preserved. This does not establish public-site uptime
or a general host restore/reboot test.

The organizer's root breakdown showed about 5.8 GiB in Docker storage, 2.7 GiB
under `/usr`, 2.4 GiB under `/home`, and 526 MiB under `/opt`. The probe's read-only
breakdown additionally found **2.6 GiB of retained team storage**, **1.2 GiB of
retained platform storage**, and **952 MiB of logs**. These are separate from
the just-deleted rehearsal/probe data. Docker's image summary reported 951.8 MB,
which does not reconcile with the 5.8-GiB physical directory total. No orphaned
or safely deletable classification has been established; no prune or retained
data/log deletion was performed.

## Revised planning figures

If the full-load validation accepts a **4-GiB database** and retains the current
256-MiB static allocation, with six 2+4-MiB services per team:

| Fresh single fleet | 75 teams | 104 teams |
|---|---:|---:|
| Team filesystem reservation | 2.637 GiB | 3.656 GiB |
| Candidate database + static reservation | 4.250 GiB | 4.250 GiB |
| Total new preallocation | **6.887 GiB** | **7.906 GiB** |
| Remaining host free, based on measured 11.58962 GiB | **4.703 GiB** | **3.683 GiB** |

That fits the existing backing-disk guard for the roughly 29-GiB filesystem,
but is below the earlier proposed 5-GiB operational buffer, especially at 104
teams. It assumes one fresh fleet and no extra retained copies, image builds,
large logs or local backups. Do not provision an event on arithmetic alone.
Review retained trial data separately before considering reclamation; none was
removed here. A modest existing-disk expansion remains a headroom option, while
a new 256-GiB disk is not justified by this storage fixture.

Keep the 32-vCPU/128-GiB full-host test recommendation separate: reducing the
database's disk reservation does not reduce application/checker CPU or RAM.
Validate the 4-GiB candidate with the real controller/scoring queries, concurrent
submissions and five-hour behavior before freezing the production quota. Keep
the present 8-GiB default identified as provisional until explicitly replaced.

Raw measurements: `infra/private/database-sizing-20261113-3045d5b2cccc/`.
Sanitized evidence: `infra/evidence/database-sizing-20261113.json`.
The fixture and worker/client source hashes are recorded for reproducibility;
no passwords, real flags or participant credentials appear in the evidence.
