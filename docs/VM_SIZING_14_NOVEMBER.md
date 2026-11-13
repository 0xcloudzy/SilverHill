# VM sizing for 14 November — measured review on 13 November 2026

**Database probe update:** the native synthetic 104-team record-volume test
completed with 9,640,800 captures, 2.938 GiB sampled filesystem peak, 320.5 MiB
sampled PostgreSQL RAM and successful scratch cleanup. **4 GiB is the next DB
storage candidate**, pending real scoring/submission/full-load validation; the
production builder still reserves 8 GiB. Measured post-cleanup disk free is
11.5896 GiB. With a 4-GiB DB and 256-MiB static allocation, fresh fleet totals
are 6.887/7.906 GiB for 75/104 teams, leaving 4.703/3.683 GiB. The older 16/17-GiB
free-space budget below assumes the unchanged 8-GiB default and is not a measured
minimum. See [the database probe report](SCORING_DATABASE_SIZING_13_NOVEMBER.md).
The full-host CPU/RAM recommendation remains unchanged.

Recommendation to ask the VM owner: **32 ARM64 vCPUs / 128 GiB RAM**, with
`Standard_D32ps_v6` as an example subject to compatibility, availability, quota
and price. Test both **75 teams / 150 active VPN devices** and **104 teams / 150
active VPN devices**. If all registered participants may connect, add a
234-device stress case. This is a starting machine for validation, not an
accepted capacity or an authorized cloud change.

The 150-person estimate does not mean 150 copies of each service. Each team has
six applications and one common workspace. Extra laptops add VPN peers and
SSH/transfer/request load. Six final services with the same measured profiles
are assumed; different/heavier challenges invalidate these figures.

## Evidence

Three completed one-hour rehearsals ran on two vCPUs and about 7,916 MiB RAM:

| Run | Applications observed | Mean host CPU | Sampled host RAM peak |
|---|---:|---:|---:|
| Original 16+32 MiB profile | 55 for much of the hour | 48.63% | 4.07 GiB |
| 8+8 MiB recheck | 60 after scoring startup | 49.35% | 4.90 GiB |
| Latest 2+4 MiB profile | 60 throughout scoring | 48.86% | 4.98 GiB |

The latest run averaged 3.55 GiB RAM, with 0.948 GiB quiet baseline. It had
30 rounds × 60 OK checks and successful cleanup. CPU was time-weighted over the
actual scored hour, with a highest interval of 95.93%. That near-saturated
measurement cannot establish unserved CPU demand or a worst-case traffic bound.

Sources: [completed report](SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md),
[previous recheck](RECHECK_RESOURCE_REPORT_11_NOVEMBER.md), and
[calculation inputs/results](../infra/evidence/capacity-calculation-20261113.json).
Older synthetic one-service checks are not substituted for a full six-service
human/concurrency test.

## Calculations: estimates rather than load-test results

| Quantity | 75 teams | 104 teams |
|---|---:|---:|
| Applications | 450 | 624 |
| Common workspaces | 75 | 104 |
| Platform/checker containers | 11 | 11 |
| Total containers | 536 | 739 |
| Team source/data filesystems | 900 | 1,248 |
| Rough mean CPU, core-equivalents | 7.33 | 10.16 |
| Rough interval-peak CPU, core-equivalents | 14.39 | 19.95 |
| Rough mean host RAM | 20.46 GiB | 28.01 GiB |
| Peak RAM model sensitivity, not a bound | 31.22–37.38 GiB | 42.92–51.83 GiB |
| Sum of existing 128-MiB team-container ceilings | 65.625 GiB | 91 GiB |
| Team source/data image reservation | 2.637 GiB | 3.656 GiB |

CPU model: `2 × measured_CPU_fraction × teams/10`. On 16 vCPUs this projects
45.8% mean / 89.9% peak for 75 teams and 63.5% / 124.7% for 104. On 32 vCPUs
it projects 22.9% / 45.0% and 31.8% / 62.4%. These percentages exclude additional
traffic beyond the rehearsal activity and assume equal per-vCPU performance.
They are not a throughput guarantee; contention, throttling, checker deadlines,
scoring/DB growth and active human traffic can invalidate linear scaling.

RAM mean model: `baseline + (observed_mean - baseline) × teams/10`.
The lower peak estimate uses the same fixed-baseline model; the higher estimate
scales all observed peak RAM. Neither is a guaranteed upper bound. Container
ceilings are permitted maxima, not reservations or measured consumption; they
exclude platform and additional host/runtime accounting.

For 75 teams, 16 vCPU / 64 GiB is a lower-cost test candidate only. The projected
CPU burst leaves little room for active participants and its RAM is below the
sum of team ceilings. For 104 teams, do not select it as the deployment target
from these data. The 32/128 candidate provides room to test both scenarios.
Existing application/workspace and per-checker CPU/RAM limits do not increase
with VM size. Review actual frozen limits and checker deadlines during tests;
do not raise them blindly or silently substitute new policy.

## Disk: old 256-GiB assumption is superseded

At 2 MiB source + 4 MiB data, six services reserve **36 MiB per team**.
Team storage is no longer the old 64+128 MiB planning allocation. However,
production `event_stack.py` still preallocates **8 GiB database + 256 MiB static**.
The completed rehearsal used only 512+64 MiB; that smaller platform reservation
has not been accepted for a five-hour, 75/104-team event.

