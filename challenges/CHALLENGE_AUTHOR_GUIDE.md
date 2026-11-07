# SilverHill - Challenge Author Guide

Author-facing integration contract | Version 1.0 | 2 November 2026

For the 14 November 2026 attack-defence CTF: approximately 70 teams / 144 participants, five hours. This guide is self-contained and can be forwarded to challenge authors. It contains no infrastructure credentials, live flags or challenge solutions.

## 1. Start here: what you are building

Build a network service that every team receives in the same initially vulnerable form. Each team can edit and restart its own copy, exploit opponents' copies and submit stolen flags. Organizer checkers regularly exercise legitimate functionality and place/retrieve flags through the public application protocol.

Your service must support a fair repair: the intended patch blocks the exploit while ordinary users, older stored data and checker operations continue to work. A service that only lets everyone read every stored value, with no legitimate authorization distinction, is unsuitable for an ownership-check challenge.

Before full implementation, send the organizer a short proposal: service name, legitimate functionality, intended vulnerability and repair, language/runtime, TCP port, dependencies, persistent-data design and rough resource requirements. The organizer will confirm fit. Authors build challenges and checkers; the infrastructure team handles deployment, routing, team access and scoring integration.

**Deliver:** service source and image, an independently supplied starter-source directory, FAUST checker, protocol documentation, resource profile, organizer-only exploit/patch, and acceptance-test results. Section 9 provides the complete handoff layout.

### Decisions already made

| Item | Contract |
| --- | --- |
| Hosting | AWS Linux/amd64 hosts; Docker Compose per host; gVisor `runsc` for team services |
| Team environments | Separate container and source/data volumes for each team/service; current generator supports up to six distinct services (updated 7 November) |
| Application identity | UID 1000, GID 1000; no participant host-root or Docker access |
| Filesystem | Read-only image root; writable `/workspace`, `/data` and a small temporary `/tmp` |
| Network service | Start with one ordinary TCP listener, port 1024-65535, bound to `0.0.0.0` |
| Game engine | FAUST pinned to `4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39` |
| Patching | Source editing inside the application container; logs, status, bounded restart and restore-starter commands |

Final service count, exact resource allocations, round settings, addresses and access endpoints still need release confirmation. Multiple containers, companion databases, extra ports, UDP, special privileges or unusual runtime requirements need organizer agreement before authors depend on them.

## 2. Infrastructure and connections

```architecture
Participant laptop -> WireGuard gateway -> Own and opponent challenge services
Participant laptop -> WireGuard gateway -> Flag submission and public scoreboard
Participant laptop -> Restricted SSH broker -> Own application container only
FAUST checker workers -> Declared challenge port -> Each team's service copy
FAUST checker workers / submission / scoreboard -> Private game database
Each team/service container -> Own /workspace and own /data volumes
```

The diagram describes the target architecture. Basic engine/VPN/access plumbing and three-team storage pilots have been tested. Final public VPN access, cross-host routes, storage-aware SSH, host-reboot recovery and 70-team real-challenge capacity are not yet certified.

| Connection | Purpose and boundary |
| --- | --- |
| Participant to own service | Normal application requests plus restricted management of that team's container |
| Participant to opponent service | Intended network attacks through the published challenge protocol |
| Checker to service | Place/retrieve flags and verify normal functionality, using the same API as users |
| Participant to submission server | Submit captured flags; the engine identifies the submitting team and scores them |
| Engine to private database | Game state, checker state and scores; authors and challenge containers do not receive these credentials |

Authors do not implement the VPN, submission server, scoreboard or scoring formula. Do not make your application depend on reaching those systems, host management, cloud metadata or participant laptops. Do not require outbound Internet during play. Addresses and team numbers come from infrastructure/checker configuration, never a hardcoded public IP.

The current address-plan example is `10.78.<team>.2` for the first service and `.3` for a second service. This is illustrative, not an endpoint to deploy against now. Existing diagnostic VPN rules allow the toy TCP service on port 9999; they do not automatically authorize a new manifest port. The infrastructure team must register each declared port and final route before integration testing.

### Participant management interface

Example service slug `notes` and team 7:

```text
ssh -t silverhill-team007@ACCESS_HOST shell notes
ssh silverhill-team007@ACCESS_HOST logs notes
ssh silverhill-team007@ACCESS_HOST status notes
ssh silverhill-team007@ACCESS_HOST restart notes
ssh silverhill-team007@ACCESS_HOST reset-source notes
```

