**Database probe completed:** see [the measured storage result](SCORING_DATABASE_SIZING_13_NOVEMBER.md).
A 4-GiB scratch filesystem held the synthetic 104-team five-hour record volume
and all 9.64 million opponent captures, with 2.938 GiB sampled occupied and clean
teardown. Candidate DB quota is 4 GiB; production's 8-GiB default remains until
live scoring/submission/full-load validation. Current measured host free disk is
11.5896 GiB. This does not accept CPU/RAM/VPN/venue capacity.

**13 November update:** use [the recalculated 75/104-team sizing review](VM_SIZING_14_NOVEMBER.md).
The current measured team quotas are 2+4 MiB, not the historical 64+128 MiB
arithmetic below. A 32-vCPU/128-GiB ARM64 VM is the recommended test candidate;
VPN concurrency and final capacity remain untested. A new 256-GiB disk is not
mandatory: include production platform preallocation and verify current free
space/performance before deciding on a modest existing-disk expansion.

# Event capacity and possible AWS/Azure split

Latest organiser correction: event **14 November, 12:00-17:00**, scaling proposed
for **13 November**, maximum **104 teams/234 people**, expected attendance about
50 teams. The older 110-team arithmetic below is historical. Use the current
[50/104-team sizing candidates](VM_SIZING_14_NOVEMBER.md); none is load-accepted yet.

Updated after the 10 November private two-service pass. The last supplied roster
was **104 registered teams / 233 people**, with planning for **110 teams**.
SecretBin and ArchiveRoom now pass the scoped private native integration; final
event planning remains **5-6 challenges**. A 64 GB upgrade was initially planned
and 128 GB was subsequently discussed; the final VM vCPU/RAM/disk configuration
has not been verified. Attendance and resource figures need a fresh confirmation.

## What we can conclude

The last native pilot reported 2 logical CPUs, 7916 MiB RAM and 9449226240 bytes
free on the root disk. Those measurements establish pilot capacity only. They
do not support approving a 110-team live deployment. Do not provision the full
roster on that machine now or rely on lower attendance.

The final six-service deployment is substantially larger than today's SecretBin
pilot. Do not approve 64 GB as sufficient without measuring the complete fleet. CPU, gVisor host overhead, database/checker load,
disk space/IOPS, participant actions and attack traffic must be measured. Ask the
owner for the final VM size/vCPU count and usable disk capacity before deciding
whether another host is needed. No provider change is authorized by this plan.

## Resource arithmetic, not measurements

Each team has one shared workspace and one container per challenge. Extra
teammates add VPN peers/SSH sessions, rather than separate challenge copies.

| Planning quantity for 110 teams | One challenge (pilot scope) | Five challenges | Six challenges (event target) |
| --- | ---: | ---: | ---: |
| Workspace containers | 110 | 110 | 110 |
| Application containers | 110 | 550 | 660 |
| Total workspace/application containers | 220 | 660 | 770 |
| Sum of 128 MiB workspace/application memory ceilings | 27.5 GiB | 82.5 GiB | 96.25 GiB |
| Default bounded source/data allocation (64 + 128 MiB per team/service) | 20.625 GiB | 103.125 GiB | 123.75 GiB |

These memory ceilings are not reservations or predicted usage. They exclude
gVisor host processes, host services and the game stack. Challenge-specific
limits can differ. Disk figures exclude OS, original preserved workloads,
images, logs, database, backups and the enforced host reserve. Even minimum
64+64 MiB volumes for one challenge need 13.75 GiB, above the measured 8.80 GiB
free before any reserve. Therefore a disk increase/appropriate separate disk
needs confirmation; a RAM upgrade alone does not resolve storage. A 128 GiB disk would fail the
six-service default allocation once the required reserve is included, even
without OS/images. Confirm usable capacity rather than only the disk label.

## Possible split, not deployed

| Azure | AWS |
| --- | --- |
| Team workspace and challenge containers | Game controller and flag submission |
| Participant SSH broker | Checkers |
| Participant WireGuard gateway | Scoreboard/web and database |

