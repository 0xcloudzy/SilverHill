# Event specification - release preparation

Status: planning inputs recorded; not an approved deployment manifest.

| Input | Current value |
|---|---|
| Event | 14 November, 12:00-17:00 Asia/Kolkata |
| Final host scaling/test day | 13 November, early enough for full testing |
| Maximum teams | 104 |
| Registered participants | 234 |
| Expected attendance | About 50 teams; not a fixed admission limit |
| Desired final challenges | 5-6; count/deliveries not frozen |
| Accepted combined private test services | SecretBin, ArchiveRoom |
| Host architecture baseline | ARM64 |
| Final VM SKU/vCPUs/RAM/disk/region | Pending owner confirmation; see VM sizing document |
| Spending ceiling and upgrade approval | Pending; affordability discussion is not resize authorization |
| Current deployment state | Accepted timed private fixture cleaned up; event deployment still required |
| Known resource limit evidence | Two-team/two-service private acceptance, not full-fleet capacity |

## Decisions still to freeze

- Actual roster/team-ID mapping and private credential-distribution process.
- Final challenge count, author delivery deadline and per-challenge measured limits.
- Per-device VPN profiles and aggregate team shell/transfer limits.
- Participant setup/check-in time, first scored round, tick length, flag lifetime,
  scoring/tie/outage rules and source-reset semantics.
- Owner-approved final hardware, persistent disk layout, available test window,
  price and operational contacts.

Use accepted services to develop and test the deployment candidate while waiting
for other deliveries; do not advertise that this accepts the desired final set.
Keep the 15-minute pilot separate from the fixed event scoring/deployment window.
See EVENT_TIMELINE.md for actions and EVENT_RELEASE_CHECKLIST.md for acceptance.
