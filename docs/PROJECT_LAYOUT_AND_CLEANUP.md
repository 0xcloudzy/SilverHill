# Project files and cleanup

**Current status - 10 November:** local historical packages and eleven superseded
VM uploads have been archived without deletion. Current code, setup, reports,
images and team storage remain in place. The mover's final Docker comparison
warning is preserved; separate read-only verification confirmed the original
stopped containers and images. See the completed server checkpoint below.

## Where current work belongs

| Location | Purpose | Cleanup rule |
| --- | --- | --- |
| Canonical Git checkout | Reviewed source, tests, guides and redacted evidence | Use Git history for source changes; never discard edits as artifact cleanup. |
| Operational workspace | Private author material, local builds and delivery staging | Keep separate from the public repository. |
| `infra/private/` | Private packages, expanded payloads, builders and raw reports | Use its private current-artifact index; retain dependencies of current builders. |
| `infra/private/_archive/` | Reviewed superseded delivery packages and historical tools | Reversible archive with original paths and file checksums. Do not publish. |
| `infra/evidence/` | Sanitized historical results, including failed attempts | Preserve failures and their scope; a newer pass does not replace a failed report. |
| VM `~/silverhill/artifacts/` | Uploaded delivery packages and temporary pickup archives | Inventory and check references before archiving exact names. |
| VM `~/silverhill/setup/` | Extracted test code | May be used by current launchers; review dependencies before moving. |
| VM `/opt/silverhill-pilots/` | Installed pilot code, tools and private reports | Preserve during staging cleanup. Current runs reuse an older rehearsal's pinned Compose tool. |
| VM `/var/lib/silverhill-storage/` | Bounded source/data filesystems and identity state | Preserve mounts, backing files, volume identities and journals. |

The operational workspace is not the Git checkout. Multiple frozen packages can
exist alongside current source without being uncommitted source changes. A
package records the exact code that ran in a particular attempt.

## Safe archive procedure

1. Inventory exact paths and check current builders, launchers and container mounts.
2. Exclude active packages, dependencies, current source edits, storage, credentials
   still in use, system configuration and shared workloads.
3. Record original and destination paths, file sizes and SHA-256 checksums before
   moving anything. Reject links, unexpected paths and existing destinations.
4. Move only the reviewed entries into a dated private archive. Verify every
   checksum afterward and confirm protected dependencies are unchanged.
5. Retain the manifest for restoration. Archived historical tools must be reviewed
   before execution; they can contain old paths or update outdated records.

Archiving organizes files; it does not free disk space. Deletion, image pruning
and storage removal are separate operations requiring a dependency/retention
review. Avoid broad `rm`, `docker system prune` or recursive wildcard cleanup.
Cleanup is not a reason to restart Docker or stop the shared VM.

## 9 November checkpoint

Twenty reviewed local entries (39 files, 44,717,572 bytes) were moved into a
private dated archive. All file checksums passed after the move. Current code
and protected package dependencies were unchanged; nothing was deleted.
Downloads and server files were unchanged by the local archive. The organizer
subsequently supplied a read-only VM inventory: zero running containers and no
reported container mounts into SilverHill staging. A private, exact-hash archive
command for 11 superseded upload entries is prepared; VM execution remains pending.

Keep the latest laptop package revision 2, participant-stack revisions 5/6,
their required payloads and native image/build inputs in their existing paths.
Revision 5 is a build dependency of revision 6, which is an input to the laptop
builder. An old payload can still be a current helper's input even when its
delivery package is obsolete.

The laptop session has ended with clean fixture removal and retired access.
The organizer confirmed removal of the temporary Azure UDP rule. Basic external
VPN, common SSH, source download, application start/health and scoreboard access
were observed. Intended capture, accepted submission/offense change and external
defensive patch remain pending; see the [recorded result](../infra/evidence/azure-arm-laptop-session-20261109-2.json).
The downloaded challenge source stays available for offline study. A new manual
session needs fresh reviewed credentials and timing; old access bundles do not
authenticate after cleanup.

## Prepared VM upload archive

The first server pass archives superseded control-transport/service-control,
game-stack, laptop, network, WireGuard, source-transfer and participant-stack
uploads, plus the first network-preflight script. Only eleven exact reviewed
entries are eligible; unexpected contents refuse before moving anything.
Current uploads and extracted setup code stay in their original paths.

The command checks the host, all 46 original containers, zero running containers,
image identities, mount overlap and loaded process/service references. It saves
a private restoration manifest before the first move, verifies each destination
and records progress after every move. If interrupted, preserve the manifest and
both locations for review; do not blindly rerun it. Unarchived uploads, setup and
reports are checksum-checked afterward. It makes no Docker, cloud-rule, storage
or power changes. The archive is private and does not reclaim disk space.

[Preparation evidence](../infra/evidence/server-staging-archive-preparation-20261109.json)
records the reviewed command checksum and local validation. Local filesystem
checks used temporary files and simulated engine inspection; actual VM archive
acceptance remains pending the operator's output.

## 10 November: initial archive refusal and corrected preparation

The first VM attempt stopped before creating the archive directory or moving any
files. Its generic 128 MiB file check also applied to the retained 265.4 MiB
platform image archive. The organizer's read-only follow-up confirmed that file
and an absent archive directory.

Revision 2 leaves the eleven-entry move plan and candidate size limit unchanged.
For retained files only, it accepts the exact previously frozen platform archive
(278,343,168 bytes) after checking its known SHA-256. It hashes that file before
and after archiving while keeping it in place. Other unexpected large files,
changed size/checksum, active references and destination conflicts still refuse.
Errors now include the affected path. The original failed command is preserved.

All 17 local Linux checks pass, including a full temporary-file archive with a
large retained image. This is preparation evidence; the actual VM retry remains
pending. See the [failed attempt and retry preparation](../infra/evidence/server-staging-archive-retry-preparation-20261110.json).

## 10 November: server staging archive completed

All eleven reviewed upload entries are now archived. The organizer's read-only
follow-up confirms 11/11 moved, original upload paths absent and archive
locations present. Current uploads, extracted setup code, reports, installed
pilot tools and bounded team storage stay in place. The archive itself frees no
disk space.

Revision2 completed every move and per-file checksum comparison, then passed the
retained-upload/setup/report hash comparisons. Its final full-Docker-inspection
comparison stopped: Docker returned Mounts arrays in varying order. Consecutive
native inspections differed only in Mounts and matched after sorting that array.
Independent comparison with the saved laptop-session baseline confirms all 46
container IDs/names/stopped states and image tags/IDs. Local reproduction also
shows that a real changed mount source remains detectable after sorting.

The original full pre-move Docker snapshot was not persisted, so it cannot be
reconstructed field-for-field. Keep the original manifest's `planned` status and
failed-command output as historical evidence. The separate
[archive and follow-up verification](../infra/evidence/server-staging-archive-20261110.json)
records the scoped completed outcome; do not rerun the mover to change its label.
Any future inventory verifier must normalize only order-insensitive mount lists,
persist its before-state and continue to reject actual changes.

For restoration, the private VM manifest remains at
`~/silverhill/archive/reviewed-uploads-20261109/manifest.json`. It records every
original path, archive destination and file checksum. Restore only an explicitly
needed entry after confirming the original path is absent and reviewing current
dependencies. Leave obsolete launchers archived.