| Fresh single event fleet | 75 teams | 104 teams |
|---|---:|---:|
| Team image reservation | 2.637 GiB | 3.656 GiB |
| Current production platform reservation | 8.250 GiB | 8.250 GiB |
| Total new allocation | 10.887 GiB | 11.906 GiB |
| Free space needed before allocation, including a proposed 5-GiB operational reserve | 15.887 GiB | 16.906 GiB |

The code also enforces a minimum reserve of max(2 GiB, 10% of the backing
filesystem). The 5-GiB planning reserve above is an operational proposal, not a
change to that guard. More room is needed if retaining simultaneous test fleets,
new image builds or large backups. A later native probe measured a five-hour-
equivalent synthetic record volume, not five hours of live database operation.

The 13 November probe measured **11.5896 GiB free after scratch cleanup**.
With the unchanged 8-GiB production DB default, the table above still exceeds
current space once the reserve is included. With the **4-GiB DB candidate**,
new allocation becomes 6.887/7.906 GiB for 75/104 teams, leaving 4.703/3.683 GiB.
That fits the backing-disk guard but falls below the proposed 5-GiB operational
buffer and has not been accepted under live scoring/submission load. See the
[database sizing report](SCORING_DATABASE_SIZING_13_NOVEMBER.md).

Do not request a new 256-GiB disk by default. Confirm current disk type and
performance limits. A modest existing managed OS-disk expansion to 64 GiB,
followed by Linux partition/filesystem expansion, remains a headroom option.
Review the candidate quota against real load before choosing the final disk
budget. VM CPU/RAM resizing does not enlarge managed disks or remove their IOPS
limits. A new disk/tier change is conditional on capacity or I/O evidence.

## VPN and venue network

The sampler saved whole-host CPU/RAM and Docker counters; it did not save
WireGuard interface/per-peer byte deltas, packet rate, RTT/loss, handshake
concurrency, or attributable WireGuard CPU/RAM. Real participant access worked,
but neither 150 nor 234 concurrently active devices was tested. It is not
possible to derive a measured per-peer RAM cost or VPN Mbps figure from these
reports. Docker NetIO also includes internal checker traffic and is not VPN load.

Profiles route the event subnet rather than all laptop Internet traffic; retain
this split routing. Each concurrently active device needs its own VPN profile.
An idle peer and an attacking device have very different traffic/CPU costs.

For illustration only, 150 users each averaging 0.5 / 1 / 5 Mbps would require
75 / 150 / 750 Mbps aggregate in the chosen direction. Sustained for five hours,
that is about 168.75 / 337.5 / 1,687.5 decimal GB in that direction, before tunnel
overhead. These are traffic assumptions, not measurements or an expected bill.
Check outbound allowance/cost with the owner. Venue Wi-Fi, its Internet uplink,
UDP policy, latency and packet rate need testing too. Advertised VM NIC speed
is not measured VPN throughput.

## What to ask the owner and how to resize

- Current/target SKU, ARM64 compatibility, region/zone availability, both regional
  and VM-family vCPU quota, actual hourly price/budget and rollback SKU.
- Resize the existing VM to the compatible 32/128 candidate today, 13 November,
  allowing time for validation. Preserve managed disks, runtime/config and NSGs.
- Confirm the public IP is static and preserve the existing endpoint. Keep VPN
  UDP 51820 reachable from the venue's egress addresses; keep internal game/SSH
  ports private. Confirm campus Wi-Fi allows the traffic.
- Report managed disk type, capacity, IOPS/throughput limits and current Linux
  free space. Approve a 64-GiB OS disk expansion only if needed; take a recoverable
  backup/snapshot first and expand the guest filesystem afterward.
- Agree the downtime window, test/event availability and when to scale down
  after results/backup, without deleting retained event data or the public site.

Azure Portal: Virtual machines → existing VM → Availability + scale → Size →
compatible target → Resize. It restarts the VM; some changes require deallocation.
Deallocation can release a dynamic public IP. Quota permission does not guarantee
regional capacity. Verify guest vCPU/RAM and actual VM power/size after completion;
a failed resize can leave the requested size displayed without actual allocation.
No cloud changes were made for this analysis.

## Validation after owner-approved resize

1. Verify actual CPU/RAM/architecture, mounted filesystems/free space, Docker and
   both sandbox runtimes, access isolation, static endpoint and public website.
2. Start fresh bounded stages: 25 → 50 → 75 → 104 teams with all six services.
   Clean up disposable stages or budget retained copies explicitly. Check loop
   mounts, container startup time and the full expected service count.
3. Exercise 150 concurrent active VPN devices, SSH/SFTP, legitimate service
   traffic, submissions and source edit/restart flows; add 234 peers if attendance
   can reach the registration ceiling. Multiple synthetic clients on one host
   do not establish venue Wi-Fi or real-device success.
4. Record whole-host CPU/RAM, per-container limits/OOM/throttling, WireGuard RX/TX,
   packet rate/loss/reconnects and latency; score/checker timing and DB/filesystem
   byte/inode growth; disk latency/IOPS/queue pressure and final-score completion.
5. Run the intended five-hour window/soak with representative traffic and recovery.
   Compare results with deadlines and responsiveness; report any shorter test
   honestly. A successful boot or a few idle peers does not accept event capacity.

Official references checked 13 November 2026:
- [Azure Dpsv6 sizes](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/dpsv6-series)
- [Resize a VM](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/resize-vm?tabs=portal)
- [Regional/family quota and capacity](https://learn.microsoft.com/en-us/azure/virtual-machines/quotas)
- [Expand Linux disks](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/expand-disks)
- [VM and disk performance limits](https://learn.microsoft.com/en-us/azure/virtual-machines/disks-performance)
