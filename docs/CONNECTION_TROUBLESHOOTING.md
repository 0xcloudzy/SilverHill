# Rehearsal connection review — 11 November 2026

Scope: code/configuration review and neutral connection diagnostics only. The
organizer requested no execution or creation of attack scripts. The supplied
client was read and left unchanged; no record-recovery request was executed.

## What the supplied command establishes

- `10.68.2.7` and `10.68.3.7` do not match this deployment's game range.
- `10.78.2.7` is the declared Team02 BitVault address.
- The local client's default TCP port 8085 matches that service's declared port.
- The second positional argument `1000` is a record locator, not a port.
- The local client constructs an 18-byte request header while the frozen server
  reads a 16-byte header. This is a definite client/server format mismatch.
  No corrected attack implementation is supplied as part of this review.
- The same exception handler reports TCP-connect and response-read timeouts as
  the same generic error. The old output cannot identify which stage failed.
- A correct locator is not established merely by typing 1000. A nonexistent
  record is an application concern, not proof that the network is blocked.

The generated VPN profile routes 10.78.0.0/16; the gateway explicitly permits the
declared service addresses/ports including 10.78.2.7:8085. The bridge guard's
participant chain permits public control endpoints and then the declared game
endpoint chain. Static review found no deliberate 8085 deny in those paths.
This is configuration evidence, not a historical packet trace or proof that the
specific laptop request reached the listener. The session has since expired and
its access keys were retired; those old profiles cannot retest the live service.

SCP/SSH success establishes that the team access endpoint worked. The service
listeners use a separate forwarded path; file transfer success is not complete
challenge connectivity acceptance. The editing workspace has no general network
access, so application clients belong on a VPN-connected participant laptop.

## Neutral check for the next live rehearsal

The revised participant pack contains `check_connection.py`. On the laptop:

```text
python check_connection.py --team 2 --service bit-vault
```

It opens one connection to the declared TCP endpoint, sends zero application
bytes, reports the connection phase/time/error, and closes it. It does not read
records, authenticate to the challenge, test a vulnerability, or submit flags.

- `connected`: route and TCP listener worked at that instant; protocol response
  correctness still needs its separate legitimate checker/author acceptance.
- `TimeoutError`: inspect current VPN handshake/routes, current session timing,
  active service status, and permitted forwarding before blaming application code.
- `ConnectionRefusedError`: inspect whether that service is running/listening.
- Neither outcome should trigger a global firewall disable or broader route.

A simple Windows alternative is `Test-NetConnection 10.78.2.7 -Port 8085` during
an active session. This tests the declared TCP service, not the UDP VPN port.

## Separate public-web timeout

The newly installed public web service was healthy locally, but Azure's existing
priority-330 deny for 8080 and priority-390 all-inbound deny preceded the new
priority-400 allow. The organizer corrected only the new allow to priority 290;
public HTTP then worked. That explains the public website timeout. It does not
retroactively diagnose private 8085 traffic encapsulated inside the VPN.
