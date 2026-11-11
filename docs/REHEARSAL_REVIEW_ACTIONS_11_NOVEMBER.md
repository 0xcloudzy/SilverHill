# Rehearsal review actions — 11 November 2026

Requested scope: infrastructure and interface review. Do not run the supplied
attack, create an attack script or solve a challenge during this work.

- [x] Review laptop timeouts: verify target range, default port, client/server
  framing, VPN routes, gateway endpoint rules and session expiry. Distinguish
  evidence from hypotheses; use neutral connectivity tests only.
- [x] Add a bounded participant connection check and explain where commands run.
- [x] Remove the scoreboard's entire navigation, including empty services/teams
  links and participant login. Preserve its scoring columns and underlying values.
- [x] Remove the bottom-right Participant guide link from the homepage.
- [x] Prepare a public website which stays running until manually stopped,
  independent of disposable rehearsals and game-service timers.
- [x] Keep rankings unavailable before the official CTF; publish real live
  results during play and retain a frozen final board after the event.
- [x] Measure smaller fixed source/data storage and update budget calculations
  from the actual plan. Preserve old stores and frozen delivery packages.
- [x] Record external SCP download/upload and deployment of the reviewed
  ArchiveRoom patch as user-confirmed observations.
- [x] Run focused local verification, document results, and prepare a concrete
  deployment package. Actual public hosting needs the organizer's authenticated
  VM terminal and an Azure HTTP ingress rule; do not claim it is live from a
  locally generated package.

Executed outcome: public website installed and externally/browser verified at
http://4.187.169.60:8080/. Azure's initial allow priority 400 lost to existing
denies at 330/390; changing only that allow to 290 resolved access. The tested
final-score timestamp cutoff update was subsequently installed without a website
restart. No gameplay or attack request was started by this work.

The **8+8 MiB** journaled profile passed local UID1000 write/full-disk recovery,
inode exhaustion/recovery and remount retention. The next retained friends
package is `friends-rehearsal-120-20261111-5`: 960 MiB team stores + 576 MiB shared
platform = 1536 MiB (1.5 GiB), locally validated, not native-executed.

Remaining release acceptance (do not confuse these with completed source work):

- [ ] Run the neutral application-endpoint connection check from actual laptops
  during the next active rehearsal; the historical timeout stage is unknown.
- [ ] Validate the new 8+8 profile under the actual native combined workload.
- [ ] Bind the real official event to the public publisher before 14 November
  12:00 IST, then verify live/final results under final-roster load. Rehearsal
  dates are deliberately rejected. Instructions: [PUBLIC_WEBSITE.md](PUBLIC_WEBSITE.md).

User confirmed public web access, and that the timeouts occurred on the
VPN-connected Windows laptop. First two targets used 10.68 rather than 10.78;
later targets used the correct 10.78.2.7 address. The supplied client defaults to
TCP 8085; its second positional argument is a record locator, not the port.
The earlier header-width observation is superseded for the client inspected
after its 13:31:04 UTC modification: its header is now 16 bytes and matches the
frozen server. The current user-reported status-2 response means the requested
slot was absent, not a TCP timeout. No attack was executed by the assistant. Because one
exception handler reports both connect and receive timeouts identically, the
historical failure cannot be attributed to routing alone. SSH/SCP success proves
the access endpoint worked, not that every application endpoint was reachable.
