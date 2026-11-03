# Ready to start challenge work

Updated 3 November 2026. The infrastructure foundation is ready for author
integration. The final event deployment is not certified yet.

## Completed now

- Restricted team editing, logs, status, restart and source-only reset; private
  SSH forwarding refusals and runtime/identity/storage guards.
- Separate bounded source/data disks, measured space/inode limits, restart/reset
  retention and automatic storage/guard-first startup through an actual reboot.
- Controlled game-traffic allowlists and forbidden-destination sentinels, guarded
  DNS containment, rule drift refusal and cleanup/restoration.
- Actual flag-submission acceptance/rejection/duplicate handling in a disposable
  FAUST database; earlier engine, scoring, backup and short load evidence retained.
- **93 local infrastructure tests pass.** Latest private protocol batch passed 18 checks; focused
  DNS passed six. The combined guarded-boot attempt retains its failed DNS-control
  status while recording its successful reboot checks.
- Dev EC2 is stopped. A later approved IP-scoped UDP VPN test connected one Windows
  device to real services and team SSH; its temporary ingress was removed. No new
  server, fleet or billing upgrade was created. Actual billed spend/remaining credit is a separate
  accounting gate; stopped compute does not imply that retained storage is free.

## Challenge authors can start with

The [author guide](../challenges/CHALLENGE_AUTHOR_GUIDE.md) remains the packaging contract:
one self-contained non-root TCP service, editable `/workspace`, durable `/data`,
read-only image root and an offline patching path. Supply a real legitimate API,
repairable flaw, intended exploit/reference patch, checker and measured resources.

**Networking clarification:** use supplied IP addresses. Services cannot depend
on Internet access, public DNS or Docker service-name resolution. Do not use host
networking to work around gVisor DNS behavior. The original shareable PDF predates
the latest infrastructure validation; this handoff and the checklist describe
current evidence, without changing the service's supported packaging model.

## Next sequence

1. Agree the first challenge's legitimate functionality, intended flaw and fair
   repair, runtime, port and durable-data design.
2. Build its service, private exploit/patch and checker; run multi-round retention,
   failure classification and patch-preserves-functionality checks.
3. Integrate its exact image under gVisor, real broker, bounded disks and guard;
   measure CPU/memory/PID/disk growth and check duration.
4. Repeat for the next service, then select final host placement from measurements.
5. With real devices/roster and venue access: verify public VPN, team mapping,
   member keys/revocation, final checker/multi-host routes and participant UI.
6. Reconcile actual AWS usage/credits and institution invoice details, then run the
   approved final-scale/recovery and full-duration rehearsal before release.

Items 1–3 need author content. Items 4–6 need final measurements, real devices,
roster, venue/network window and any scoped resource approval. Starting more
synthetic cloud tests now would not establish those missing facts. Keep the
[checklist](../checked_test.md) and [readiness record](../infra/READINESS.md) current.

## First service received and integrated

The first real service is now held privately. Its gVisor startup, actual team
SSH/broker access, bounded storage and network guard, historical checker CLI,
patch/restart and production source reset passed seven checkpoints. Raw status
remains failed at pressure probing; the app stopped and causal diagnostics need
improvement before another bounded test. Both sessions cleaned up, preserved the
originals and ended with independently verified EC2 Stopped. See
[current evidence](../infra/evidence/real-service-gvisor-20261103-analysis.md).

Next useful work is a focused pressure/cgroup diagnosis with preserved original
errors, then actual engine-runner state transport/flag-ID/submission integration.
No further cloud run is needed merely to repeat the already-passed checkpoints.
