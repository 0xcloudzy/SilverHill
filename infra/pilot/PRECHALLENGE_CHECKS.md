# Completed pre-challenge checks

These are organizer-only Linux/root fixtures on the existing development host.
They do not deploy participant access, authorize public ingress or start a fleet.
Do not rerun an already-completed prefix automatically.

| Builder | Runner | Latest result |
| --- | --- | --- |
| `build_guarded_reboot.py` | `run_guarded_reboot.py prepare`, then `verify` after one actual reboot | Raw failed at DNS positive control; protected boot/refusal checks passed |
| `build_dns_pilot.py` | `run_dns_pilot.py` | Six focused checks passed; no reboot repeated |
| `build_prechallenge_batch.py` | `run_prechallenge_batch.py` | Eight access and ten submission checks passed |

Builders freeze LF-normalized source and a per-file SHA-256 manifest into a fresh
archive. Archives are ignored by Git and never overwrite an existing run. Verify
the bundle hash before extraction. Keep the frozen archive and exact transcript
privately; redacted reports/lifecycle records belong under `infra/evidence/`.

Every session needs an independently scheduled host poweroff before execution.
Boot testing additionally needs the persistent absolute deadline described in
the guarded runner; an ordinary shutdown schedule alone does not survive reboot.
Its verification/cleanup requires a nearer normal poweroff before removing that
persistent fixture deadline. Never cancel or extend an original test budget to
continue diagnostics.

Use a finite outer command bound and keep report streaming and final shutdown
in the same SSH connection. The focused DNS session used four minutes; the final
batch used five, with two-minute child bounds. A poweroff less than five minutes
away can deny fresh PAM logins. Validate the checksum-framed report with
`infra/capture_report.py` and independently confirm EC2 Stopped afterward.

The batch stops before its next stage if the previous stage fails or cannot
verify cleanup/original containers. Child logs stay root-private. Access uses an
empty agent and fake X11 cookie; no real display, keys or tunnel routes. Submission
uses a fresh network-isolated RAM PostgreSQL database and actual FAUST TCP code;
no existing game database is reset or modified. A missing explicit runtime name
tests refusal without unregistering `runsc` or altering Docker configuration.

Reports retain limitations and failed statuses. See [boot/DNS analysis](../evidence/guarded-boot-dns-20261102-analysis.md)
and [protocol analysis](../evidence/prechallenge-batch-20261102-analysis.md).
New attempts need reviewed fresh state/resource names and a concrete unresolved
question. Real challenges, actual devices/roster, final routes and event load
cannot be certified by repeating these neutral fixtures.
