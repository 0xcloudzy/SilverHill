# Persistent public SilverHill website

## Current live result — 11 November 2026

The independent website is installed and externally verified at
http://4.187.169.60:8080/ without the competition VPN. Home and the pre-event
scoreboard both render. The homepage's lower-right Participant guide link is
removed. The scoreboard has no participant login or competition navigation.

The official public schedule is 14 November 2026, 12:00–17:00 IST. Before then,
the scoreboard page explains when rankings open and exposes no standings.
Rehearsal scores cannot be published under the official event's dates.

Installed code/assets: `/opt/silverhill-public-site`.
Published schedule/results: `/var/lib/silverhill-public-site`.
Service: `silverhill-public-site.service`, a dedicated dynamic unprivileged user,
128 MiB memory ceiling, 64 tasks, quarter-core CPU ceiling, read-only filesystem
access and no Docker socket/database credentials. These are limits, not measured
usage or reserved RAM. Host Python's standard library serves only declared routes.

The website has no RuntimeMaxSec or game-end stop command. It remains available
after game services stop and after a disposable rehearsal cleans itself up.
It restarts after process failure/host boot unless the organizer disables it.
The installer does not resize/reboot/shut down the VM or modify cloud rules.

## Azure ingress

The organizer added `SilverHillPublicWeb8080`, TCP destination port 8080, Any
source, Allow. Its initial priority 400 lost to an existing 8080 deny at 330 and
an all-inbound deny at 390. The reviewed correction is priority 290, ahead of
those rules, without changing other entries. External HTTP subsequently returned
200 and the actual pages were browser-verified. This priority issue concerns
public web access; private challenge traffic travels inside WireGuard UDP 51820.

## Required final-event binding

The official game deployment is not installed/linked yet. Once that real event
stage exists, bind its score publisher **before the event starts**:

```bash
sudo python3 -I -B /opt/silverhill-public-site/public_site_install.py link \
  --event-stage /opt/silverhill-events/ACTUAL_INSTALLED_EVENT_NAME
```

Use the actual installed event name, not a rehearsal path or this placeholder.
The binding refuses differing dates and requires root-owned organizer files.
The tested final-cutoff update has been applied to the inactive publisher without
restarting the website; its previous code was backed up. Final source binding is
still required after the real official game stage is installed.

`silverhill-score-publisher.service` is a separate organizer-only process. It
reads only the real native scoreboard through the validated game container.
The public HTTP process receives only sanitized score snapshots and static
assets. Team credentials, flag-ID feed, private checker state, backend/admin
routes and writable endpoints are not public.

During play, snapshots publish every approximately 30 seconds. A delayed source
is visibly labelled; no synthetic scores replace unavailable results. At event
end, the publisher closes submissions/controller/checkers, uses the pinned FAUST
final calculation with the event-end capture timestamp cutoff, and writes one
immutable final snapshot. Late raw capture rows are retained for audit but
excluded from final scoring. A final result cannot be overwritten by a later
publication. The website and final table continue to render even after the game
database/web containers stop.

Finalization is explicit: if real final export fails, the site shows that final
results are pending and retains the last published standings. It does not invent
an empty successful board or silently accept another game's data. Link and final
event acceptance remain release checks; the public homepage being live does not
establish native final-game capacity or a completed player solve.

## Organizer checks and manual shutdown

```bash
sudo systemctl status silverhill-public-site.service --no-pager
sudo journalctl -u silverhill-public-site.service -n 40 --no-pager
curl -fsS http://127.0.0.1:8080/competition/state.json
```

When the organizer wants to take the website down:

```bash
sudo systemctl disable --now silverhill-public-site.service
```

After publisher binding, its separate unit can be inspected or stopped explicitly
as `silverhill-score-publisher.service`. Stopping the website never deletes final
results or changes game/team data. Ordinary restart must reuse the existing
published schedule and snapshots; installation refuses existing paths.

## Executed verification

- Focused HTTP/lifecycle tests: pre-start gate, real score schema, wrong-game
  refusal, immutable finals, unavailable/private paths and read-only methods.
- Real native FAUST template rendered in an isolated local image; browser checked
  unchanged service columns, populated preview rows, absent navigation/login,
  pre-start page, frozen page and homepage footer. Preview scores were synthetic
  and stayed local; they were not installed or published to the real site.
- Real local PostgreSQL/FAUST final calculation, native HTML/JSON export and
  immutable publication passed with synthetic database rows. No challenge
  applications, attacks, public test ports or cloud resources were involved.
- Linux systemd unit validation passed. Initial uploader cache-file failure was
  corrected before authentication; the generated cache was preserved separately.
- Organizer installation returned `public-site-running-on-host`; external HTTP
  and actual public browser checks passed after the Azure rule correction.

Raw receipts/screenshots and local verification records remain under
`infra/private/`; do not publish private bundles, credentials or raw player data.
