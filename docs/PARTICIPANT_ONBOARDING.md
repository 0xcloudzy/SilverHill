# Team check-in without collecting member details

6 November: `team_packages.py --common-workspace` opts into the new default team
SSH entry and in-shell service controls. Use only after that deployment is
validated. The option is off by default and existing ZIPs/keys stay unchanged.
See [common workspace](COMMON_WORKSPACE.md).

8 November: native two-team SFTP/modern-SCP passed seven checks. New packages
can opt into `--common-workspace --source-transfer` to include local-editor
download, upload, restart and SFTP instructions. Both flags are explicit; old
ZIPs and server permissions remain unchanged. Final VPN/deployment validation
is still required before issuing event packages.

Decision, 3 November: use the existing Unstop team ID/name list. Do not require
pre-event contact, member SSH-key submissions, device forms or individual setup
at the organizer desk.

## Event flow

1. Import the Unstop team ID/name export and freeze the internal team mapping.
   Repeated member rows with the same team ID/name are automatically deduplicated.
2. Reserve up to six distinct VPN profiles per team and generate one shared team
   SSH key. Reserved slots are not assigned devices or running containers.
3. At normal check-in, verify the team against its existing registration and give
   its captain a private download link/QR card. Team ID/name alone cannot download
   credentials; the unguessable team link provides access.
4. Captain downloads the team ZIP and assigns Device01, Device02, etc. to laptops.
   Teammates can reuse the team's download link, but must use different VPN files.
5. Members extract the ZIP, prepare the key permissions with the supplied Windows
   helper or `chmod 600 team-key`, import their assigned profile and follow normal
   SSH instructions. All teammates share one username/key and one environment.

No SSH password, member contact, home IP, MAC address, OS form or public/private
key submission is needed. Counts are useful for capacity planning, but package
generation can reserve six device slots per team without knowing actual laptops.
For 70 teams that is 420 credential slots, not 420 active clients or containers.
The team captain coordinates profile assignment; the organizer handles team
check-in rather than 150 separate device enrollments.

## Prepared tools and private outputs

`infra/team_packages.py` accepts `docs/teams.template.csv` format or custom Unstop
column names. Real output must stay outside the public checkout:

- `teams/teamNNN/`: device VPN profiles, shared SSH key, trusted SSH configuration,
  host identity, instructions and a Windows key-permission helper.
- `portal/packages/`: one ZIP per team.
- `portal/downloads.json`: hashed random download tokens and archive hashes.
- `checkin_cards.csv`: private team links for check-in cards/QR generation.
- `server.wg.conf` and `ssh-public-keys/`: organizer-only enrollment material.
- `allocation.json`: reserved-slot inventory; assigned-device count stays unknown.

`infra/download_portal.py` serves packages only via their private team links. It
binds to loopback, has bounded connections/download sizes, suppresses token-bearing
request logs, refuses changed/unsafe archive paths and exposes no public roster
or directory listing. Links are reusable within each team, not single-use claims.

Tests cover 99 current infrastructure checks, including package generation,
deduplication, token-scoped HTTP downloads and forbidden paths. Synthetic real
WireGuard/SSH keys and a real Windows ZIP/key-permission workflow were tested
locally. The helper needs no administrator rights or execution-policy changes.

## Remaining deployment work

Final Unstop roster packages, printed QR cards, valid HTTPS/domain/reverse-proxy
configuration and venue/load onboarding remain unexecuted. No public onboarding
portal has been deployed. The current Mumbai account restriction must be resolved
before choosing its hosting location.

Mount only `portal/` into the backend; never expose the server VPN key or private
card CSV. Use valid HTTPS before VPN connection, disable proxy access logs on
private-link routes and preserve no-store/no-referrer headers. Do not publish
packages or links in a public repository/common event channel. Deliver the team
card after registration verification.

A leaked shared SSH key affects the whole team and requires team-key rotation.
Revoking a download link does not revoke credentials already downloaded. Test
replacement/revocation before release. Actual active-device capacity, final game
scoring and remaining challenge acceptance gates are separate from this workflow.
