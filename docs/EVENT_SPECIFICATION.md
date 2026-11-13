# Event specification — updated 13 November 2026

Status: confirmed inputs and private preparation recorded; not an approved live
deployment. See [offline preparation](OFFLINE_PREPARATION_13_NOVEMBER.md).

| Input | Current value |
|---|---|
| Event window | 14 November 2026, 12:00–17:00 Asia/Kolkata |
| Scaling/test day | 13 November, pending host owner |
| Registered teams | 104, verified from supplied Unstop CSV |
| Registered participants | 234, including 104 team leaders |
| Expected attendance | About 150 people; active team/device counts unconfirmed |
| Team labels | Team1–Team104, private mapping to original Unstop IDs/names |
| Numbering policy | Registration time ascending; retain IDs for no-shows |
| Capacity scenarios | 75 and 104 teams; synthetic 150-device planning distributions |
| Final challenges | Still provisional, explicitly confirmed by organizer |
| Provisional service set | SecretBin, ArchiveRoom, TelemetryHub, KVS-Net, ByteCalc, BitVault |
| Host architecture | ARM64 baseline |
| Host request | 32 vCPU/128 GiB test candidate; SKU/quota/cost approval pending |
| Team storage | 2 MiB source + 4 MiB data per service, explicit small journaled format |
| Database storage | Explicit 4-GiB candidate for full-load validation; generic builder default stays 8 GiB |
| Latest host snapshot | Two vCPUs, 7,916 MiB total RAM, about 7.00 GiB available; 11.5896 GiB disk free after probe |
| Deployment state | Fresh offline six-service candidates built; not installed/released |
| Participant credentials | None generated for the final event release |
| Accepted observations | Native functional rehearsals, ten-team scored hour and isolated database record-volume probe |
| Final capacity | Not yet accepted; scaling/VPN/venue/full-load/recovery gates remain |

## Decisions still to freeze

- Final challenge set and exact source/image/checker versions.
- Admitted roster and actual device/session policy; registration is not attendance.
- Check-in/setup opening time, initial application state and common scoring start.
- Round/flag lifetime, traffic/target scope, scoring/tie and outage rules.
- Owner-approved exact hardware, disk/performance budget, price and downtime.
- Native team/core/gateway integration, private pack handoff and public official
  scoreboard binding, monitoring, backup/restore and event-end retention.

The roster import preserves original grouping by Unstop Team ID; it does not
merge teams by blank or similar names. Original names and all contacts remain
private. The challenge set and rules are not approved merely because candidates
have been generated. See [rules decisions](EVENT_RULES_DECISIONS_14_NOVEMBER.md)
and [release gates](EVENT_RELEASE_CHECKLIST.md).
