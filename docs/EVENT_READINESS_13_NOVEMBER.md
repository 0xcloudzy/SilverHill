# Event readiness review â€” 13 November 2026

**Offline progress completed:** fresh provisional six-service 75/104-team
candidates, private Team1..Team104 mapping from the real 104-team/234-person
Unstop export, participant/operator guides and 26 passing focused Linux checks
are now recorded in [the preparation handoff](OFFLINE_PREPARATION_13_NOVEMBER.md).
The final service set is explicitly unconfirmed. Real device assignment,
production installation, scaled/venue/recovery tests and final rules remain
open. The older-package gap below is preserved as the reason for rebuilding;
new provisional candidates now exist and are not yet released.

**Status: not yet release-ready.** The working rehearsal and storage measurements
are accepted within their recorded scope. Scaling and capacity testing are not
the only remaining work for 14 November, 12:00â€“17:00 IST.

## Verified foundation

- Six services have native functional rehearsal evidence, including scoped
  reference repairs and source/control/persistence checks.
- The ten-team 2+4 MiB scored hour completed 30 rounds and 1,800 OK results.
  Actual participant captures changed the board; final exports and cleanup passed.
- The isolated native database fixture stored 9,640,800 synthetic capture rows
  with a sampled 2.938-GiB filesystem peak. Four GiB is the next DB candidate,
  not an accepted full-live-event quota; the builder still reserves eight GiB.
- The common workspace, source transfer, service controls and public website
  have prior implemented/tested evidence. Final deployment acceptance remains.

## Concrete package gap

The inspected official preparations `event-inputs-20261114-1`,
`event-platform-20261114-1` and `event-platform-20261114-2` still describe only
SecretBin and ArchiveRoom. Their frozen team storage plans are schema version 1,
64 MiB source plus 128 MiB data, for 50/104-team candidates. They are disabled
candidates and are not the latest six-service 2+4 MiB event release.

Fresh preparation must include the final challenge/checker versions, exact
roster and resource limits, all protocol READMEs and the official retained-data
lifecycle. Older rehearsal credentials have been retired and timed rehearsal
packages must not be used as the production launcher.

## Remaining work, in order

1. **Freeze the inputs and rules.** Confirm actual roster/admission cap, final
   services/versions, per-team device/session policy and the owner-approved host.
   Freeze setup timing, common start, round/flag lifetime, scoring/ties, target
   scope/traffic rules, source reset effects and outage policy. If scoring is
   12:00â€“17:00, arrange the unscored setup before 12:00; do not silently move
   the scoring window or publish an unagreed setup time.
2. **Build the fresh official deployment.** Assemble the six-service package with
   current source/data quotas, agreed database budget, fixed event schedule and
   stop/retention behavior. Check exact image/source/checker hashes and generated
   source trees. All six service READMEs must be beside distributed source;
   earlier missing copies were fixed only for future builds.
3. **Prepare participant handoff.** Generate fresh roster-bound team access packs
   with distinct profiles per simultaneous device; keep credentials and author
   material private. Prepare captain/check-in distribution, a short VPN/SSH/
   edit-upload-restart/submission guide, and lost-key/profile replacement steps.
4. **Validate after scaling.** Check runtime/mounts/guards after restart. Stage
   25/50/75/104-team tests with realistic active VPN/SSH/transfers, submissions,
   score queries, deadlines, disk/DB/log growth and recovery. Validate venue Wi-Fi
   and permitted VPN ingress. A 150-client simulation does not establish venue
   or real-device success. Record the actual soak duration and remaining limits.
5. **Close final player and scoreboard checks.** With a fresh official pack,
   confirm source access, service controls, a real opponent capture, accepted
   submission and visible score change. Confirm a loaded defensive repair blocks
   the intended flaw while current/history checks stay OK. Bind the public score
   publisher to the official event stage, and verify live updates and final
   export/freeze. Existing public website operation is not that binding.
6. **Prepare event operations.** Verify a consistent event/config/team-data backup
   and isolated restore, supported recovery commands, monitoring and an operator
   contact/help process. At event end stop scoring/access as agreed, retain final
   results and required evidence, and keep destructive cleanup separate. The
   public final board must not disappear with a disposable rehearsal teardown.

Rows 1â€“3 and preparation for 5â€“6 can proceed while waiting for the VM owner.
Final hardware/venue acceptance depends on the actual deployed environment.
Any changed/new challenge requires the affected acceptance checks before release.
No final capacity, rules, credential distribution or production deployment is
declared accepted by this review. No VM/cloud changes were made for the review.

Detailed gates: [release checklist](EVENT_RELEASE_CHECKLIST.md).
Measurements: [scored hour](SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md),
[database probe](SCORING_DATABASE_SIZING_13_NOVEMBER.md).
Distribution: [onboarding](PARTICIPANT_ONBOARDING.md).
Official score binding: [public website](PUBLIC_WEBSITE.md).
