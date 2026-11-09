# Project files and cleanup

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
Downloads and server files were unchanged. Server staging cleanup remains
pending its read-only inventory and dependency review.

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
