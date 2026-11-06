# Local Docker startup recovery, 5 November 2026

6 November: the same startup socket error recurred. Preserving the two exact
runtime directories under new timestamped names again recovered Engine 29.1.2.
This remains a workaround; the cause of failed socket cleanup on this PC is not
established. No upgrade, factory reset or security-setting change was made.

The Windows Docker Desktop backend failed before exposing its Linux engine.
Its log identified an inaccessible leftover `Docker/run/dockerInference` socket;
after that was cleared, startup reached the same problem with
`docker-secrets-engine/engine.sock`. This was not an Azure problem or a failed
SecretBin application. Similar reports exist in the
[Docker issue tracker](https://github.com/docker/desktop-feedback/issues/460).

The normal Desktop start/stop commands could not recover the failed backend.
After confirming the engine was unavailable, only Docker Desktop's own failed
processes were stopped. The two exact runtime directories were renamed to
timestamped `*-stale-*` siblings, preserving their contents. Desktop recreated
its runtime sockets and started Linux Engine 29.1.2 successfully.

No factory reset, reinstall, image/volume pruning, data-disk deletion, WSL
unregister, global WSL shutdown or Windows security change was performed.
Saved images and volumes remained present. Previously configured containers
resumed according to their existing restart policies. An unrelated old CTFd
Nginx container was restarting after startup; its application configuration was
not altered during this repair.

Verification: the engine answered version/container/image queries; a bounded
non-root, read-only, no-network Python container executed; both the old service
image and a freshly rebuilt amd64 service passed six container/checker/patch/
persistence checkpoints with no cleanup errors. Existing running containers
were preserved by those trials.

This repairs this observed startup failure; it is not a fix to Docker Desktop's
underlying Windows socket implementation. If it recurs, inspect the fresh error
first. Never apply this procedure to a working engine, rename other directories,
delete the Docker data disk or factory-reset the installation. A reboot may need
to be scheduled if a future stale object cannot be recovered safely.