These are the intended interface, not current public login details. The broker maps authenticated identity to a fixed team/service. Participants cannot choose arbitrary containers or host commands. SFTP and host SSH forwarding are not part of the editing interface. Include `/bin/sh` and a practical way to edit source; include a compiler/build tools if your repair workflow needs them. Restarts/resets currently have a 15-second cooldown.

## 3. Container, source and data requirements

### Runtime contract

- Supply a Linux/amd64 OCI/Docker image and a reproducible Dockerfile with pinned dependencies. Freeze the base-image digest for release; a development tag is not a release identifier.
- The process must start in the foreground as UID/GID `1000:1000`, without `sudo`, package installation, Internet downloads or a writable image root. Handle SIGTERM and release database/file handles cleanly.
- Bind the declared nonprivileged TCP port to `0.0.0.0`. Binding only `127.0.0.1` inside the container makes the service unreachable to external checkers. HTTP is fine; other ordinary TCP protocols are possible with a documented client.
- Use a simple explicit argument list as the startup command. Avoid an image ENTRYPOINT that ignores/reinterprets that command. Do not declare extra Docker volumes or require custom host mounts.
- No privileged mode, Docker socket, host networking/PID namespace, devices, kernel modules, nested containers, systemd inside the container or host firewall changes. Do not require participant-controlled host administration.
- Test the exact image with gVisor. Language support alone does not prove compatibility for a particular library or syscall. Discuss raw networking, unusual native features or large thread pools early.

### Paths and reset behaviour

| Path | What belongs there | Lifecycle |
| --- | --- | --- |
| `/workspace` | All application source/assets that participants must patch | Writable; `reset-source` deletes edits and restores the frozen starter |
| `/data` | Database, uploads, accounts, stored flags and application keys needed after restart | Writable; preserved during ordinary restart and source reset |
| `/tmp` | Disposable small temporary files | 16 MiB; `nosuid,noexec`; not persistent or a place to run compiled output |
| `/opt`, `/usr`, image root | Preinstalled runtime, libraries and tools | Read-only during play; participant edits cannot modify these |

**Important:** mounting `/workspace` hides that path's image contents. Supply a separate `release/` starter directory; do not assume a Dockerfile COPY alone initializes the mounted source. The organizer seeds the source volume before first startup.

Frozen starter files must be ordinary files/directories, without symlinks, devices or sockets. Reset assigns UID/GID 1000 and normalizes directories/executable files to 0755 and other files to 0644. Keep runtime dependencies outside the replaceable source tree when practical, and verify imports after the source mount. Compiled services must provide a realistic offline patch/rebuild path; `/tmp` cannot execute binaries.

First-start initialization must be idempotent: create missing schema/directories, but never wipe an existing database or regenerate a key needed to read old data. Persist such keys under `/data` rather than generating new ones on every restart. Avoid destructive schema changes during a patch. Use durable transactions/atomic writes and document backup/restore and corruption handling.

The service must treat flags as opaque strings and preserve them exactly, including punctuation. Do not infer authorization, special-case users or change behaviour based on a flag prefix, checker IP, header or username pattern. Keep raw flags, credentials and tokens out of routine logs and participant-facing debug endpoints unless their disclosure is part of the intended, repairable flaw.

### Resources: measured requirements are required

| Resource | Current preparation setting | Author action |
| --- | --- | --- |
| CPU / RAM | Per-service configurable; example 0.25 CPU / 128 MiB. Generator accepts 0.05-2 CPU and 32-1024 MiB | Submit idle/peak measurements; accepted parser ranges are not a capacity promise |
| PID/thread accounting | Finite current container ceiling of 64 | Test real startup, workers and concurrent requests under gVisor |
| Source / data disk | Provisional defaults 64 MiB / 128 MiB, each a separate bounded filesystem | Report release size, growth, uploads and five-hour needs; larger limits require sizing review |
| File count | Provisional 4,096 inodes per filesystem | Estimate files/directories, caches and database side files |
| Temporary space / logs | `/tmp` 16 MiB; container stdout/stderr rotates at 5 MiB x 2 | Bound uploads, caches and logs; handle disk-full errors without destroying old data |

The disk pilot used smaller test settings: 64 MiB per filesystem and 512 inodes. Those are test limits, not the agreed author budget. Limits are applied outside the sandbox; do not assume they map one-to-one to application-visible thread counts.

The supported default is one self-contained application container per team/service. An embedded database can fit that model. A separate PostgreSQL/Redis sidecar, shared database or external managed service is not automatically provisioned; propose it first. Never use the game engine's database for challenge application data.

