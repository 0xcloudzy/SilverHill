# Native two-team files and persistence test

Organizer-supplied output on 7 November confirms all seven checkpoints passed,
with no failures/cleanup errors, original inventory preserved and zero running
containers afterward. This passes only the scope described below.

Storage preparation has passed on the destination. This next test reuses those
four bounded filesystems and the two verified ARM64 images. It creates no cloud
resources, volumes, networks, ports, users, runtime aliases or boot units.

The organizer-run `native_workspace_files.py --apply` does the following:

1. Verify the host name/ARM64, frozen root-owned storage helper, filesystem
   identities/limits, both images, zero running containers and no existing
   containers consuming the pilot volumes.
2. Seed each source volume from the exact image's frozen `server.py`. Existing
   identical source is accepted; unexpected files, symlinks or edits are refused
   instead of overwritten. Data volumes are not erased.
3. Start two services and two common workspaces under runsc, UID1000, read-only
   root, dropped capabilities, no network or ports, 128-MiB memory/0.25-CPU/64-PID
   limits. Workspaces mount only their own source at
   `/workspace/challenges/secretbin`; application data stays in its own container.
4. Verify native editor/client-help execution, distinct synthetic account/paste
   data, and a workspace source comment reaching only its matching service.
5. Stop and actually remove/recreate one service. Verify the source edit, login
   and stored paste remain; verify its workspace is available while the app stops.
6. Stop team 1's application **and workspace** for an organizer-controlled source
   restoration. A short-lived root-inside-gVisor helper runs the frozen
   `reset_source.py`, mounting only that source volume writable and frozen seed/code
   read-only. It has only CHOWN/DAC_OVERRIDE/FOWNER additions; no data or Docker
   socket is mounted. Both participant-facing containers remain UID1000. Restart
   them and verify frozen source and retained account/paste, plus the other team.
7. Remove only this attempt's uniquely labelled, image/name-checked containers;
   compare the original ID inventory, require zero running containers and reverify
   the storage. Keep the source/data files and synthetic records for later stages.

The main test has a five-minute deadline with interruption cleanup. Application
supervisors and workspace commands independently limit their lifetime to seven
minutes; Docker operations also have timeouts. Cleanup failures are reported and
must be reviewed before continuing. Native execution passed its seven checkpoints.
Four additional offline tests cover ownership refusal, source-only/native workspace
construction, prohibited mount/root requests and embedded-client parsing. The
complete suite passes 147 tests on Windows and Ubuntu WSL.

This is **organizer-operated file sharing/persistence**, not participant SSH or
in-shell control acceptance. Client help does not exercise a host socket. The live
pause/reset journal, production RPC broker, final network/VPN, author checker,
actual flags/scoring, VM-reboot reattachment and event capacity remain open.
The test does not install services or change the system's runsc configuration.

## Manual execution

Verify the supplied transfer archive checksum and extract once under
`~/silverhill/setup/native-workspace-files-20261107/`, then run:

```sh
sudo python3 -I "$HOME/silverhill/setup/native-workspace-files-20261107/native_workspace_files.py" \
  --expected-host REVIEWED_HOSTNAME --apply
```

Without `--apply`, it checks prerequisites only. The private report and frozen
source/helper snapshots live in the root-owned pilot directory under
`/opt/silverhill-pilots/arm-workspace-20261107/reports/native-files-.../`.
Passwords/tokens are not printed or included in the report. Earlier failed
reports are preserved. Do not blindly rerun after failure or clear pilot state.
