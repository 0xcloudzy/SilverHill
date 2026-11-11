# Review disk quotas before final sizing

## Current integration checkpoint — new 2+4 profile

The new version 2 format is integrated in storage planning/provisioning, runtime
verification and fresh rehearsal packaging. Version 1 stores remain unchanged
and readable. Actual block geometry, inode count and the 1 MiB journal are
verified; formatter success with a missing journal is refused. The formatter's
automatic small-journal sizing is checked explicitly because e2fsprogs rejects
`-J size=1` on a 2 MiB image even though its default creates that exact journal.

Production-code local mounting/reattachment and refusal checks passed. The
organizer then supplied native `ready-for-participants` for the fresh ten-team
2+4 package: 360 MiB team storage, scoring stopped. The session retains metrics
per individual filesystem as well as totals. The completed native ten-team hour
now has 1,800/1,800 OK checker results, frozen scores and successful cleanup.
Minimum sampled free space was 0.657 MiB per source and 2.417 MiB per data store;
no sampled byte/inode exhaustion occurred. Five-hour growth, participant write
pressure and final-roster capacity remain open. See
[the final report](SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md).

## 11 November: combined 2 MiB source + 4 MiB data candidate

The organizer also requested reducing data storage after the native one-hour
run occupied only 9.527 MiB across 60 data stores. That aggregate is an average
of about 0.159 MiB per instance; it does not establish the busiest instance's
peak. Follow-up local bounded-filesystem trials measured each service separately.

All six frozen services completed 180 accelerated legitimate checker rounds on
4 MiB data filesystems (1024-byte blocks, 1024 inodes and a retained 1 MiB ext4
journal). Each round placed a synthetic 39-byte marker, ran the real ordinary
functionality check and retrieved up to six rounds of historical markers.
The largest sampled filesystem occupation was 360448 bytes (0.344 MiB, KVS-Net).
Each filesystem initially provided 2716672 usable bytes (2.591 MiB). Database
integrity, bounded full-disk refusal, subsequent writes, remount/restart and
old/current history recovery passed. These are six independent local workloads,
not a simultaneous native event or an elapsed-time soak.

Known negative result: when deliberately filled to zero free space, SecretBin
history retrieval returned FLAG_NOT_FOUND and ArchiveRoom returned DOWN. Both
recovered writes and existing history after space was freed and restart/remount.
Do not describe the trial as uninterrupted availability while full. Earlier
test-helper cleanup failures and the original failed full-disk-read assertion
remain recorded; cleanup was verified, the helper connection was closed explicitly,
and only the affected HTTP cases were repeated. No trial mounts/listeners remain.

The proposed next profile is **2 MiB source + 4 MiB data** per service, with the
smaller block format explicit in both roles. For ten teams/six services: 120 MiB
source + 240 MiB data + unchanged 576 MiB platform = **936 MiB (0.914 GiB)**,
down from 1536 MiB. Team source/data reservation falls 62.5%; total falls 39.1%.
This offers substantially more data headroom than a 2 MiB data filesystem for
participant-generated writes. The current integrated/native-observed profile
remains 8+8 MiB until the explicit versioned format, builder/identity/runtime
integration and focused native acceptance are completed. No existing filesystem
or cloud allocation changed. Five-hour/participant-pressure acceptance is open.

Evidence: `infra/evidence/smaller-data-profile-local-20261111.json`; raw private
results are in its six per-service evidence paths. This combined candidate
supersedes the earlier source-only proposal below, whose data allowance stayed
at 8 MiB pending these measurements.

## 11 November: smaller source-only candidate measured locally

After the completed 8+8 MiB native run, the organizer requested another source
allocation review. Local disposable-image probes with the exact current 4096-byte
block formatting options show that 4–7 MiB filesystems silently omit the journal,
despite a successful formatter exit. The current 8 MiB profile uses a 4 MiB
journal. Simply lowering the size validator would therefore change the promised
filesystem properties.

Using an explicit 1024-byte block profile preserves a 1 MiB journal on both
2 MiB and 4 MiB source filesystems. Twelve mounted local cases passed: both sizes
with each of the six frozen latest-rehearsal release folders, UID1000 backup/edit/
atomic replacement, deliberate full-disk refusal and recovery, source restoration,
read-only filesystem checking and remount/hash retention. All temporary mounts
were removed. On 2 MiB stores, 656384–670720 bytes remained free after source;
4 MiB stores left 2695168–2709504 bytes. Future protocol README additions and
participant-added files must be included in final packaging/headroom validation.