## 4. Fair vulnerability and repair design

A good reference flow is: a normal user creates a private object; the checker acts as an ordinary account and stores a flag in its own object; an opponent uses the intended application flaw to read it; the owner patches the authorization bug; legitimate owners still read their data and the checker stays OK.

For example, an ownership flaw can allow a logged-in user to fetch another user's note by identifier. A repair checks `object.owner_id == authenticated_user.id`. This is an illustration, not a required challenge theme or a supplied implementation.

- Define legitimate operations before writing the checker. Specify registration/login, ownership, reading/writing, input bounds and expected errors as applicable.
- The checker must verify meaningful functionality, not only that a port opens or one magic flag request succeeds. Use ordinary non-flag content and independent accounts as well.
- Keep a deterministic organizer-owned exploit target and a reference patch. Test both against the same API contract; do not require preserving the vulnerability to earn availability points.
- Avoid a repair that means shutting down the service, deleting other users' data, blocking every read or allowing only checker traffic. Returning a fixed canned response is not normal functionality.
- If a public object/user identifier is needed to locate targets, publish a non-secret flag ID through FAUST. Do not require guessing an enormous random space or distributing secret credentials as discovery hints.
- Preserve identical initial vulnerable releases across teams and separate per-team state. Intended attacks target application services, not infrastructure management or other participants' devices.

## 5. FAUST checker integration

Write a Python checker against the pinned engine's `ctf_gameserver.checkerlib`. Service language is independent of checker language. The checker runs on organizer infrastructure, outside the team's container. Pin and deliver its third-party dependencies too.

Implement these methods on `checkerlib.BaseChecker` and call `checkerlib.run_check(YourChecker)`:

| Method | Responsibility |
| --- | --- |
| `place_flag(self, tick)` | Obtain the engine flag; create/use an ordinary app account; store the flag through the public API; save retrieval state |
| `check_service(self)` | Verify meaningful normal behaviour with non-flag content, permissions and expected errors |
| `check_flag(self, tick)` | Use saved state for that tick and retrieve/compare the exact historical flag via the same legitimate API |

Use `self.ip` as the supplied target address and `self.team` as the team's network number. The latter is not a Django user ID. Keep the service port configurable/documented. Never read team files using SSH, Docker exec, host mounts or the database as a checker shortcut.

Essential library calls:

```python
flag = checkerlib.get_flag(tick, flagstore=0)
checkerlib.store_state(f"tick:{tick}",
    {"user": user, "password": password, "object_id": object_id})
state = checkerlib.load_state(f"tick:{tick}")
checkerlib.set_flagid(str(object_id), flagstore=0)  # only a public locator
```

This is an API illustration, not a complete checker. The state key must include the tick when retaining per-tick accounts/object IDs. State is scoped to the current service and team, but not automatically to your chosen tick. `load_state` returns `None` for a missing key. Use simple state values; do not deserialize application-supplied pickle or execute target-controlled data.

Flags come from `get_flag`; the service does not generate game flags or receive the engine signing secret. Start with one flag store, index 0; additional stores need agreement. Placement must tolerate retries after a partial run: choose/save credentials and request identifiers so an accepted first attempt can be recovered instead of orphaned. Use unpredictable independent credentials and normal application paths.

### Result meanings and timeouts

| Result | Use |
| --- | --- |
| `OK` | Required operation/functionality and exact flag checks succeeded |
| `DOWN` | Network/service unavailable or expected connection failure |
| `FAULTY` | Reachable service violates promised functionality/protocol |
| `FLAG_NOT_FOUND` | Required flag is absent, inaccessible through its legitimate account or incorrect |
| `RECOVERING` | The pinned library can aggregate this when an older flag is missing; it is not a success substitute |

Return enum values, not their names as strings. Do not catch every exception and return OK. Treat a checker bug as a bug to fix. Apply explicit connection/read deadlines, maximum response sizes and bounded retry counts. Aim for fast successful checks; send measured complete-check latency and request counts. The organizer will set the final runner budget after profiling. Do not rely on the default socket timeout as a whole-run deadline.

### Historical flags and discovery

The pinned checker library checks the current tick and up to five earlier ticks. Missing older flags can produce RECOVERING. Maintain data across patches/restarts; retaining all event data is the simplest default until an approved retention policy says otherwise.

