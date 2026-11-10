# Terminal participant pages

Implemented 10 November 2026. Local verification completed; native Azure trial pending.

## Pages

- `/`: approved Terminal landing page: silver wordmark, green accent, shorter/wider
  hex field fading toward the title, subtle silver waves and the requested quote.
  The quote has no attribution line. The old marketing paragraph is removed.
- `/competition/scoreboard/`: the same colours and monospace styling, backed by
  the existing FAUST scoreboard/status feeds. Rank, total, offense, defense and
  SLA remain engine values. Search, per-service status, refresh timestamps and
  visible feed errors are retained.
- `/guide/`: a dedicated participant guide with a contents list, numbered steps,
  labelled laptop/team-shell commands, service controls, local editing via SCP
  or SFTP, submission instructions, scoring, reset cautions and troubleshooting.

The guide uses `silverhill-team` and SecretBin as examples. Each actual team pack's
`START_HERE.md` remains authoritative for its alias, addresses, key preparation
and submission endpoint. No credentials are embedded in these shared pages.

## Integration

`participant_theme.apply` installs static assets in a new prepared bundle and
changes only the participant proxy's read-only mounts/configuration. The proxy
still has its exact route allowlist and browser security policy. Only `/guide/`
is added as a public page; admin, authentication, configuration paths and writes
remain blocked. No CTFd theme/plugin dependency is required.

The landing and guide do not poll the engine. Only the scoreboard requests the
two existing JSON feeds, every 15 seconds while visible, with a five-second
timeout. Failure leaves old scores explicitly labelled as old, never replaced
by a hardcoded result. All fetched team/service names use text nodes.

New native laptop packages explicitly opt into the Terminal theme before the
participant proxy starts. The original automated combined runner remains opt-in
and old frozen packages are preserved. Native package paths accept only the
explicit additional `participant_ui/` prefix; traversal/nested paths are refused.

Public assets copied from a private, mode-0700 package directory become 0755
directories/0644 files in their new output. The source package stays restricted.
Nginx's existing UID 101, read-only root, two workers, image pin, resource caps and
network assignments are retained.

## Verification

- Relevant Windows Python suite: 81 checks, 75 pass and 6 platform skips.
- Linux permission/asset-install suite: all 4 checks pass, including a source
  package with private permissions and readable public copies.
- Four JavaScript groups pass: no feed polling on static pages, actual backend
  ranking/search, invalid/nonfinite data rejection and empty pre-game results.
- Actual local Nginx: all 10 checkpoints pass, including `/guide/`, private-route
  and write refusals, and unchanged HTTP 503 propagation.
- Actual local FAUST database/web/controller/checker: fresh pre-game JSON accepted;
  a real completed checker round produced two teams in the actual score feed.
  Browser showed later completed rounds and SLA results. No capture/solve inferred.
- Browser: navigation, team search, guide anchors, expanded SFTP instructions and
  visible stale-score error after deliberately stopping only the owned web role
  were observed. Narrow guide page had no horizontal page overflow. Browser
  viewport override reset and tab closed. Captures were clipped by the browser
  preview, so they are retained privately rather than published as release images.
- All owned local test containers/networks/volumes removed; original container
  and image identities retained. No cloud access, image pulls or paid resources.

Evidence: `infra/evidence/terminal-app-20261110.json`,
`infra/evidence/terminal-theme-http-20261110.json`, and
`infra/evidence/terminal-ui-integration-20261110.json`.

## Prepared native trial

Private package: `native-laptop-terminal-20261110-2` in the operational workspace's
`infra/private/` directory. Its archive is 153,025 bytes, with 50 checksummed
members. It preserves the existing images, two-team/SecretBin test scope, 20-minute
participant window and independent 1,500-second worker deadline. It does not
change cloud rules or stop/reboot the shared VM. The original accepted laptop
revision2 and the earlier local Terminal build are retained separately.

Archive SHA-256:

```text
e16e61678245bbce626af05c935f6a53a1f666a4b38e3db52f110c7c12ff06eb
```

Before a native trial, confirm permission and the current laptop public IP, then
use the established restricted UDP rule and operator-run package workflow. Do not
blindly rerun an old start command or reuse retired participant keys. Inspect the
final native cleanup report and remove the temporary cloud rule after testing.

This work accepts the local frontend integration, not the native rollout, a full
participant solve or final event capacity.