This makes **2 MiB source + unchanged 8 MiB data** a measured local candidate,
with 4 MiB source available if larger releases or editing headroom require it.
For ten teams/six services, source reservation would fall from 480 to 120 MiB;
team plus unchanged 576 MiB platform storage would become 1176 MiB, about
1.148 GiB. At 104 teams/six services, the source-only saving would be 3744 MiB
(3.656 GiB). These are planning calculations, not applied allocations.

The integrated/native-observed profile remains 8+8 MiB. No production profile,
frozen delivery, Azure storage or old filesystem was changed. Adoption requires
an explicit versioned per-role filesystem format and coordinated builder/identity/
runtime checks, followed by focused native transfer/restart/reset acceptance.
Do not silently reformat old stores or alter the data-volume journal profile.
Private raw evidence: `infra/private/source-sizing-2-4-20261111.json`.

## 11 November measured smaller profile

New event inputs and the prepared friends version 5 use **8 MiB source + 8 MiB
data**, 1024 inodes per filesystem, with ext4 journaling retained. The local Linux
trial left 3596288 bytes (about 3.43 MiB) usable in each filesystem and passed writes
as UID 1000, 180 synthetic historical records, disk-full write refusal and recovery,
source reset with retained data, inode exhaustion/recovery and remount retention.
The real one-hour run used the earlier 16+32 profile; its team data peak was 7.926
MiB across all 60 stores, and the earlier per-service 180-placement measurements
were below 0.33 MiB. These are useful bounds for this candidate, not a substitute
for native final-workload/participant pressure and five-hour acceptance.

Fresh reserved team storage for six services:

| Teams | Source/data total |
|---|---:|
| 10 | 960 MiB = 0.9375 GiB |
| 50 | 4800 MiB = 4.6875 GiB |
| 104 | 9984 MiB = 9.75 GiB |

The prepared ten-team friends run adds 576 MiB shared platform storage, totaling
1.5 GiB. OS, shared images, platform/database growth, logs, backups and reserve
still need their separate budget. Older stores are never resized/reformatted;
frozen packages remain unchanged. The8+ 8 profile is the smallest validated one
so far; allocations below that have not been accepted. Native combined use of
the new profile remains open. The earlier 64+128 implementation notes below are
historical defaults, no longer the new event input builder's arithmetic.

Organizer questioned the provisional 128 MiB per-service data allowance on
10 November. It is not measured five-hour usage. Do not present the 256 GiB
planning disk as an established requirement or buy capacity solely from defaults.

## Current implementation

Each team/service gets a64 MiB source filesystem and128 MiB data filesystem.
storage.py uses posix_fallocate and rejects sparse images, so this192 MiB is
physically reserved upfront. The common workspace mounts the same source volumes;
it does not duplicate those source disks. Docker image layers are shared.

-50 teams x6 services x192 MiB =56.25 GiB team storage.
-104 teams x6 services x192 MiB =117 GiB team storage.

OS/images, scoring database, logs, operational backups and reserve are extra.
The separate128 MiB RAM cap is a ceiling, not an upfront memory reservation.

Current SecretBin and ArchiveRoom server source files are17101 and16895 bytes.
This does not include every possible dependency/asset of future challenges.
Their checked-in profiles still lack five-hour data/WAL growth measurements.
Neither source size nor a few clean checker rounds establishes the data quota.

## Next sizing work

- [ ] Measure actual source sizes, filesystem metadata and five-hour checker plus
  representative participant writes, including SQLite journals/WAL and uploads.
- [ ] Propose source/data bounds per challenge with explicit safety margin and
  application upload/record limits. Explain what consumes each allowance.
- [ ] Review the current64 MiB minimum and independent ext4 filesystem overhead
  before implementing smaller stores. No silent sparse-storage substitution.
- [ ] Parameterize event_prepare.py's fixed192 MiB/team/service arithmetic only
  alongside validated storage plans and explicit total budgets.
- [ ] Test initialization, inode/byte exhaustion, historical flags, patch/reset,
  persistence, recovery and protection of other teams under the smaller bounds.
- [ ] Recalculate final disk capacity from accepted measured quotas, shared
  images/platform needs and reserve; obtain owner approval before host changes.

No frozen pilot store is reformatted/resized and no live quota or VM allocation
is changed by this review. Keep the bounded storage safety checks while reducing
unnecessary reservation; do not merely replace a planning number with a guess.
