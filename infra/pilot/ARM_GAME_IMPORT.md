# Guarded native ARM image import

Prepared and organizer-run 8 November. **Native image import passed.** This stage imports four frozen
images and writes their actual loaded native IDs. It starts no containers and
does not change networking, Docker settings, original workloads or VM power.

The completed [native report](../evidence/azure-arm-game-image-import-20261108-1.json)
verified all four roles, preserved 46 originals and left zero running containers.
Do not repeat this accepted import. The commands below are retained as history.
The separate [native game wiring pilot](NATIVE_GAME_STACK.md) subsequently passed
all six checks with complete cleanup; final participant/network release remains open.

## Checks before import

Require the reviewed `hack0n2025-vm` host, ARM64 Linux under sudo and a native
ARM64 Docker daemon. Verify the exact staged directory, complete 278343168-byte
archive, SHA256, metadata, four declared tags, config digests and filesystem
identities. Reject a pre-existing destination tag or previous import-stage path.

Require all 46 originals present and no running containers. Audit the actual
Docker backing disk. All 34 unique exported layers were decompressed locally and
their diff-ID hashes verified: 828445184 bytes. Required free space is twice that
amount for import/temporary expansion, plus the larger of 2 GiB or 10% of the
backing filesystem as host reserve. Low space causes an explicit refusal.

After load, verify each image's immutable manifest/config identity, ARM64/Linux,
filesystem layers, user, declared volumes, entry point and command. Only the two
known identities of the same frozen export are accepted across Docker stores.
Freeze the actual target IDs, retaining the exact source content checks.

Check all original container identities/names/states and image identities/named
tags remain. An existing dangling image gaining a tag is allowed; old named tags
moving or original content disappearing is not. No image prune or rollback runs.

## Run once

From Windows PowerShell, upload the prepared five-file delivery folder (about
265 MiB). Enter the VM password in your terminal when requested:

```powershell
scp -r -o ConnectTimeout=10 "C:\Users\sidsh\OneDrive\Documents\ChatGPT\D\infra\private\game-platform-import-20261108-1" "hackon0013@4.187.169.60:silverhill/artifacts/"
```

Connect if needed:

```powershell
ssh hackon0013@4.187.169.60
```

Inside the VM:

```sh
bash "$HOME/silverhill/artifacts/game-platform-import-20261108-1/run-import.sh"
```

The launcher verifies hashes, creates a fresh named directory under
`~/silverhill/setup/`, copies only the two frozen helper scripts and invokes the
import. The Python stage has a four-minute deadline; Docker load has a
three-minute client deadline. A timed-out/disconnected load may leave partial
images, so preserve the report and review before retrying. Nothing in this stage
starts a game service. Do not blindly repeat it after failure or disconnect.

Success: `passed-native-image-import`, four loaded roles, native platform lock,
original inventory preserved and zero running containers. Paste the report back.

Persistent results:

```text
/opt/silverhill-pilots/arm-game-20261108/image-import-report.json
/opt/silverhill-pilots/arm-game-20261108/platform-lock.json
```

After reconnecting, a completed/partial report can be read without rerunning:

```sh
sudo cat /opt/silverhill-pilots/arm-game-20261108/image-import-report.json
```

Existing pilot storage, old reset images and the accepted common SSH archive
remain unchanged. Native service execution, database initialization, checker
ticks, final network and scored gameplay remain later acceptance steps.

## Local validation

Nine added cases cover exact four-config acceptance, archive corruption,
incomplete archive/metadata changes, unexpected old tags, wrong image platform/
layers/IDs/root profile, disk reserve, original workload/tag preservation,
wrong-host refusal and linked-input rejection. Full suite: 258 Linux/root passes;
Windows 233 passes and 25 platform skips. The real frozen export and four local
image profiles also pass the content checks. The launcher passes Bash syntax
validation. No native import is inferred from these local checks.

[Preparation evidence](../evidence/arm-game-import-preparation-20261108.json),
[artifact assembly](ARM_GAME_IMAGES.md).
