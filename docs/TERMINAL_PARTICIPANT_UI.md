# Terminal participant pages

## 11 November requested simplification

The scoreboard keeps its native score/service columns and totals, while its
navbar and competition tabs (including services/teams/login links) are removed.
The private proxy supplies the existing skin plus a small navigation-removal
script; unused HTML status navigation is no longer routed. The public site
strips navigation from exported native markup and removes dead status-page
links from the native renderer. Participant login is unused: identity for game
access comes from the issued VPN/SSH credentials, not a web login.

The homepage's bottom-right Participant guide link is removed; the existing
Guide/Getting started links remain. The actual public Home and upcoming-scoreboard
pages were browser-verified. Local live/frozen native-table previews were also
verified with synthetic standings; those previews never went to the real site.
See [PUBLIC_WEBSITE.md](PUBLIC_WEBSITE.md) for persistent hosting, official timing,
the immutable final snapshot and the required official-source binding. Older
CSS-only/no-navigation-changes paragraphs below describe the superseded design.

Implemented 10 November 2026. Local verification completed; native Azure trial pending.

## Current design

- `/`: approved Terminal landing page, silver wordmark, green accent, faded hex,
  subtle silver waves and the requested quote without attribution.
- `/competition/scoreboard/`: the original FAUST scoreboard, with a CSS-only
  SilverHill skin. Original service columns, per-service scores, totals,
  navigation, scripts and data-loading behaviour remain unchanged. No added
  summary, search, refresh controls, guide explanation or footer on this page.
- `/guide/`: the separate participant guide: contents, numbered steps, labelled
  laptop/team-shell commands, service controls, SCP/SFTP, submission, scoring,
  resetting source and troubleshooting. It uses pack-specific instructions as
  the authority for aliases, addresses and key preparation.

## Original scoreboard preserved

The proxy passes through the original engine-rendered scoreboard. Nginx adds
one stylesheet link before `</head>`. It does not replace the page or inject
body content or application code. The old custom scoreboard HTML and score-feed
renderer have been removed. Home and Guide use only a small navigation script.

The new stylesheet uses silver headings, the Terminal background and accent,
existing semantic status colours, and faint silver wave lines behind the page.
It does not hide or reorder columns, add explanatory text or change the scoring
formula. Native refresh behaviour is retained; reload the page for new results.

Only the exact local Bootstrap/jQuery/Font Awesome/core scoreboard assets needed
by the original page are served. The broad `/static/` path, admin assets,
configuration files and writes remain blocked. Same-origin fonts are permitted
for the original icons. The remaining browser policy stays restrictive. Asset
copies remain readable by Nginx UID 101 without relaxing the private bundle.

## Verification and scope

- The isolated actual-Nginx test verifies that the proxied scoreboard body is
  byte-identical to the upstream fixture and only the CSS link is added.
- The actual local FAUST test compares the complete themed scoreboard HTML with
  upstream HTML plus that one link, checks its native service/total columns,
  loads every original static dependency and runs a real two-team checker round.
- Browser verified the populated original table, status icons and silver waves;
  no console errors/warnings were observed, and the temporary tab was closed.
- Static-page JavaScript tests check that Home/Guide only mark their navigation
  link and that the native scoreboard is left alone.
- Existing earlier Terminal integration records are retained as history. The
  replacement scoreboard/extra text and its polling logic in those records are
  superseded by this CSS-only correction.
- No Azure/AWS access, new images or paid resources. The private native package
  is prepared but has not been executed on Azure. Participant-solve and event-load
  acceptance remain open.

Current evidence: `infra/evidence/native-scoreboard-proxy-20261110.json` and
`infra/evidence/native-scoreboard-skin-20261110.json`.

## Prepared native trial

For the new **two-challenge** combined trial, use the current private operator
package described in [multi-service rehearsal](MULTI_SERVICE_REHEARSAL.md). Its
seven UI assets are byte-identical to the approved theme below. That native run
is still pending scoped approval; the earlier one-service package is preserved.

For a one-service theme-only trial, private package
`native-laptop-terminal-20261110-4` is preserved. It has 49 hashed payload files
plus their manifest and is 151,433 bytes. Existing
images, service/storage controls, the 20-minute participant window and the
independent 1,500-second worker deadline are retained. It does not change cloud
rules or stop/reboot the shared VM. All earlier frozen packages remain preserved.

Archive SHA-256:

```text
90deef7558d05dc9877ce973d5643eb084ff5d7eb56706320a96e2a7af4f610a
```

A native trial still requires permission and a current laptop IP for the
restricted temporary VPN rule. Use the established operator-run workflow,
inspect cleanup, then remove the temporary rule. Do not reuse retired keys.
