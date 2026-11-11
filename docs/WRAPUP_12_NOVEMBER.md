**Final review completed:** the scheduled hour finished with 1,800/1,800 checker
results OK and successful automatic cleanup. Team01 finished first with +8
offense and four captures. See [the final report](SMALL_PROFILE_REHEARSAL_REPORT_12_NOVEMBER.md).
The checkpoint below was recorded before the end and is preserved as history;
its pending final-export/cleanup items have now been resolved. Larger testing
and the remaining acceptance gates are still open.

# SilverHill wrap-up — 12 November 2026, 00:08 IST

The organizer reports that their participant attacks worked and requested ending
active work for the night. Larger testing is planned for **13 November**, matching
the existing scaling/test day. No new cloud purchase, resize, host shutdown,
heavy load or next rehearsal was started during wrap-up.

## Verified tonight

- New explicit journaled storage: 2 MiB source and 4 MiB data per team/service.
  Ten teams/six services reserve 360 MiB plus 576 MiB platform: 936 MiB total.
- Fresh setup, ten team workspaces, six applications per team, protocol READMEs,
  participant VPN/SSH and actual README transfer worked. All applications started
  during unscored preparation. The first completed round had 60/60 up cells.
- Actual accepted participant submissions affected the board. At published
  tick 8, Team01 offense was +4 and Teams02/10 defense were each -1; the Team10
  capture appeared on the following scoring update as expected.
- At 00:08:36 IST, published tick 25 had all 60 service cells up. Team01 was
  ranked first with offense +8 and defense 0.
- Team01's downloaded TelemetryHub source exactly matches the reviewed reference
  patch (SHA256 838d0f6b19e27ade8ed00b866ee12787c2815a41b23848020f93d3b187b145f9).
  This verifies uploaded source, not the bytes currently loaded in the process;
  no extra live vulnerability probe or restart was performed during wrap-up.

Raw participant packs, challenge source, local trial failures and full feed
captures stay private. Sanitized observations are in
infra/evidence/small-profile-native-setup-20261111.json. Project source, evidence
and the current runbook are kept in GitHub; private material is excluded.

## Natural finish still pending at this checkpoint

Session: silverhill-event-friends-86125b9bb1b7-s01.
Window: 11 November 23:15:53 to 12 November **00:15:53 IST**.
The original timed finish is left intact. The root-owned worker runs independently
of laptop/SSH connections. It is configured to export final scores and game
summary, remove owned containers/access/networking, then delete only this
disposable run's verified storage. Required final-score export failure prevents
data deletion and must remain a visible failure.

The shared VM and independent public website remain outside rehearsal shutdown.
Closing participant SSH and disconnecting the client VPN do not stop the worker.
Do not claim cleanup completed from the planned end time. It was **not yet
confirmed** when the organizer wrapped up.

## Resume on 13 November

1. Confirm this run's final status/cleanup receipt and collect its saved metrics,
   final scoreboard and per-round checker/capture summary. The stage is
   `/opt/silverhill-pilots/silverhill-rehearsal-multi-86125b9bb1b7`. The current
   runbook contains the exact status and read-only report-download commands.
2. Review full-hour RAM/CPU and per-instance byte/inode peaks; keep the preceding
   8+8 run separate. Complete native smaller-quota pressure acceptance as needed.
3. Confirm final host resources, owner budget/quota/resize authorization and
   admitted team cap before spending or scaling. About 50 expected teams does
   not establish a tested limit or replace the 104-team maximum planning case.
4. Increase final-challenge load in measured stages, including real checker
   deadlines, VPN/SSH/SFTP concurrency, legitimate traffic, submissions and
   source edits/restarts. Perform event-length resource-growth and recovery
   checks on the intended hardware; do not infer capacity from this ten-team run.
5. Finish final deployment/roster/distribution and real event score-publisher
   binding before the 14 November 12:00–17:00 IST event.

Current commands and package identity:
[2+4 MiB rehearsal guide](REHEARSAL_2_4_MIB_11_NOVEMBER.md).
After cleanup, its old keys/session are retired; later play needs fresh issued
access. Retained friends data and earlier stores remain separate.