Current diagnostic settings use 120-second rounds and `valid_ticks=5`. A flag placed for tick t expires at the start of t+5, ten minutes after tick t begins. The checker's five-tick lookback and submission expiry are different mechanisms. Final round/expiry settings will be frozen by the organizer; do not hardcode a ten-minute deletion timer into the service. At five hours / 120 seconds there are roughly 150 placement ticks per team per flag store, before extra normal-functionality data.

Non-secret flag IDs are published at `/competition/teams.json`, under `flag_ids` by service, team and flag store. In the pinned implementation only completed ticks are published, with up to a 60-second cache; publication also requires registration to be closed. Do not assume immediate current-tick discovery or a `/competition/flag_ids` endpoint. Keep credentials and actual flags out of flag IDs; `set_flagid` has a small string-size limit, so use a compact ASCII locator (at most 200 characters).

## 6. Suggested package and local development

Keep participant material separate from organizer-only material:

```text
notes/
  service/
    Dockerfile
    requirements.lock           # or equivalent locked build dependencies
    release/                    # frozen editable starter source/assets
      server.py
    README.md                   # start/API/data/patch instructions
  checker/
    checker.py
    requirements.lock
    README.md
  private-author-material/      # never include in participant release/image
    vulnerability.md
    exploit.py
    reference.patch
    acceptance-results.md
  resource-profile.md
  integration-request.json
  SHA256SUMS
```

Do not publish organizer-only solutions/checkers in a participant image or public release. Send those privately to the organizer. Supply either a reachable immutable registry image reference or an exported image archive privately, plus its checksum and build instructions. Infrastructure resolves the loaded local image ID; a registry manifest digest and Docker's local image ID are not interchangeable.

### Illustrative Python service Dockerfile

```dockerfile
# Development example; freeze an approved base-image digest for release.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV DATA_DIR=/data PORT=8080 HOST=0.0.0.0
COPY requirements.lock /opt/requirements.lock
RUN pip install --no-cache-dir --require-hashes -r /opt/requirements.lock
WORKDIR /workspace
COPY --chown=1000:1000 release/ /workspace/
USER 1000:1000
EXPOSE 8080
CMD ["python", "/workspace/server.py"]
```

Your server must actually use the declared path/port and documented initialization rules. Include a valid hash-locked dependency file; an empty one is fine for a standard-library-only service. This Dockerfile is a packaging illustration, not a built or validated challenge. Other languages are welcome if they meet the same runtime/editing contract.

For local development, create separate source/data directories owned by UID/GID 1000 on the Linux test host; populate source from `release/`. Run on localhost/trusted private test networks. A normal Docker smoke test can start development, but cannot certify gVisor compatibility or the organizer's bounded storage.

With the pinned FAUST source made available as `FAUST_SRC` (the directory containing `ctf_gameserver`), a checker can be exercised locally in its prepared Python environment:

```sh
PYTHONPATH="$FAUST_SRC" python checker/checker.py TARGET_IP TEAM_NET_NUMBER TICK
```

Use an actual local target address, a positive team network number and ticks 0, 1, 2 and onward. The local checker uses dummy flags and a local per-team state file; keep that working directory private. A successful process exit alone is not acceptance: verify the printed `Check result: OK`, flag retrieval and failure classifications. Final validation must also use the real engine runner/state transport; local dummy flags are not live submission tokens.

## 7. Information to send before integration

Use this request shape as a checklist. It is author metadata, not a file passed directly to the strict deployment generator:

```json
{
  "name": "Notes",
  "slug": "notes",
  "architecture": "linux/amd64",
  "protocol": "tcp/http",
  "port": 8080,
  "command": ["python", "/workspace/server.py"],
  "source_directory": "service/release",
  "persistent_paths": ["/data"],
  "image_reference": "SUPPLY_IMMUTABLE_REFERENCE_OR_PRIVATE_ARCHIVE",
  "checker_entrypoint": "checker/checker.py",
  "idle_memory_mib": "MEASURE",
  "peak_memory_mib": "MEASURE",
  "peak_cpu": "MEASURE",
  "source_size_mib": "MEASURE",
  "five_hour_data_mib": "MEASURE",
  "five_hour_file_count": "MEASURE",
  "startup_seconds": "MEASURE",
  "complete_checker_p95_seconds": "MEASURE",
  "special_requirements": []
}
```

Also provide readiness/health behaviour, SIGTERM handling, environment variables and their defaults, migrations, backup/restore commands, expected upload/concurrency limits, checker request counts and any functionality the checker treats as mandatory. Runtime secrets must be initialized/persisted safely or arranged privately with infrastructure; do not bake shared secrets into every team's image.

