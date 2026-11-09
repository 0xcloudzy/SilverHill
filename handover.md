## Current checkpoint - 9 November 2026

Use checked_test.md and docs/PROJECT_LAYOUT_AND_CLEANUP.md for current state.
Private combined native integration passed; the external laptop basic flow
worked and ended with clean cleanup. Intended participant capture/scoring/patch
acceptance remains open. The deployment target is Azure; old AWS-only details
below are historical. Local obsolete packages were reversibly archived; server
cleanup is pending inventory. Preserve all 46 old shared-VM containers/images.

## Historical handoff

# SilverHill: challenge-author and infrastructure handover

Prepared 1 November 2026 IST; author contract refreshed 2 November. Forward the self-contained [Challenge Author Guide](challenges/CHALLENGE_AUTHOR_GUIDE.md) or its [PDF](challenges/SilverHill_Challenge_Author_Guide.pdf) to authors. Those specify the current runtime, source/data layout and deliverables. Read `decisions.md` and `tech.md` for the living project record. Challenge implementation belongs to the organizer/other author; infrastructure work continues here. This document contains no credentials or live flags.

## Event and established work

SilverHill is a five-hour, in-person attack–defence CTF on 14 November 2026, currently about 70 teams and 144 participants with variable team sizes. Infrastructure reimbursement ceiling is ₹5,000. Final service count and real-service compatibility remain open. The accepted participant model is application UID/GID 1000 with restricted source/log/restart/reset access. AWS is the provider; college servers are excluded. Do not revive the old college-hosting plan.

One AWS development instance exists in Sydney: Ubuntu 24.04, m7i-flex.large, 2 vCPUs, 8 GiB RAM, 30 GiB gp3. Project `/home/ubuntu/ad-ctf/silverhill-dev`, Compose project `silverhill-dev`. Docker/Compose run on the server; the Windows organizer laptop uses SSH and browser access. Website binds server-loopback 9090, forwarded to laptop 19090. Preserve the host shutdown timer and verify the changing EC2 public address after restart.

FAUST Gameserver is selected and pinned to `4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39`; saved image `ad-faust-demo:4d14451`. The restored three-team diagnostic demonstrated fresh flag placement, checker results, manual capture and scoreboard changes on AWS. Database restore and checksums passed. The old Practice Store is an unauthenticated, in-memory key/value example, useful only to diagnose engine plumbing. It is not fairly patchable and loses historical flags on restart.

No 50-team capacity guarantee, final participant VPN, patching portal, public HTTPS website or production multi-host fleet was established by that demo. Proposed fleet/quota/cost entries are planning assumptions, not provisioned capacity.

## What a real A/D service must deliver

Each team receives the same initial vulnerable source/image, with separate persistent data. A participant must be able to repair their own application while legitimate users and organizer checks continue working. Authentication and ownership must exist before an ownership-check vulnerability makes sense. Never make the intended repair depend on recognizing checker IP addresses, secret checker headers or hardcoded flag formats.

For each service provide:

1. Service source, reproducible build, frozen dependencies and startup command.
2. Protocol/API and legitimate functionality specification; document which fields and operations must remain compatible after patches.
3. Persistent-data location, UID/GID, expected disk growth, resource measurements and a tested restart/redeploy procedure.
4. FAUST checker source plus all checker dependencies. Keep checker state and secrets on the organizer side.
5. Organizer-only intended vulnerability explanation, reference test, corrective patch and acceptance evidence. Keep these out of participant downloads.
6. Backup/restore instructions and a release manifest with checksums/image identifiers.

SilverNotes was an example proposal: accounts, private notes and a missing ownership check. It has not been selected as an implemented or final challenge. Authors may choose a different service while preserving the contract below.

## FAUST checker contract

Use the pinned `ctf_gameserver.checkerlib.BaseChecker`. Implement `place_flag(tick)`, `check_service()` and `check_flag(tick)`, returning `checkerlib.CheckResult` values. Start via `checkerlib.run_check(YourChecker)`; execution receives target IP, team network number and tick.

