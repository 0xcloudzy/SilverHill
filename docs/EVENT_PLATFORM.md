# Event platform candidate and patch verification

infra/event_stack.py assembles the frozen event inputs with the real database,
web, controller, submission service, one checker per challenge and approved
participant Home/Guide/original scoreboard. It removes the diagnostic demo
services and public/admin proxy. All networks and data volumes are external;
no public ports or automatic Docker restart policies are introduced.

The explicit initializer uses the fixed UTC event schedule and declared roster,
and refuses an already initialized/scored database. Restart must reuse the same
private .env and persistent volumes: regenerating secrets is not a restart.
The candidate defines separate persistent platform volume contracts, currently
provisional 8 GiB database and 256 MiB static limits. These are planning bounds,
not measured needs or allocated storage. Native provisioning/verification of
those volumes is still required before deployment.

Final 50/104-team two-service candidates are private under
infra/private/event-platform-20261114-2/ in the operational workspace. They keep
draft roster/device/rule inputs disabled. Prior candidate outputs are preserved.
platform-lock.json holds pinned image identities; bundle-lock.json holds file
checksums. No images are rebuilt and no Azure resources are changed by assembly.

## Executed local checks

- Nine focused event tests: Windows eight pass/one POSIX skip; Linux nine pass.
- Actual local FAUST/Postgres/Nginx and both real checkers pass a complete round
  across four team/service targets. Home/Guide/native scoreboard load with both
  service columns. The approved styling is unchanged.
- Matching-source edits/restarts retain historical flags and neighboring source.
- Both real reference patches are uploaded into the first team's source mounts,
  then services restart. Legitimate/history checks pass for all targets; the
  other team's source remains unchanged.
- Database-service restart retains scoring status history.
- Separate private author tests (three checks) verify both intended flaws are
  blocked by their reference patches while legitimate/history behavior survives.
- Local fixture removed and original container/image identities preserved.

The integration adapter explicitly uses local runc and capped RAM volumes; it
does not establish native disk quotas, host-reboot persistence, SSH/VPN, full
event capacity or a participant solve. The private author tests are separate
loopback checks, not an integrated scored attack/capture from a participant.
Evidence: ../infra/evidence/local-event-platform-patches-20261110.json.

## Next implementation/acceptance

The native event lifecycle must provision/verify bounded persistent platform
storage, install the trusted guard/access state, initialize only a fresh database,
select platform roles without auto-starting team applications, and provide
start/status/stop plus an independent fixed event-end timer. Stop must preserve
scoring/team state and must not invoke destructive cleanup. Host restart/recovery
and actual target load remain release gates.

Do not deploy these candidates with compose up or install their input units yet.
Prepare a separately bounded, approved participant session once the native path
is ready. Issue fresh keys and sufficient practice time; old retired packs are
not reusable. The player will test VPN, common shell, source transfer, start,
patch/restart/reset, interface and intended solve/submission/leaderboard change.
Current startup/scoring behavior is retained; no extra setup chore was added.