For clarity, the infrastructure generator's separate manifest currently accepts exactly these fields per service:

```json
{
  "services": [{
    "slug": "notes",
    "image": "REPLACE_WITH_LOADED_LOCAL_SHA256_IMAGE_ID",
    "command": ["python", "/workspace/server.py"],
    "port": 8080,
    "memory_mib": 128,
    "cpus": 0.25
  }]
}
```

This is a template, not executable deployment configuration: infrastructure replaces the image placeholder with a loaded `sha256:` plus 64-hex-character local image ID. Extra manifest fields, custom runtime environment injection and sidecar definitions are not implemented by this schema. Tell the organizer about such needs rather than silently adding keys. Exposing a port in the Dockerfile does not configure VPN/firewall routing.

## 8. Required acceptance tests

Provide actual commands and observed results for each test. Mark untested items explicitly; a Dockerfile or static source review is not runtime evidence.

| Test | Required result |
| --- | --- |
| Fresh start | Empty `/data` initializes as UID 1000 with read-only image root; declared port becomes usable |
| Normal functionality | Independent users can complete promised workflows; negative authorization/input cases behave correctly |
| Unpatched challenge | Intended exploit retrieves an organizer-owned victim's flag through the declared protocol |
| Correct repair | Same exploit fails, while legitimate users and the checker still work |
| Checker history | Place/retrieve distinct current and earlier-tick flags; do not overwrite credentials/state on later ticks |
| Persistence | Existing accounts, flags, content and required keys survive process/container restart and source patch deployment |
| Source reset | Frozen starter is restored; application data remains intact; old legitimate credentials/flags still work |
| Multi-team separation | Two copies with separate source/data volumes cannot read each other's data through accidental shared storage |
| Failure reporting | Stopped service is DOWN; broken promised behaviour is FAULTY; deleted/wrong flags are detected |
| Resource pressure | Bound uploads/requests/files; document full-disk, memory and concurrency behaviour without wiping old data |
| gVisor and patch workflow | Exact release image works under the stated restrictions; participants can edit/rebuild/restart without host privileges |
| Offline runtime | Startup and normal functionality do not require Internet downloads or external accounts/APIs |

Author testing comes first. Infrastructure then repeats integration under the actual engine, access controls, storage, network and final load. Host-reboot recovery and event-scale rehearsal remain infrastructure release gates; authors must still design their service to preserve data through them.

## 9. Handoff and ownership

Send the organizer: (1) the proposal/integration request; (2) service repository/release and locked dependencies; (3) starter `release/` tree; (4) immutable image/export and checksums; (5) checker plus dependencies; (6) legitimate API/patching documentation; (7) measured resource report; (8) private intended exploit, explanation and reference patch; (9) acceptance-test evidence and open issues. Never send cloud credentials or production signing secrets with the challenge package.

| Author owns | Infrastructure team owns |
| --- | --- |
| Application correctness, intended flaw/repair and protocol | AWS hosts, runtime isolation, routing and VPN |
| Correct checker and its dependency/runtime requirements | Engine scheduling, flag issuance, submission and scoring |
| Persistence design, migration and backup/restore requirements | Per-team volumes, source seeding/reset, access broker and backup execution |
| Reference exploit/patch and realistic resource measurements | Integration approval, final budgets, load/recovery rehearsal and deployment |

The fastest start is a small, complete, repairable service with one declared port and durable `/data`, accompanied by its checker. Raise unsupported requirements early so infrastructure can assess them before authors invest in an incompatible design.

## 10. References and status

This guide was checked against SilverHill's workspace generator, access broker, source-reset helper, storage implementation and pinned FAUST source. Three-team SSH/reset and disk-limit/remount pilots passed. Full disk-aware SSH, host reboot, final public/multi-host networking and real-challenge capacity are still open; this document is an integration contract, not a claim that the final fleet is deployed.

- Pinned FAUST checker API: https://github.com/fausecteam/ctf-gameserver/blob/4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39/src/ctf_gameserver/checkerlib/lib.py
- Pinned flag-ID publication: https://github.com/fausecteam/ctf-gameserver/blob/4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39/src/ctf_gameserver/web/scoring/views.py
- gVisor application compatibility: https://gvisor.dev/docs/user_guide/compatibility/
- Docker volume/mount behaviour: https://docs.docker.com/engine/storage/volumes/
