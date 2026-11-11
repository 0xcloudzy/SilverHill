# Rehearsal connection review — 11 November 2026

Scope: code/configuration review and neutral connection diagnostics only. The
organizer requested no execution or creation of attack scripts. The supplied
client was read and left unchanged; no record-recovery request was executed.

## What the supplied command establishes

- `10.68.2.7` and `10.68.3.7` do not match this deployment's game range.
- `10.78.2.7` is the declared Team02 BitVault address.
- The local client's default TCP port 8085 matches that service's declared port.
- The second positional argument `1000` is a record locator, not a port.
- The earlier review recorded a header-width mismatch. That observation is
  superseded for the current client: the file was modified at 13:31:04 UTC on
  11 November, and its current `>HHHH8s` header is 16 bytes, matching the frozen
  server. Do not apply the earlier header warning to this version. No attack
  implementation was executed, written or modified by the assistant.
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

## Fresh run observations — 11 November

The fresh run's own-team and opponent BitVault TCP checks connected in 38 ms
and 45 ms respectively, sending zero application bytes. The organizer later
reported an application reply with status 2 for slot 1000. In the frozen BitVault
server, status 2 on a read means the requested record is absent. That attempt
therefore reached the application; it is not another observed network timeout.
Do not infer that an arbitrary slot or data from an older disposable session
exists in this fresh database. A successful capture/score change is not proven
by a connection or a not-found response.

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

## Per-service checker and placement verification — 19:10 IST

Read-only live status history showed 60 OK results in each of ticks 3 through 7:
ten teams for each of ArchiveRoom, BitVault, ByteCalc, KVS-Net, SecretBin and
TelemetryHub. The participant metadata feed published six locators per team for
every service at this snapshot. Team02 BitVault's published locators did not
include the user-tried 1000, 1003 or 1004. No flag values were read or printed.

The frozen BitVault checker generates a random 32-bit slot per stored team/tick
state. It writes a flag, reads it back, publishes that slot with set_flagid, then
runs service and current/historical flag checks. The common checker runner only
reports OK if those stages pass. Tick 4 therefore does not imply slot 1004.
The live evidence supports successful placement/retrieval; it does not indicate
that placement is absent or an infrastructure failure caused these responses.

The participant metadata feed is available over VPN at
http://10.78.0.20:8080/competition/teams.json. It contains locators, not secret
flags, and publishes completed-round metadata. The official public site blocks
this feed. The source guide and future pack builder now explain its location;
the immutable running rehearsal package and installed public site were not
changed during this verification. No attack was run or modified.
