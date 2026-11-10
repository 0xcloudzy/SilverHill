# VM sizing for the 14 November event

Organiser correction: event is 14 November, 12:00-17:00 local time. Final host
scaling is proposed for 13 November. Maximum registration is 104 teams/234
people; expected attendance is about 50 teams. Five/six challenges are proposed,
but only two currently have private native combined acceptance.

## Planning candidates, not measured requirements

Assume lightweight services, one application per team/challenge and one shared
workspace per team. Platform services run on the same host. Future challenges
must supply measured profiles; a heavier service can invalidate these candidates.

| Teams | Starting point to test | More headroom if measured necessary/owner approves | Persistent event data SSD |
|---|---|---|---|
| 50 | 16 vCPUs / 64 GiB RAM | 32 vCPUs / 128 GiB | 256 GiB |
| 104 | 32 vCPUs / 128 GiB RAM | 48 vCPUs / 192 GiB | 256 GiB |

The larger options are not mandatory purchases. Test the starting point before
claiming it fits or paying for more capacity. CPU/RAM are sizing judgments, not
measurements. No VM size is accepted for the full fleet yet.

Use ARM64 and the accepted Ubuntu/runtime stack. Azure Dpsv6 examples are
D16ps_v6 (16/64), D32ps_v6 (32/128), D48ps_v6 (48/192). Exact resize compatibility,
regional availability, quota and cost require owner confirmation. This does not
authorize a resize or new disk.

## Arithmetic with current provisional quotas

Disk minimisation is open: [review and measurements](STORAGE_MINIMIZATION.md).
The256-GiB candidate below reflects current generic quotas, not measured workload
requirements. Recalculate after accepting smaller per-challenge quotas; do not
treat it as a mandatory purchase. Current team disks are preallocated upfront.

| Teams | Challenges | Apps + workspaces | Source/data allocation | Sum of 128-MiB team-container limits |
|---|---|---:|---:|---:|
| 50 | 5 | 300 | 46.875 GiB | 37.5 GiB |
| 50 | 6 | 350 | 56.25 GiB | 43.75 GiB |
| 104 | 5 | 624 | 97.5 GiB | 78 GiB |
| 104 | 6 | 728 | 117 GiB | 91 GiB |

Disk assumes 64 MiB source + 128 MiB data per team/challenge. Memory limits are
ceilings, not reservations or predictions. Host/runtime processes, OS and game/
database/checker services need additional capacity. Platform/image/log/backup
storage and free-space reserve are excluded from disk arithmetic. Merely
upgrading RAM does not establish CPU or disk-I/O capacity.

Use a persistent SSD event data disk, separate from adequate OS/image storage;
do not use temporary/scratch storage for flags, team data or scoring DB. A 256-GiB
data disk is a capacity candidate for both cases at current quotas. Measure
sustained IOPS/latency under concurrent SQLite and scoring writes; disk capacity
alone does not establish performance. Keep backups off the same failure domain.
The existing 160-GiB per-host team-storage allocation guard remains in place;
117 GiB is below it. Extra disk capacity does not automatically raise quotas.

## Checks before the 13th

- Confirm exact SKU, architecture, vCPU quota, target-size availability, persistent
  disk layout/performance, agreed cost and owner contact. Confirm resize downtime.
- Obtain all final challenge images/checkers/profiles; freeze the actual roster
  and participant device/session counts. Issue separate VPN profiles per device.
- Prepare event deployment, fixed scoring window, credentials, limits, monitoring,
  backup/restore and shutdown operations. The short-lived rehearsal is not the
  production launcher.

## Acceptance on the 13th

Resize early enough to test and recover. Verify disks, runtime, mounts, network
guards and access after the restart. Increase load in stages to 50 teams and, if
104 teams may be admitted, to 104 with all final challenges and realistic peers,
SSH/SFTP, checker/submission and service-control concurrency. Run the five-hour
soak, pressure/recovery and actual participant game rehearsal before freezing.
Check memory/CPU/disk reserves, responsive typing, completed rounds and no OOM or
restart loops. If a gate fails, explicitly agree a tested smaller scope or scale
and retest; expected low attendance is not an admission cap.

Resize may restart the VM and may require deallocation or unavailable capacity.
Keep a rollback plan; do not leave availability/quota discovery until game start.
No cloud access or host changes were performed to write this document.

Sources:
- https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/dpsv6-series
- https://learn.microsoft.com/en-us/azure/virtual-machines/resize-vm
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types
