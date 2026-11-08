# AWS to Azure preparation

## Imported image identity checkpoint, 6 November

The organizer's ARM service archive checksum and Docker load passed, but inspecting
the build-store manifest digest as a destination-local image ID failed. Local
inspection of the same checksummed archive confirms distinct manifest and config
digests. Preserve both and inspect the loaded tag on the destination; compare its
actual image ID, platform, user and rootfs layers to the frozen archive before
creating the destination lock. Subsequent organizer tag inspection passed:
the destination config ID, Linux/arm64, UID1000 and all eight rootfs layers match.
Keep the source manifest digest and destination config ID separately. Do not
weaken image checks, replace Docker's store or rebuild solely to make the source
ID work. No application runtime success is claimed by importing an image.

The selected direction is AWS to the existing ARM64 Azure machine. The organizer
requires permission before any further Azure access, including read-only access.
This preparation uses local files and Docker only. It does not authorize a cloud
session, package installation, firewall change, resize, restart or deployment.

## What is portable

Docker/Compose, WireGuard peer identity, the SSH broker, bounded Linux storage
and gVisor are the same application design on either provider. CPU architecture
is a separate compatibility boundary: the AWS artifacts were amd64, while the
inspected Azure VM is arm64. An amd64 image must not silently run through
emulation and be counted as native ARM acceptance.

`platform_images.py` freezes four already-loaded, same-architecture image IDs:
the FAUST application, PostgreSQL, Nginx and root-default Python reset helper.
It rejects tags in a lock, mixed architectures and unsafe reset-image volumes.
Freeze the deployment lock against the images loaded on the intended host: Docker
classic and containerd stores can report different immutable IDs for the same
export. Do not blindly reuse a laptop image ID on the VM; reverify the frozen
archive, layers and platform, then record that host's actual loaded ID.
The reset helper and participant application are separate roles: participants
still run as UID/GID 1000, while the offline reset helper needs root inside its
isolated container to restore ownership.

On a local build machine, after the actual target images exist:

```text
python infra/platform_images.py --architecture arm64 --app FAUST_IMAGE --postgres POSTGRES_IMAGE --nginx NGINX_IMAGE --reset RESET_IMAGE --out NEW_PRIVATE_PLATFORM_LOCK.json
python infra/generate.py --teams 2 --platform-lock NEW_PRIVATE_PLATFORM_LOCK.json --out NEW_PRIVATE_DIRECTORY/silverhill-rehearsal-arm-test
python infra/workspaces.py --roster ROSTER.json --services SERVICES.json --host challenge-a --first-team 1 --last-team 2 --platform-lock NEW_PRIVATE_PLATFORM_LOCK.json --out NEW_PRIVATE_WORKSPACE_DIRECTORY
```

These generators write files only. They do not create a VM or deploy a container.
Every generated container specifies its architecture and refuses automatic image
pulls. Workspace policies keep participant access and new start/stop operations
disabled until reviewed. Startup checks the native host and actual loaded image
identity/platform/user before changing storage, networking or containers.

Without a platform lock, legacy generation explicitly targets the historical
amd64 artifacts. Historical `pilot/` image IDs and run labels remain historical
fixtures; do not run them on the shared ARM host. The old access pilot now needs
an explicit `--allow-runtime-changes` flag before installing/registering gVisor
or restarting Docker. That flag is a safeguard, not a substitute for permission.

## Private service build

`build_python_service.py` packages stdlib-only Python services for either
architecture. Use only the challenge's `service/` directory, never the complete
author folder. It copies reviewed release files and the empty dependency lock to
a temporary context, excludes Python caches, rejects symlinks/obvious secrets,
preserves old tags/reports, checks the pinned base's actual architecture and
verifies the output image's user, platform and absence of implicit volumes.

```text
python infra/build_python_service.py --service PRIVATE_SERVICE_DIRECTORY --architecture arm64 --base python:3.12-slim@sha256:REVIEWED_ARM_MANIFEST_DIGEST --tag silverhill-service:arm64-UNIQUE_VERSION --report NEW_PRIVATE_BUILD_REPORT.json
```

Reviewed official Python base manifests are in
`infra/images/python-bases-20261105.json`. The generic Dockerfile performs no
target-architecture execution, so an ARM image can be packaged on the organizer's
x86 laptop without installing privileged emulation. Building is not a runtime
test. Services with third-party dependencies need their own reviewed, locked
build; this builder deliberately refuses them. FAUST is not a stdlib-only service
and must not be built using this helper.

SecretBin's private release and author solution remain private. Its existing
frozen amd64 release is preserved; new per-architecture build reports are
separate. The private challenge's old integration request still describes that
old release and must not be relabelled ARM before native acceptance.

## First permitted host session

After explicit permission to access Azure, run the read-only preflight with the
real frozen images and service manifest:

```text
python3 infra/host_preflight.py --platform-lock PRIVATE_PLATFORM_LOCK.json --services PRIVATE_SERVICES.json --storage-mib REVIEWED_STORAGE_ALLOWANCE
```

It inspects only the local Unix Docker socket and host facts. It never installs,
pulls, starts/stops containers, contacts cloud APIs or reads environment secrets.
It reports missing runtime/tools/images, platform mismatches, disk-reserve
failures and existing workloads. Existing `/opt/silverhill` paths block reuse.
Its result is a prerequisite report, not deployment approval or proof of network
isolation. Capture it privately and review before proposing changes.

The Azure VM is shared. Preserve the existing CTFd/database/cache and challenge
containers, their volumes, networks, port rules and Docker configuration. Do not
apply the AWS development poweroff timer to it or stop/deallocate it without an
explicitly agreed maintenance window. New SilverHill projects must have separate
names, databases, storage and credentials. A Docker restart affects existing
services and requires its own approval and rollback plan.

## Data and cutover

- Preserve the existing AWS source/image/database/config checkpoints. Do not
  reset the original game clock or overwrite them with a fresh rehearsal.
- Use a verified logical PostgreSQL dump/restore for any required cross-platform
  database transfer. Do not transplant the old database container filesystem.
- Restore into a fresh isolated database and verify row counts and application
  behavior before any cutover. A fresh event game must not inherit practice flags
  and results accidentally.
- Rebuild and freeze native FAUST/runtime dependencies, PostgreSQL, Nginx and the
  reset helper; retest the new images. The generator's configurable IDs do not
  establish that those ARM artifacts already exist.
- Use fresh VPN endpoint/keys and the approved private participant distribution
  workflow. Do not reuse expired practice credentials or expose management.
- Keep the tested AWS checkpoint until Azure rehearsal and recovery pass.

## Acceptance still required

Native ARM/gVisor two-team application/storage, common SSH/SFTP, scoped service
controls/reset recovery, guarded packets, isolated encrypted peers and separate
native game wiring have passed. The current gate combines these paths; standalone
passes do not establish a complete participant solve. Actual gateway lifecycle
has passed a local kernel component check; its
[native lifecycle package](../infra/pilot/NATIVE_GATEWAY_LIFECYCLE.md) now passes all three native checks with clean restoration.
Final participant/public/campus access, traffic limits, persistent revocation,
challenge resource measurements, event-sized capacity and full recovery/release
remain open. [Master checklist](../checked_test.md). Current credit balance and
Azure charges are unverified.

References: [gVisor supported platforms](https://gvisor.dev/docs/user_guide/install/),
[Docker multi-platform builds](https://docs.docker.com/build/building/multi-platform/).
