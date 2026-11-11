# Review disk quotas before final sizing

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
