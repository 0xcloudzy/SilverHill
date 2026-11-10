# Next rehearsal: prepared locally, native launch still pending

10 November 2026. No Azure/AWS access or paid resources were used for this work.

Later update: the multi-service builder/native adapter are now implemented and
locally tested, with the approved theme included. Native execution is still
pending approval. See [current two-service handoff](MULTI_SERVICE_REHEARSAL.md).
The preparation-only restrictions below describe the earlier review bundle.

The initial theme preview below is superseded by the approved
Terminal design. See [Terminal integration](TERMINAL_PARTICIPANT_UI.md) for the
current pages, participant guide, actual local engine validation and prepared
native trial package. Do not use the historical preview as the current design.

## What is ready

- An offline multi-challenge input preparer: `infra/rehearsal_prepare.py`.
- A private two-team/two-challenge review bundle in the operational workspace.
  It contains release files, organizer checkers, content hashes, external-volume
  Compose definitions, a disabled access policy and a bounded storage plan.
- An optional participant overview/scoreboard theme, tested through real local
  Nginx with synthetic data. It is not installed in any existing native bundle.
- Existing accepted one-service pilot code, archives and native state are unchanged.

## Two-challenge preparation

The private draft uses fresh teams 3/4. Existing pilot teams 1/2 and their disks
are excluded. Each fresh team has one common source-only workspace, two isolated
application containers and separate source/data storage for each application.
The plan requests eight bounded filesystems, totalling 768 MiB. It creates none.
Application data stays outside the common shell. Checkers remain organizer-only.

Each service has its own pinned image, explicit command, port, checker path and
address pattern. The first service maps to `10.78.<team>.2`; the second maps to
`.3`. These addresses are preparation inputs, not routes currently deployed.
The new ARM image's exported configuration identity must be compared with the
image actually loaded on the native host; Desktop's index identity is not a
substitute for that verification.

The planned session is 60 minutes, with 5 minutes for setup and 3 for cleanup:
a 4,080-second fixture deadline and 30 complete 120-second scoring rounds.
These are recorded inputs. **No watchdog or service has been installed.** The
future native runner must enforce the same budget across every component.

The preparer accepts a roster, service specifications, release/checker input
paths, a platform lock and a pinned common-workspace image. It validates inputs
before making a new output directory and refuses to overwrite existing output.
For the exact schema, see its tests and `--help`. It never runs Docker or calls
a cloud API. All participant/control access remains disabled.

**Do not run `compose up` from the review bundle.** The current native combined
runner is still specific to the accepted single service. Multi-service game,
gateway, initialization, provisioning, cleanup and preflight adapters remain
required before this becomes a runnable native rehearsal.

## Participant pages

The theme uses local HTML/CSS/JavaScript and the existing FAUST endpoints. It
changes presentation only. Backend rank and all offense/defense/SLA/total values
are displayed as received; there is no client-side score formula or mock fallback.
Service names come from the status feed in the engine's service order.

There are no external fonts, scripts, trackers, images or per-participant UI
containers. Each visible page requests two public feeds every 15 seconds, with
a 5-second request timeout. Hidden pages stop polling. Failed requests show a
clear error; earlier results, if present, are explicitly marked as old.

The proxy permits only the exact participant routes and two exact static assets.
Admin/login/config paths, directory browsing and JSON writes stay blocked.
The browser policy disallows third-party content, framing and form submission.
The proxy runs as its existing non-root user with two workers. Its existing
resource ceiling is retained. One local sample measured 3.023 MiB and 3 processes
under a 64 MiB test cap; this is neither a peak nor event-capacity evidence.

Opt in only when generating a **new local diagnostic bundle**:

```powershell
python infra/generate.py --teams 2 --out .\infra\generated\silverhill-rehearsal-theme-review --participant-theme
```

The default generator and all already-frozen native packages keep the old theme.
Applying the new theme to the future native bundle needs a newly reviewed package.

![Local overview with synthetic preview teams](images/participant-overview-20261110.png)

## Verification

- Python: 55 relevant tests executed, 54 passed, 1 platform skip. Includes existing
  generation, native composition, enrollment and platform portability regressions.
- JavaScript: 3 groups pass, including malformed/nonfinite scores, duplicate IDs,
  service-array mismatch, backend ranking, filtering and an empty pre-game board.
- Real local Nginx: 9 checkpoints pass for pages/assets/JSON routes, restrictive
  browser policy, blocked private routes/writes and an actual upstream 503.
- Browser: overview/scoreboard navigation, case-insensitive search and empty search
  verified. At a narrow viewport, the table scrolls within its container and the
  page itself has no horizontal overflow. A forced 503 visibly retained old scores
  with an error instead of claiming that the feed was current.
- Owned test containers and network removed; original container/image identities
  unchanged. Browser tab closed and temporary viewport override reset.

## What follows

1. Finish and locally test the multi-service native adapter and independent cleanup.
2. Obtain scoped permission before accessing Azure. Inspect current free disk,
   image identities and existing mounts. Import/verify the new native image.
3. Prepare only the new bounded team 3/4 filesystems, preserving the old pilot.
4. Run native two-service application/checker/source-transfer acceptance.
5. Run a longer laptop rehearsal: real participant solve, accepted submission,
   visible scoreboard change, defensive patch and later legitimate checks.

Connection/traffic budgets, durability/recovery and full fleet capacity on the
final hardware remain separate acceptance gates. This local work closes none of
those native or event-load gates.
