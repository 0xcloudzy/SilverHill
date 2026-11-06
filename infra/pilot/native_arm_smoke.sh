#!/usr/bin/env bash
# One disposable, networkless native gVisor check. No host runtime changes.
set -euo pipefail
umask 077
[[ $(uname -m) == aarch64 ]] || { echo 'STOP: native ARM64 host required'; exit 1; }
sudo -v
docker_local() { timeout --kill-after=5s 20s sudo /usr/bin/docker --host unix:///var/run/docker.sock "$@"; }
[[ -z $(docker_local ps -q) ]] || { echo 'STOP: running containers found; nothing changed'; exit 1; }
mkdir -p "$HOME/silverhill/reports"
work=$(mktemp -d "$HOME/silverhill/reports/native-arm-smoke-XXXXXXXX")
exec > >(tee "$work/output.log") 2>&1
echo "Report directory: $work"
image='busybox:1.37@sha256:d82c2ab94640ded77cf76514ce6a84870761105058a4a9e51b05a8a79be97a6c'
token=$(cat /proc/sys/kernel/random/uuid)
name="silverhill-arm-smoke-$token"
docker_local ps -aq --no-trunc | sort > "$work/before.ids"
cleanup() {
    result=$?
    trap - EXIT
    set +e
    owned=$(timeout 20s sudo /usr/bin/docker --host unix:///var/run/docker.sock ps -aq --no-trunc \
        --filter "label=silverhill.arm-smoke=$token")
    if [[ $? != 0 ]]; then
        echo 'FAIL: cleanup could not query Docker; preserve report and request review'; exit 1
    fi
    for id in $owned; do
        identity=$(docker_local inspect --format '{{.Name}} {{index .Config.Labels "silverhill.arm-smoke"}}' "$id")
        if [[ "$identity" != "/$name $token" ]]; then
            echo 'FAIL: unexpected fixture identity; refusing removal'; result=1; continue
        fi
        timeout 30s sudo /usr/bin/docker --host unix:///var/run/docker.sock rm -f "$id" || result=1
    done
    docker_local ps -aq --no-trunc | sort > "$work/after.ids"
    if ! cmp -s "$work/before.ids" "$work/after.ids" || [[ -n $(docker_local ps -q) ]]; then
        echo 'FAIL: original stopped-container inventory was not preserved'; result=1
    fi
    if [[ $result == 0 ]]; then
        echo 'PASS: native ARM64/runsc smoke test; fixture removed; original containers preserved and stopped.'
    else
        echo 'FAIL: smoke test or cleanup failed; share output before continuing.'
    fi
    echo "Saved output: $work/output.log"
    exit "$result"
}
trap cleanup EXIT
timeout 120s sudo /usr/bin/docker --host unix:///var/run/docker.sock pull --platform linux/arm64 "$image"
cid=$(timeout 45s sudo /usr/bin/docker --host unix:///var/run/docker.sock create \
    --name "$name" --label "silverhill.arm-smoke=$token" --pull never \
    --platform linux/arm64 --runtime runsc --network none --read-only --cap-drop ALL \
    --security-opt no-new-privileges:true --user 1000:1000 --memory 128m --cpus 0.25 \
    --pids-limit 64 "$image" sh -c '
set -eu
test "$(id -u)" = 1000
test "$(uname -m)" = aarch64
id
uname -m
cat /proc/version
test ! -S /var/run/docker.sock
if touch /silverhill-write-check 2>/dev/null; then
    echo "FAIL: root filesystem was writable"; exit 1
fi
echo "PASS: non-root execution, read-only root and no Docker socket"
')
docker_local inspect --format 'Runtime={{.HostConfig.Runtime}} Network={{.HostConfig.NetworkMode}} User={{.Config.User}}' "$cid"
timeout --signal=TERM --kill-after=10s 60s sudo /usr/bin/docker --host unix:///var/run/docker.sock start --attach "$cid"
[[ $(docker_local inspect --format '{{.State.ExitCode}}' "$cid") == 0 ]]
