# Explicit failure behavior

Security, identity, data persistence, flags, scoring and billing/resource decisions
must not substitute guessed values or weakened checks when a dependency fails.
An operation must report its actual failure or uncertainty. A partial result may
be retained as evidence, but must not be presented as a complete success.

- Missing or changed runtime, image, ownership, mount, storage or network identity
  blocks the operation. Never silently switch from gVisor to a weaker runtime,
  invent a healthy status, bypass a guard or turn on participant access to proceed.
- Failed cleanup keeps the overall run failed. Retain the original report and
  uncertain state, and perform only a separately verified targeted recovery.
- After an application is stopped for source reset, a helper failure, timeout or
  interruption must not automatically restart it with potentially partial source.
  Only confirmed helper success followed by successful helper cleanup may restore
  the application's prior running state. A previously stopped app stays stopped.
  Errors still propagate. Native error/timeout/TERM/direct-worker KILL acceptance
  passed; the separate RPC-parent inherited-pipe case B27 subsequently passed too.
- Retry only a known transient operation within explicit bounds. Never blindly
  repeat a mutating operation with an unknown outcome. Report exhausted retries.
- A worker killed by a signal must report its exit status even if it printed
  partial output first. Empty failed-worker output gets an explicit error;
  existing error context is preserved. A failed worker never becomes success.
- Alternative behavior must be an explicit, documented and tested choice. The
  pilot's selected Docker legacy build backend and network-none fixture are
  declared diagnostic choices; a failed build/guard still fails. They are not
  substitutes for successful runtime, routed-network or production acceptance.

The 7 November reset-failure audit changed an older restart-after-failure policy.
Regression tests first reproduced that behavior, then verified no automatic app
restart on helper error/timeout, no restart on uncertain cleanup, and preservation
of normal success/prior-state behavior. Two old tests were updated to enforce the
new requirement rather than retaining their unsafe restart expectation.
The queued targeted recovery archive remains byte-for-byte unchanged; this local
source correction does not patch retained Azure code or establish a native pass.

The later native reset-fault package uses a declared disposable diagnostic prefix
to exercise partial source, error, timeout and interruption paths. These injected
faults are not production behavior. Local worker-error and preparation tests pass;
the subsequent native package also passed its six declared checks with complete
cleanup. The hard-kill case directly owns a production worker; it does not close
B27's RPC-parent inherited-pipe gate, which later passed separately. Accepted recovery/shutdown
archives and their reports remain unchanged.

B27 preparation now detects worker exit independently of pipe EOF. An inherited
pipe after leader exit fails explicitly, including a zero-exit leader. The
collector drains bounded buffered output, stops its owned group before reaping
the waitable leader, and refuses missing wait support or lost ownership. Local
real-process regressions pass; the B27 target-host run also passed with explicit
failure returned in 0.059 seconds and complete source/pause/data recovery/cleanup.
