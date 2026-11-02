# Guarded reboot and DNS containment — 2 November 2026

## Results and provenance

| Run | Raw status | Recorded checks | Scope |
| --- | --- | --- | --- |
| [Guarded boot preparation](guarded-boot-20261102-1-prepare.json) | ready | 3 | Persistent absolute shutdown deadline; three bounded disk-backed gVisor apps |
| [Guarded boot verification](guarded-boot-20261102-1-report.json) | failed | 13 | Actual new boot and guarded startup passed; DNS positive-control assertion failed; cleanup passed |
| [Focused DNS](dns-containment-20261102-1-report.json) | passed | 6 | Corrected independent positive/negative controls, without repeating reboot |

The two boot phases are one actual reboot, not two successful reboot runs. Raw
failed status is preserved. [Boot lifecycle](guarded-boot-lifecycle-20261102-1.json)
and [DNS lifecycle](dns-containment-lifecycle-20261102-1.json) verify exact framed
JSON checksums against the streamed payloads and identify immutable bundle hashes.
Both sessions ended with EC2 Stopped independently observed in the authenticated
console. Original ten development containers were preserved/recovered; cleanup
errors are empty and original filter/module state was restored.

## What protected boot establishes

New plans explicitly enable owned-bridge preparation. Startup checks empty network
identity, attaches existing storage, prepares bridge filtering and verifies/restores
the exact guard before Compose starts apps. An absent module can be loaded only
when other bridge flags do not request filtering. Global filtering stays off in
that case; already-loaded module settings remain unchanged.

The report records a changed Linux boot ID, current-boot preparation metadata,
three retained source/data markers, intended opponent HTTP success and rejection
of listening host SSH. The actual startup command refused missing guard state and
an incomplete owned rule set. Six 64-MiB filesystems totalled 384 MiB. A persistent
absolute poweroff deadline protected the reboot; a nearer ordinary shutdown was
armed before removing that fixture deadline. No new EC2 resource was created.

## Why the first DNS check failed

Its positive reference attempted Docker's embedded resolver through the gVisor
network stack. The expected upstream response did not arrive. A negative result
without a working positive control is inconclusive, so the run correctly failed.
[gVisor's documented DNS limitation](https://gvisor.dev/docs/user_guide/faq/#dns-doesnt-work-on-a-docker-user-defined-bridge-network-including-docker-compose)
explains why Docker's kernel-namespace resolver is not reachable from the isolated
stack. The focused A/B test is consistent with that limitation; it does not
retroactively turn the first raw report into a pass.

## Focused DNS measurement

The controlled responder only accepts synthetic `.invalid` names, returns a
documentation-only address and never recurses. Docker kernel-namespace and gVisor
direct UDP/TCP positive queries all reached it. A separate exact-name host OUTPUT
detector recorded a positive query before its counters were reset to zero.

Negative queries then exercised the protected gVisor app, a separate protected
kernel-namespace resolver reference and direct gVisor upstream requests. No guarded
names reached the responder; all four host escape counters stayed zero. The
reference uses `runc` solely to test Docker's resolver; participant apps remain
`runsc`. No public DNS, real domain or metadata content was requested. Cleanup
removed only owned responder, containers/network, exact detector rules and newly
loaded detector modules; the protected guard was still complete afterward.

## Limits

These are controlled single-host fixtures. Actual venue/client paths, final
checker sources and multi-host routes, arbitrary service protocols, hostile final
service behavior, full load and event duration remain release gates. Use supplied
IP addresses and offline dependencies; Docker service-name resolution is not part
of the author contract.