Participants reach Azure directly for SSH and challenge traffic; do not send
interactive sessions through the earlier Sydney AWS host. Team-to-team service
traffic remains on Azure. This is placement of different components, rather
than balancing requests between two copies of one team's application.

AWS checkers and controller need a separate authenticated, encrypted link to
the permitted Azure endpoints. Keep management/database ports private, retain
per-team submission identity, restrict checker access and test route isolation,
MTU, latency and link failure/recovery. Existing single-host Compose generation
does not make this cross-cloud topology deployed or accepted automatically.
The split can move game/checker load away from Azure, but does not split its
application CPU/RAM/disk load. If that remains too high, moving a defined subset
of team environments to another approved host can divide the actual challenge
load. That requires native images for each architecture, explicit team placement,
private inter-host routing, correct submission identity and measured isolation/
recovery. It is not implemented by putting a load balancer in front of the apps.
Whether either split is worth its additional complexity depends on measurements.

Inter-cloud traffic can incur outbound data-transfer charges; check the actual
accounts' allowances, regions and budget before enabling it. See
[AWS EC2 data-transfer pricing](https://aws.amazon.com/ec2/pricing/on-demand/)
and [Azure bandwidth pricing](https://azure.microsoft.com/en-us/pricing/details/bandwidth/).
No remaining-credit balance or final cost has been verified here.

## Release gates

On 8 November, the native two-team SecretBin game-wiring pilot passed actual
engine/checker, diagnostic capture/leaderboard, flag-ID publication and defensive
patch/history checks with complete cleanup. Four application snapshots were
38.05-40.57 MiB under a 128 MiB limit, with 41-42 PID slots. These are snapshots,
not memory/CPU peaks or throughput measurements; do not extrapolate them into
approval for 110 teams and six different challenges. [Native evidence](../infra/evidence/azure-arm-game-wiring-20261108-2.json).

Local tooling supports team IDs 1..250 and up to six services within the existing
IPv4 team-octet and three-digit account layout. The upper bound is input headroom, not approval for
250 live teams. At most 1500 declared endpoints and 3000 source/data volumes
are representable; the separate explicit allocation budget and absolute 160 GiB
per-host allocation ceiling are unchanged. A larger plan requires reviewed host
placement or explicit capacity work; there is no automatic budget increase. Preserve old frozen two-team archives and installed pilot state.

Before event release: confirm final resources and roster; verify native common
SSH and private network; complete real flag/checker/submission/leaderboard/patch
rehearsal; load test all 110 teams, actual peer/session concurrency and control
actions on the intended final hardware; confirm tick completion, responsive SSH,
bounded disk/logs, failure recovery and spend. Keep measured failures explicit.
Do not weaken isolation, silently truncate the roster or substitute synthetic
passes when resources or connectivity are unavailable.

The authoritative progress record is [checked_test.md](../checked_test.md).

## Participant connection option raised 8 November

Giving only the leader an SSH shell reduces interactive session and command load;
it does not remove the team's challenge containers or checker work. Teammates can
review a source package locally and return patches for the leader to deploy.
Members who directly test game endpoints still need their own VPN profiles.

An alternative is VPN access per device with one or two simultaneous SSH shells
per team. This is a proposed operating policy, not an implemented aggregate team
limit: SSH MaxSessions is per connection. Native two-team SFTP/modern-SCP
acceptance has now passed with a separately opt-in transfer gate; the old
common-SSH pilot remains frozen. The new two-transfer limit is separate from
shell sessions. Combined admission and measured host/guest transfer overhead
remain open; source-transfer success does not establish fleet capacity.


## Latest integration evidence

The organiser final revision5 report passes the private two-team/two-service
native rehearsal, real checker/history checks, scoped source resets and cleanup.
It reused the prior 768 MiB test store with 0 MiB additional disk allocation.
This is functional integration evidence, not an updated resource measurement,
full-roster load result, current running deployment or event capacity approval.
[Final pass](../infra/evidence/native-multi-service-pass-20261110.json).
