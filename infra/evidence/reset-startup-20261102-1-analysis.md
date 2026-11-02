# Reset startup comparison: interpretation

2 November 2026. Source: [unchanged downloaded report](reset-startup-20261102-1-report.json).
Organizer confirms the instance is Stopped after report download/shutdown.

| Case | PID ceiling | Helper exit | Source restored | Peak observed PID slots | PID limit event counter |
| --- | --- | --- | --- | --- | --- |
| 1 | 32 | 2 | No | 32 | 20 |
| 2 | 64 | 0 | Yes | 32 | 0 |
| 3 | 64 | 0 | Yes | 34 | 0 |
| 4 | 32 | 0 | Yes | 32 | 0 |

This directly records PID-limit pressure during a failed helper startup. A later
32-slot attempt passed, so the failure is not deterministic at that limit. Both
64-slot attempts passed; one used 34 slots, beyond the old ceiling. All four
sampled memory event counters were zero for OOM/oom_kill. Missing/short-lived
samples could never prove absence of pressure, but these PID events are positive
evidence. The separate data marker remained untouched in all cases.

The probe's strict automated finding says "mixed results; no confirmed cause or
fix" because it requires both 32-slot cases to fail. Preserve that original result.
The additional PID-counter evidence is sufficient to justify a local correction
of the trusted helper's ceiling from 32 to 64; it does not certify the whole team
access workflow or prove every earlier EOF had the same cause.

The source-reset broker is corrected locally to use 64. Memory 128 MiB, CPU 0.25,
gVisor, no network, read-only root, capabilities and source/data separation remain
as before. Nothing has been deployed by this local change.

All ten original containers remained running during the probe; cleanup reported
no errors. At that point full authenticated three-team/two-cycle validation
remained required. The subsequent
[corrected validation](reset-validation-20261102-1-report.json) passed all six
resets and 13 checkpoints with no operation/cleanup errors. This verifies the
correction in the neutral fixture; it does not establish durable event storage.
