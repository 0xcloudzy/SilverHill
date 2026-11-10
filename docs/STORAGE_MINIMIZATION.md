# Review disk quotas before final sizing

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
