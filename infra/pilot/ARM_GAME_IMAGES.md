# ARM64 game-stack artifacts

Prepared locally, imported and game-wiring tested on the native host, 8 November.
**Six private two-team native game checks passed with complete cleanup.**
This is preparation for the native game/controller/checker gate, separate from
the passed two-team common SSH pilot.

[Native game evidence](../evidence/azure-arm-game-wiring-20261108-2.json).
Final participant solve, routed access, deployment durability and capacity remain open.

## Frozen software and checks

- FAUST source remains commit `4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39`.
  All 125 tracked runtime files were compared with Git blob identities. Existing
  public web assets and database schema were retained from the accepted image;
  no new migrations, challenge source, credentials or deployment state added.
- Python 3.13.17, Django 5.2.18, PostgreSQL 17.11 and Nginx 1.30.6 match the
  previously used application/server versions. The 19 Python dependencies keep
  their previous versions; native ARM wheels and the FAUST wheel are hash locked.
- The first build explicitly failed because the default local builder could not
  execute ARM binaries. A separate, temporary official BuildKit worker supplied
  build-time emulation, capped at one CPU and 1536 MiB RAM. No global emulator
  registration or default-builder replacement occurred.
- Assembly checks caught Windows-built command scripts with CRLF line endings
  and missing executable bits. The public FAUST wheel was rebuilt from identical
  source on Linux; installed commands then passed actual execution checks.
  Failed logs/candidate image are retained privately, not classified as passes.
- Corrected image passed dependency consistency, controller/submission/checker/
  Gunicorn command execution, sudo execution, ARM database/password/image binary
  modules, existing schema and web asset checks under build-time emulation.
- Reset image has a root default, no implicit volumes, a 90-second supervisor
  and exactly the pinned base's filesystem layers. Native reset execution with
  this new image still requires target acceptance.
- The temporary builder/container/cache volume were removed. All 21 original
  local containers and their states, original images and volumes were preserved.

These are assembly checks. PostgreSQL/Nginx service operation, real database
initialization, checker ticks, flags, scoring, native gVisor and participant VPN
are not certified by building or inspecting these images.

## Export

Private preparation directory:

```text
C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\game-arm64-20261107-1
```

`game-platform-arm64-20261108-1.tar` contains exactly these four fresh versioned
tags; old amd64 tags are retained:

| Role | Tag |
| --- | --- |
| Game/web/controller/checker application | `silverhill-game:arm64-20261107-2` |
| Database | `silverhill-postgres:arm64-17.11-20261107-1` |
| Web proxy | `silverhill-nginx:arm64-1.30.6-20261107-1` |
| Trusted source-reset helper | `silverhill-reset:arm64-game-20261107-1` |

Archive: **278,343,168 bytes** (about 265 MiB).

```text
3df512080f9c6d8a51f1abd17fd548110c3f203b94c8f47c4314c7dc43845e58
```

The adjacent `.images.json` and `.sha256` record exact tags, image/config
identities, filesystem layers and archive checksum. Public versions of the
non-secret metadata and dependency lock are under `infra/images/`.

Docker's containerd store and classic store can show different image IDs for
the same export: manifest identity versus config identity. Do not reuse a local
containerd ID blindly on the VM. After checksum verification and guarded import,
inspect the fresh tags and verify their config/platform/layers, then freeze the
actual loaded native IDs with `platform_images.py`. Preserve original images.

## Next native step

The [guarded import package and run instructions](ARM_GAME_IMPORT.md) are prepared;
target import passed with four roles and originals preserved under B36. Do not repeat it. Import only these artifacts
into the organized VM folders after checking
free disk space, stopped original inventory, fresh tags and absence of conflicting
deployment state. Import is not permission to start the game stack or change
networking. Keep final platform-lock generation and native service startup as
explicit observed steps. Do not replace the earlier accepted reset/helper images
or frozen two-team pilot archives automatically.

[Assembly evidence](../evidence/arm-game-image-preparation-20261108.json),
[image identities](../images/game-arm64-20261108.json),
[hash lock](../images/game-arm64-20261108.requirements.lock).
Build-time emulation follows [Docker's multi-platform guidance](https://docs.docker.com/build/building/multi-platform/).
