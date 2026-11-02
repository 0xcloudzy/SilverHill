# Private access and submission checks — 2 November 2026

[Raw report](prechallenge-batch-20261102-1-report.json): **passed, 18 checks** in
10.56 seconds of remote batch execution. [Lifecycle](prechallenge-batch-lifecycle-20261102-1.json)
records the exact bundle/report checksums, five-minute remote bound, independent
ten-minute poweroff deadline and same-connection final shutdown. EC2 Stopped was
independently verified in the authenticated console.

## Access: eight checks

Three loopback-only authenticated fixture accounts reached their own gVisor apps
as UID 1000. Actual agent and X11 requests reached explicit server-side refusals;
normal broker status still succeeded. X11 used only a synthetic cookie and did
not connect to a real display. Remote Unix-socket forwarding failed before socket
creation. A real TUN request reached the server's explicit rejection and left no
tunnel interfaces. Earlier disk-access evidence already covers forced PTY and
direct/remote TCP forwarding.

Docker rejected an explicitly requested unavailable runtime, created no container
and did not fall back. This test did not unregister installed `runsc` or change
the daemon. Earlier unsafe-container cases separately cover ordinary runtime,
ownership, read-only source, extra bind mounts and changed image identity.

The private listener, empty agent, synthetic accounts/keys, three app containers,
volumes and 64-MiB RAM storage were removed. No runtime installation or Docker
restart occurred. All ten original containers remained running before shutdown.

## Submissions: ten checks

The pinned FAUST implementation ran its actual TCP submission server and source-IP
team matcher against a fresh migrated PostgreSQL database. Two loopback identities
submitted real synthetic signed flags. Results: malformed and invalid signature
`INV`, own-team `OWN`, expired `OLD`, valid opponent `OK`, repeated flag `DUP`.
The second team also accepted its legitimate capture and rejected its own flag.
An unmapped third source was rejected before the normal banner. A database query
confirmed exactly one legitimate capture per team; rejected/duplicate requests
did not create extra captures.

The database used isolated network-namespace RAM storage and was removed with its
worker afterward. Signing material and flag tokens were held in memory and are
not included in the report. No original game database or actual flag was used.

## Limits

This validates protocol handling and real capture uniqueness, not final VPN source
mapping, full game timing/controller concurrency, production throughput or a
complete final-service score pipeline. Real roster keys, external devices, final
routes/services, recovery and full event rehearsal remain open.