- Obtain the current or historical flag using `get_flag(tick, flagstore=0)`; do not generate unrelated tokens in the service or checker.
- Place and retrieve through the same participant-facing application protocol as ordinary users. Do not read service files or databases over organizer SSH.
- Save per-tick account credentials/object IDs using `store_state(key, data)` and retrieve them with `load_state(key)`. State is scoped to the service/team and lives in FAUST, not the target filesystem.
- Publish a non-secret locator with `set_flagid(string, flagstore=0)` when finding the flag would otherwise require guessing an unbounded object ID. Never publish passwords, session tokens or flag contents as flag IDs.
- Use independent, unpredictable credentials; make placement retry-safe so a partial run does not permanently lose access. The checker must not identify itself through a public username prefix that participants can selectively allowlist.
- Set explicit network timeouts, bound response sizes and validate shapes/content. Target responses are untrusted. Never deserialize target-controlled pickle or execute target-supplied code in the checker.
- Return DOWN for connection/service unavailability, FAULTY for broken promised functionality, FLAG_NOT_FOUND for missing/wrong flag data. Do not turn every error into OK. Distinguish protocol errors from organizer bugs.
- Test legitimate operations with non-flag content and realistic alternate inputs. A correct patch must pass. Avoid checking that the intended vulnerability remains present.
- Keep raw flags, passwords and session tokens out of routine logs; the upstream example logs flags and is unsuitable as the real checker's logging template.

Pinned checkerlib checks the current tick and five prior ticks. Its runner can classify missing historical flags as RECOVERING. This creates a persistence requirement across code updates/restarts. **The model's `Currently unused` help text is stale:** `checker/database.py` reads `valid_ticks`, and `checker/master.py` uses it to generate expiration at `contest_start + (tick + valid_ticks) * tick_duration`. With five valid ticks and 120-second rounds, a tick's flag expires at the start of tick+5 (ten minutes after its tick started). Submission checks that signed timestamp. Verification accepts the exact expiration instant and rejects later instants. Freeze the value before play; changing it can change regenerated flag contents and break retrieval of flags already stored.

Published flag identifiers are in **`/competition/teams.json`**, under `flag_ids`, grouped by service, team and flagstore. The pinned web view publishes completed ticks only, with up to a 60-second cache. There is no dedicated `/competition/flag_ids` route in this checkout. Plan discovery and tests around that publication delay.

## Deployment interface for authors

Submit a nonprivileged container/image with a fixed internal service port and documented writable data directory. Prefer read-only application filesystem with a separate persistent data volume; no Docker socket, host networking, privileged mode, broad host mounts or AWS credentials. Drop capabilities, restrict PIDs/memory/CPU and use the tested runtime isolation selected by the infrastructure team. Container limits alone do not establish isolation for arbitrary hostile source patches.

The checker connects to a predictable per-team game address; the network number is separate from the Django user primary key. Current practice uses 10.77.11/12/13.2:9999; the new isolated diagnostic uses 10.78.<team>.2:9999. Treat final addressing and ports as configuration, not challenge assumptions. No challenge should require public outbound Internet access during play.

Current three-team demo stores flag submissions at 10.77.0.10:6666 and identifies the submitting team from the connection source. Preserve distinct source-to-team mapping through VPN/routing/NAT. The new rehearsal accepts both diagnostic service addresses ending .2 and the proposed per-team VPN translation addresses ending .254; this is not yet the final event ACL.

## Acceptance evidence required from authors

- Fresh install: legitimate account/data workflows and flag placement/retrieval pass.
- Vulnerable release: the intended data-access failure is reproducible on an organizer-owned, isolated target.
- Repaired release: that reference test fails while legitimate operations/checker continue passing.
- Upgrade/restart: old credentials and all flags in the required lookback remain retrievable; patching code does not wipe data.
- Multiple teams: separate data and identical initial releases; no shared database credentials or volumes.
- Failure: checker detects a stopped process, broken API and deleted/wrong flag data correctly.
- Resource rehearsal: record actual CPU, resident memory, storage growth, request/checker latency and late-game behaviour with realistic data. Do not extrapolate from the toy store.

Provide versions, exact test commands, redacted pass/fail results and any untested assumptions. Challenge count and exceptional runtime requirements must be settled before committing the fleet budget or announcing participant instructions; host-root access is outside the accepted model.

## Authoritative references in this workspace

`research/sources/faust/examples/checker/example_checker.py`; `src/ctf_gameserver/checkerlib/lib.py`; `checker/master.py`; `lib/flag.py`; `submission/submission.py`; `web/scoring/models.py` within that pinned checkout. `infra/README.md` describes new diagnostic tooling. Read implementation before relying on an old chat explanation.
