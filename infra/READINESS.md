# SilverHill readiness and remaining inputs

Updated 2 November 2026 IST. The original three-team demo remains separate from the new diagnostic deployments. Treat each evidence item according to its scope.

Event date confirmed: **14 November 2026**. Organizer will operate infrastructure
alone. Keep the remaining 12-day rehearsal window in deployment decisions;
see [orchestration comparison](../docs/orchestration_comparison.md).

Latest registration: **about 70 teams and 144 people**, variable team sizes. Planning headroom: 80 team environments and roughly 200 device identities, adjusted to the final actual roster. Local tooling now supports 80 teams and actual counts of 1..6 devices per team; 73 offline tests passed, including pilot/reporting/reset-diagnostic/resource-probe checks. The actual roster is still needed. No 70-team real-service load test has been authorized or executed. Maintain the detailed [test checklist](../checked_test.md) after every run.

| Area | Current evidence | Remaining gate |
| --- | --- | --- |
| Engine selection | FAUST pinned; earlier AWS capture/scoring passed | Freeze release and final game rules |
| Fresh deployment | New three-team project initialized with separate secrets/data | Fresh-host restore with final images |
| Recovery | Consistent dump, isolated restore, fresh DB/web/static recovery and verified private off-host copy passed | Persistent real-service data restore and final-host rehearsal |
| Scaling | Approved 12-minute run: 300/300 successful checks, zero missing results/restarts/OOM | Real service load and five-hour elapsed run |
| VPN authentication | Real WireGuard handshakes, exact /32 peer identities | Real Windows/macOS/Linux devices and venue Internet |
| Team mapping | All 200 identities passed sequentially; revocation persisted after restart; active test peers still passed | Real external-device concurrency and WAN reconnect tests |
| Network permissions | VPN namespace tests blocked laptops, gateway management, backend and source spoofing | Controlled gVisor egress guard passed 19 checks; final checker/device routes, guarded reboot, dynamic DNS and real-service isolation remain |
| Public endpoint | Private bundles generated; no Internet ingress configured | Review endpoint and ingress rule, then real-device test |
| Defensive access | RAM-backed pilot passed 13 checks; disk-backed SSH passed 19/six resets; real reboot fixture passed seven | Four unsafe-container refusals and reset-fault recovery now exercised; missing-runtime/remaining forwarding cases, real participant devices and real-service compatibility remain |
| Bounded storage | Eight Linux/gVisor disk checks passed: limits, restart/reset/remount, no cleanup errors; 73 local tests pass | Disk-backed SSH passed 19 checks; actual three-team reboot/ordered activation passed seven; remaining: real-service and final-scale recovery |
| Challenges | Author handover complete; diagnostic example retained | Author supplies real services/checkers and restart-safe persistent data |
| AWS quota | Earlier Sydney console check: applied quota 32 Standard On-Demand vCPUs, 2 then utilized | Instance eligibility/availability and final measured allocation |
| Billing | Earlier console observation: Free plan, $120 displayed credits and $0 amount due; actual usage/balance not reconciled | Recheck before launch; retain total Ã¢â€šÂ¹5,000 envelope |
| Venue/runbook | Procedures and open gates recorded | Venue network, backup connectivity, solo-operator procedures and final rehearsal |

## Inputs that determine the final deployment

1. Venue/network availability for the confirmed 14 November event.
2. Final number of services, their protocol/ports/images, persistence and resource measurements.
3. Actual per-team device roster and SSH public keys for the accepted restricted application-user model.
4. A real participant device and connectivity window for the VPN test.

Do not launch the proposed fleet merely because its vCPU total fits quota. Choose placement after service profiles are available. The short diagnostic can establish engine plumbing and expose operational failures; it cannot certify arbitrary challenge services.

## Operational sequence

1. Keep original practice data; generate a fresh project for each isolated diagnostic.
2. Confirm image IDs, free memory/disk and shutdown deadline before starting a bounded run.
3. Record initial and final clock, complete per-tick checks, checker durations, restarts/OOM, scoring duration and storage growth.
4. Test one disposable service outage with automatic restart cleanup; distinguish RECOVERING from retained data.
5. Take a snapshot-consistent dump, verify isolated restore and checksums, then copy backup privately off the host.
6. Stop test gateway before stopping/removing its game network; retain named volumes and evidence.
7. Repeat with final challenge services, defensive access and participant networking before a full five-hour rehearsal.
8. Freeze images, rules, peer assignments, recovery instructions and organizer contacts after the full rehearsal passes.

Current checkpoint: organizer confirms EC2 **Stopped** after downloading the
startup-comparison report on 2 November. Earlier shutdown
timestamps are historical. Keep compute stopped during local preparation; request
approval before another cloud test and establish a fresh shutdown deadline first.
