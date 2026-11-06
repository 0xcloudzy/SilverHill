# Native workspace pilot: storage preparation

The organizer has imported and verified the ARM64 common-workspace image. This
step prepares two test teams' persistent source/data; it does not start the shell,
application, broker or VPN. Host-socket runtime review and native participant
acceptance remain separate.

`prepare_native_workspace_storage.py` uses the exact checksummed existing
`storage.py`, whose allocator and mount-identity guards already have offline
coverage. Organizer-supplied output now confirms all four filesystems were
prepared and verified, with all 46 original containers preserved and none running. Four
additional offline tests cover its fixed allocation, modified-helper refusal,
wrong-host refusal and running-workload refusal passed at the 143-test checkpoint
on Windows and Ubuntu WSL. The subsequent files/persistence runner has not yet
been executed on the destination.
It requires the chosen host name, ARM64, both verified images, existing filesystem
tools, no running containers, no matching old pilot installation/volumes and a
backing-disk reserve of at least 2 GiB or 10% of the disk, whichever is larger.

With `--apply`, it installs reviewed helper code and a fixed plan into the new
root-owned `/opt/silverhill-pilots/arm-workspace-20261107/` directory, then allocates
exactly four **64-MiB ordinary backing files** under
`/var/lib/silverhill-storage/azure-ws-pilot/images/`. Each new exclusive file gets
its own ext4 filesystem with at most 4096 inodes, is loop-mounted with nodev/nosuid
and assigned to application UID/GID1000. Separate labelled Docker volumes reference
the two teams' source and data mounts. Formatting never targets an existing file
or physical disk device. Existing images, containers and workloads are preserved.

Total planned data allocation is 256 MiB; this is filesystem preparation on the
existing VM, not an Azure disk purchase/resize. No packages, runtime aliases,
cloud rules, SSH accounts, boot units or containers are created by this step.
Settings and partial failures are retained for review. It refuses existing state
rather than silently replacing, reformatting or reusing it.

After a successful run, keep the four new image files and their mount/state
metadata for the next workspace pilot. Source seeding, application operation,
restart/source-reset persistence, cross-team isolation and host-reboot recovery
are **not** proven by allocation alone. Reboot reattachment needs explicit later
validation; do not treat these mounts as boot-persistent.

## Organizer execution

The private transfer archive contains only the bootstrap, frozen storage helper
and this guide. Verify its supplied checksum, extract once into
`~/silverhill/setup/arm-workspace-storage-20261107/`, then run:

```sh
sudo python3 -I "$HOME/silverhill/setup/arm-workspace-storage-20261107/prepare_native_workspace_storage.py" \
  --expected-host REVIEWED_HOSTNAME --apply
```

Without `--apply` it checks prerequisites only. Success prints four verified
filesystem bounds and the root-owned report/state paths, with zero running
containers. If a step fails, preserve its output and state for review; do not
rerun or manually delete mounts or backing files.
