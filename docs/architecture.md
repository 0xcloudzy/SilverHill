# Architecture and scope

SilverHill adds event infrastructure and operations around a pinned FAUST engine.
FAUST supplies controller/checker/submission/scoring functionality. The repository
does not claim to implement a new scoring engine or final event challenges.

```mermaid
flowchart TD
    P[Participant device] --> V[WireGuard gateway]
    V --> T[Per-team challenge services]
    V --> S[Flag submission]
    V --> W[Restricted participant website]
    C[FAUST controller and checkers] --> T
    C --> D[(Private database)]
    S --> D
    W --> D
    A[Restricted team SSH access] --> T
```

## Team environments

The accepted direction uses containers per team/service, with application-user
access to own source, logs and bounded restart/source-reset operations. gVisor is
required for the restricted access pilot. Source and application data are separate.
Participants receive no host administrator role or Docker socket.

Tools support 2–80 teams and actual device counts of 1–6 per team. Those input
bounds are locally tested; they are not proof of 80-team event capacity. A proposed
two-host challenge layout and separate control/VPN roles remain unprovisioned.

## Current boundaries

Completed tests include small private WireGuard integration and synthetic engine
rehearsals. Public VPN onboarding, final multi-host routing, hostile-service
egress restrictions, persistent per-team disk quotas and a five-hour rehearsal
remain open. Real challenge services/checkers must be supplied by the authors.

The bundled Practice Store and HTTP probe are diagnostics, not event challenges.
