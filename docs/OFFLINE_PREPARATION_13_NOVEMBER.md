# Offline preparation completed — 13 November 2026

The final challenge set remains **provisional**, as explicitly confirmed by the
organizer. No production installation, participant access distribution, VM/cloud
change or new participant credential generation was performed in this step.

## Team mapping

The supplied Unstop export contains **104 teams, 234 participants and 104 team
leaders**. Every registration is Complete. Each team has exactly one leader;
there are no conflicting names within a team or participant emails repeated
across teams. All rows have original team-name values, including automatically
chosen names. Grouping uses the stable Unstop Team ID rather than the name.

Assigned labels are **Team1 through Team104**, ordered by earliest team
registration timestamp, with Unstop ID as a deterministic tie-break. Members
are grouped by assigned team, with the leader first. The private mapping retains
original Unstop IDs/names and source-row references; all 234 rows map once.
Freeze these numbers before issuing packs. Preserve IDs for no-shows and append
later teams rather than renumbering. A changed export is refused by the private
preparer until the stable mapping is reviewed.

Team sizes: 54 solo teams, 15 pairs, 12 teams of three, eight of four, eight of
five and seven of six. Registered people, expected attendance and active VPN
devices remain distinct figures. Keep the 104-team capacity case available.

The organizer workbook has Teams and Members tabs, filters, frozen headers,
formula-linked counts and original registration IDs. Contact details and raw
source remain private. The workbook is under the conversation's `outputs/`
folder; the normalized captain/packaging CSV and team index are under
`infra/private/roster-20261113-1/`. No registration IDs or contacts are published
in source control.

## Provisional packages

Fresh private candidates are frozen under `infra/private/event-release-20261114-3/`:

| Capacity case | Apps | Workspaces | Running platform roles | Total containers | Team + platform reservation |
|---|---:|---:|---:|---:|---:|
| 75 teams | 450 | 75 | 11 | 536 | 7,052 MiB |
| 104 teams | 624 | 104 | 11 | 739 | 8,096 MiB |

Both use the six rehearsed services provisionally, 2-MiB source/4-MiB data
filesystems, separate volume namespaces, and the explicit **4-GiB database
candidate plus 256-MiB static storage**. The general platform builder keeps its
existing 8-GiB default. Existing stored/frozen bundles were not converted.

Both configurations use the announced 14 November 12:00–17:00 IST event clock.
The 75-team case is synthetic capacity planning, not selection of the first 75
registered teams. The 150-device counts in both candidate rosters are explicitly
synthetic planning distributions, not assigned or measured devices. The real
104-team mapping is available separately and must drive final pack generation.

The distributed starter source and checkers match the reviewed/scored versions;
all six actual release directories now include protocol README.md. Candidate
scoreboard labels are Team1..TeamN. Platform `.env` secrets and checkers remain
private; no team keys, VPN profiles or download links were generated.

The builder now declares the private submission/scoreboard guard endpoints and
can explicitly namespace fresh volumes. The common-workspace file set also
includes the existing SFTP helper/gate. Access remains disabled. The platform
builder accepts explicit bounded candidate DB/static sizes without changing its
default or overriding existing stores.

## Completed verification

- 26 focused Linux tests: event input preparation, platform assembly and lifecycle.
- Both real candidate Compose configurations validated with `config --quiet`;
  no Docker services started or images pulled.
- Input/bundle hashes, all six protocol/source/checker hashes, private tar member
  paths/modes and generated Python syntax checked. Fresh-only outputs preserve
  earlier preparations.
- Workbook counts reconcile to 104 unique teams and all 234 source rows; every
  team member count matches the independent source grouping. Both sheets were
  rendered and checked, and the saved workbook was inspected for row counts,
  frozen panes, numeric/date formatting and formula errors.

This is offline preparation, not native installation or final-fleet acceptance.
Native final checks still include real scoring/submission traffic, 4-GiB DB
headroom, maximum fleet/peers, participant defenses, venue access and recovery.

## Prepared handoff

- [Participant quick start](PARTICIPANT_QUICK_START_14_NOVEMBER.md): VPN, SSH,
  source editing/transfer, controls, flag submission and troubleshooting.
- [Operator runbook](OPERATOR_RUNBOOK_14_NOVEMBER.md): prerequisites, supported
  lifecycle commands, score binding, monitoring, backup/restore and end-of-event
  retention. Shared core/gateway/enrollment installation remains a native gate.
- [Rules decision worksheet](EVENT_RULES_DECISIONS_14_NOVEMBER.md): identifies
  remaining organizer decisions; it is not a published ruleset.

Needed from the organizer/owner: final challenge selection, approved hardware
and disk budget, actual admission/device policy, check-in/setup time, final
traffic/tie/outage rules and operator contacts. Once those are fixed, re-freeze
the selected candidate and issue roster-bound packs after native validation.
