# Offline event input builder

`infra/event_prepare.py` builds private event inputs using the existing guarded
team/workspace generator. It does not call Docker, cloud APIs, create accounts,
provision disks or issue credentials. It does not turn the two-team pilot into
an event launcher.

Inputs: actual roster/device counts, service specifications with pinned image
IDs, explicit release/checker paths, native platform lock, pinned workspace
image, and explicit settings. Settings fields are host, start, end,
tick_seconds, shutdown_grace_seconds and storage_budget_mib.

Times require ISO timestamps with offsets. This event profile accepts exactly
five hours and complete 30-300-second rounds. End plus an explicit 5-60-minute
grace defines an absolute workspace stop deadline; reconnect/restart cannot
grant another five hours. Final rule values require organiser confirmation.

Outputs include disabled access policy, bounded external source/data volume
plan, per-team application/workspace definitions, frozen source/checker files,
UTC scoring schedule, every checker-to-team mapping, roster/settings and an
event-lock.json checksum manifest. Declared checker files receive executable
permissions on Linux. Missing/tampered inputs, oversized budgets and rosters
above the confirmed 104-team ceiling refuse. Existing output is preserved.

The current private candidates are in the operational workspace under
infra/private/event-inputs-20261114-1/. They cover 50 and 104 teams with the two
real services. Rosters and one-device counts are DRAFT placeholders, not actual
enrollment. Tick120/grace1800 settings are proposals, not published rules.
Candidates allocate no real disks. No unreleased sources/checkers enter Git.

Do not install generated units or run compose up from these candidates. The
event platform/database, SSH/VPN lifecycle, persistent-state recovery and live
acceptance are not integrated by this builder. Deployment remains disabled.

Validation: seven new tests, Windows six pass/one POSIX skip, Linux seven pass.
Both roster sizes map exactly; a six-service/104-team synthetic case produces
624 applications and 1,248 planned volumes with 117 GiB quota. This is config
validation, not capacity. Existing 20 rehearsal tests remain passing on Windows
(15 pass/five platform skips). Real native event execution remains pending.

Next implementation: persistent game-platform configuration and guarded event
start/status/stop operations consuming these frozen inputs. Maintain source/data
and scoring state across stops; validate native ownership and guards before any
host mutation. See EVENT_TIMELINE.md T02 and release checklist R02.
