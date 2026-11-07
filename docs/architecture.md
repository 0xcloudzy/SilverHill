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
bounds are locally tested; they are not proof of 110-team event capacity. A proposed
two-host challenge layout and separate control/VPN roles remain unprovisioned.

## Current boundaries

Container orchestration uses **Docker Compose per host**. Kubernetes/EKS and
Swarm are not part of the current deployment plan. Organizer tools handle fixed
team placement, restricted operations, monitoring and backups. Compose restart
policies can restart a container on its current host; they do not provide automatic
cross-host scheduling or data failover. Multi-host routing and host-loss recovery
remain explicit implementation/test gates.

Revisit a cluster orchestrator for demonstrated placement/recovery requirements
across hosts, with an approved operational and resource budget. Team count alone
does not establish that requirement. The organizer is operating alone and the
event is 14 November 2026; see the [comparison and cost rationale](orchestration_comparison.md).

Reference: [Compose deployment model](https://docs.docker.com/compose/how-tos/production/).

Completed tests include small private WireGuard integration and synthetic engine
rehearsals. Public VPN onboarding, final multi-host routing, hostile-service
egress restrictions, real-service storage scale/recovery and a five-hour rehearsal
remain open. Three-team bounded disks, disk-backed SSH and storage-first actual
reboot have passed controlled fixtures. New plans include a systemd startup template
that attaches/verifies disks before app startup; final-host installation and
real-challenge validation remain required. Real services/checkers come from authors.

The bundled Practice Store and HTTP probe are diagnostics, not event challenges.

Reset recovery is serialized at the broker. A target-labelled helper is created
stopped, the app is stopped, then the helper starts with source alone writable.
The broker removes the verified helper ID and confirms absence before app restart.
SIGTERM cleanup and next-operation SIGKILL recovery passed controlled live tests;
unknown ownership or uncertain cleanup refuses app recovery. An interrupted reset
may leave partial source until a successful reset. This does not establish
reboot-during-reset or malicious-service network isolation.

New guarded plans add a bridge-level TCP destination allowlist, host INPUT and
IPv6 restrictions, exact rule/identity/priority verification and local-only DNS
upstream. Startup requires the guard before apps start; access checks it again.
A controlled 19-check gVisor fixture passed and restored original host filter/
module state. Final checker/device routes, dynamic DNS and guarded actual reboot
remain separate gates; see [network guard scope](../infra/NETWORK_GUARD.md).
