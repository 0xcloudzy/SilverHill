# ARM host prerequisites

`prepare_arm_host.py` is an explicit organizer-run installer for the reviewed
Ubuntu 24.04 ARM64 host. Organizer-supplied output confirms installation passed
on 6 November: runsc 20261102.0, WireGuard tools 1.0.20210914-1ubuntu4, default
runc unchanged, and all 46 existing containers preserved and stopped.
Six offline refusal tests passed at the 139-test prerequisite checkpoint on
Windows and Ubuntu WSL. These offline results alone do not prove installation or native gVisor
execution. The subsequent organizer-run BusyBox smoke test also passed on native
ARM64/runsc: UID1000, read-only root and no Docker socket, with its fixture removed
and the original stopped-container inventory preserved. Subsequent SecretBin
native smoke also passed health and synthetic own-account SQLite write/read,
with cleanup and old-container preservation confirmed. Persistent source/data,
common workspaces, control sockets and reset recovery remain unverified there.

The recorded settings backup is
`/var/backups/silverhill/arm-prerequisites-20261106T143522429774Z`.
Only the two new packages were installed; the output reports zero upgrades and
deferred service restarts. The pending-kernel notice is retained as a separate
maintenance item, not treated as an installation failure or permission to reboot.

## First native runtime test

Copy `pilot/native_arm_smoke.sh` into `~/silverhill/setup/`, then run it with Bash.
It pulls the pinned official ARM64 BusyBox manifest used by the workspace image,
creates one networkless UID1000 runsc container with read-only root and bounded
resources, and checks execution/root-write refusal/no Docker socket. An exit trap
removes only its unique labelled fixture and compares the original container IDs.
It saves output under a private `~/silverhill/reports/native-arm-smoke-.../` folder.
The downloaded image is retained. No ports, mounts, VPN or host runtime changes
are made. This tests native basics, not challenge compatibility, socket transport,
pause/reset recovery, VPN or the full participant experience.

After the real-service ARM64 archive is loaded and its destination identity is
verified, refresh the same script in the setup directory and run
`bash "$HOME/silverhill/setup/native_arm_smoke.sh" --secretbin`. This mode uses the
verified destination config ID, network none and the same UID1000/runsc/resource
restrictions, with 16-MiB tmpfs data and temporary storage. It checks health,
synthetic own-account register/login/write/read and SQLite operation, then removes
the fixture and its temporary data. It does not test persistent storage, source
sharing/reset, the author checker, production broker or VPN. No extra packages,
image pulls, host runtime configuration or cloud ingress changes are requested.

## Change performed by --apply

- Require the exact supplied host name, ARM64, Ubuntu 24.04, cgroup v2, default
  runc, empty Docker configuration and no running containers. Refuse existing or
  partial gVisor installation and unexpected configuration instead of overwriting.
- Save Docker's prior configuration (or its absence), all existing container IDs,
  names and restart policies, and the installer in a new root-only directory under
  `/var/backups/silverhill/arm-prerequisites-...`. This is a settings backup, not an
  application/database backup. Container environment and application data are omitted.
- Set existing stopped containers' automatic restart policies to `no`, retaining
  the original policies in the backup. This keeps the previous event's containers
  from automatically returning during future Docker maintenance. No containers,
  images or volumes are deleted.
- Install Ubuntu WireGuard tools and required download/signature tools; add the
  official signed gVisor release repository and install the complete `runsc`
  package including its sidecar files. No full operating-system upgrade or Docker
  reinstall is requested. Dependency changes remain subject to apt's resolution.
- Register runsc and reload Docker configuration, retaining the default runc
  runtime. No global host-socket exception is enabled. Record installed versions
  and recheck that all original containers still exist and none are running.

The installer does not configure a VPN, create keys/interfaces, start game
containers, pull images, alter cloud networking, resize/deallocate/reboot the VM
or request paid cloud resources. A successful install is still only a prerequisite:
the native gVisor smoke test and workspace-only control-socket configuration are
separate steps.

## Manual execution

Keep SilverHill files in named directories rather than loose in the login home:

| Path | Purpose |
| --- | --- |
| `~/silverhill/setup/` | Reviewed installation and migration scripts |
| `~/silverhill/artifacts/` | Uploaded image archives and release bundles |
| `~/silverhill/reports/` | Organizer reports and installation logs |
| `/opt/silverhill/` | Future root-owned installed runtime code, policies and frozen releases |
| `/var/backups/silverhill/` | Root-only settings backups made by the installer |
| `/run/silverhill-access/` and `/run/silverhill-control/` | Temporary root-managed runtime state |

The home directories are private organizer staging areas, not trusted production
code locations. Do not pre-create or reuse `/opt/silverhill` before the deployment
review. Never move old club workloads into this tree or overwrite their files.

Create the home directories with owner-only permissions before future uploads.
Move the first already-uploaded script into `~/silverhill/setup/prepare_arm_host.py`
without overwriting an existing file. Copy later artifacts directly to their
corresponding folders. On the destination, use the host name shown by that machine:

```sh
sudo python3 -I "$HOME/silverhill/setup/prepare_arm_host.py" --expected-host REVIEWED_HOSTNAME
sudo python3 -I "$HOME/silverhill/setup/prepare_arm_host.py" --expected-host REVIEWED_HOSTNAME --apply
```

The first command only checks prerequisites. The second performs the documented
changes. Success ends with the installed versions, backup path, registered runsc,
unchanged default runtime and zero running containers. No service/isolation test
is claimed at that point.

If a step fails, preserve the printed backup and output for review. Do not blindly
rerun after a partial installation. The installer deliberately does not undo apt
or restore old automatic restart policies on failure; doing so could revive the
old workloads. Restore the saved settings only through a reviewed recovery step.

Sources: [gVisor installation](https://gvisor.dev/docs/user_guide/install/),
[Docker restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/),
[Ubuntu WireGuard tools](https://packages.ubuntu.com/noble/wireguard-tools).
