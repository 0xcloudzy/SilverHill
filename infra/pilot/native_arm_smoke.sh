#!/usr/bin/env bash
# One disposable, networkless native gVisor check. No host runtime changes.
set -euo pipefail
umask 077
mode=basic
if [[ $# == 1 && $1 == --secretbin ]]; then
    mode=secretbin
elif [[ $# != 0 ]]; then
    echo 'Use: native_arm_smoke.sh [--secretbin]'; exit 1
fi
[[ $(uname -m) == aarch64 ]] || { echo 'STOP: native ARM64 host required'; exit 1; }
sudo -v
docker_local() { timeout --kill-after=5s 20s sudo /usr/bin/docker --host unix:///var/run/docker.sock "$@"; }
[[ -z $(docker_local ps -q) ]] || { echo 'STOP: running containers found; nothing changed'; exit 1; }
mkdir -p "$HOME/silverhill/reports"
work=$(mktemp -d "$HOME/silverhill/reports/native-arm-smoke-XXXXXXXX")
exec > >(tee "$work/output.log") 2>&1
echo "Report directory: $work"
image='busybox:1.37@sha256:d82c2ab94640ded77cf76514ce6a84870761105058a4a9e51b05a8a79be97a6c'
if [[ $mode == secretbin ]]; then
    image='sha256:cd070b40d2d86aba2ff94a61dac99ae426809828c023fdeedf5c643a06a14d57'
    facts=$(docker_local image inspect --format '{{.Id}} {{.Os}} {{.Architecture}} {{.Config.User}} {{json .Config.Volumes}}' "$image")
    [[ "$facts" == "$image linux arm64 1000:1000 null" ]] || { echo 'STOP: service image metadata differs'; exit 1; }
fi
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
        if [[ $result != 0 ]]; then
            docker_local inspect --format 'Running={{.State.Running}} OOMKilled={{.State.OOMKilled}} ExitCode={{.State.ExitCode}}' "$id"
            docker_local logs --tail 25 "$id"
        fi
        timeout 30s sudo /usr/bin/docker --host unix:///var/run/docker.sock rm -f "$id" || result=1
    done
    docker_local ps -aq --no-trunc | sort > "$work/after.ids"
    if ! cmp -s "$work/before.ids" "$work/after.ids" || [[ -n $(docker_local ps -q) ]]; then
        echo 'FAIL: original stopped-container inventory was not preserved'; result=1
    fi
    if [[ $result == 0 ]]; then
        echo "PASS: native ARM64/runsc $mode smoke test; fixture removed; original containers preserved and stopped."
    else
        echo 'FAIL: smoke test or cleanup failed; share output before continuing.'
    fi
    echo "Saved output: $work/output.log"
    exit "$result"
}
trap cleanup EXIT
if [[ $mode == secretbin ]]; then
    # Temporary, size-bounded data only. This step does not test restart persistence.
    cid=$(timeout 45s sudo /usr/bin/docker --host unix:///var/run/docker.sock create \
        --name "$name" --label "silverhill.arm-smoke=$token" --pull never \
        --platform linux/arm64 --runtime runsc --network none --read-only --cap-drop ALL \
        --security-opt no-new-privileges:true --user 1000:1000 --memory 128m --cpus 0.25 \
        --pids-limit 64 --restart no --init \
        --tmpfs /data:rw,nosuid,nodev,noexec,size=16m,uid=1000,gid=1000,mode=0700 \
        --tmpfs /tmp:rw,nosuid,nodev,noexec,size=16m,uid=1000,gid=1000,mode=0700 \
        --log-driver json-file --log-opt max-size=1m --log-opt max-file=1 "$image")
    settings=$(docker_local inspect --format '{{.HostConfig.Runtime}} {{.HostConfig.NetworkMode}} {{.Config.User}} {{.HostConfig.ReadonlyRootfs}} {{.HostConfig.Privileged}}' "$cid")
    [[ "$settings" == 'runsc none 1000:1000 true false' ]]
    echo "Verified runtime/network/user/read-only/privileged: $settings"
    docker_local start "$cid"
    timeout --signal=TERM --kill-after=10s 70s sudo /usr/bin/docker --host unix:///var/run/docker.sock \
        exec -i --user 1000:1000 "$cid" python -I - <<'PY'
import json
import os
import secrets
import time
import urllib.error
import urllib.request

if os.getuid() != 1000:
    raise RuntimeError('Unexpected user')
client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(method, path, data=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token: headers['Authorization'] = 'Bearer '+token
    req = urllib.request.Request('http://127.0.0.1:8080'+path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers, method=method)
    with client.open(req, timeout=8) as response:
        raw = response.read(4097)
        if len(raw)>4096: raise RuntimeError('Response exceeds bound')
        return response.status, json.loads(raw)

deadline = time.monotonic()+35
while True:
    try:
        if request('GET', '/health') != (200, {'status':'ok'}):
            raise RuntimeError('Unexpected health response')
        break
    except urllib.error.URLError:
        if time.monotonic()>=deadline: raise RuntimeError('Service startup deadline')
        time.sleep(.2)
print('PASS: SecretBin health under native ARM64/runsc', flush=True)
credentials = {'username':'smoke_'+secrets.token_hex(8), 'password':secrets.token_hex(16)}
if request('POST', '/api/register', credentials)[0]!=201: raise RuntimeError('Register failed')
status, data = request('POST', '/api/login', credentials)
if status!=200: raise RuntimeError('Login failed')
token = data['token']; marker = 'synthetic-native-smoke-'+secrets.token_hex(8)
status, data = request('POST', '/api/paste', {'content':marker}, token)
if status!=201 or type(data.get('id')) is not int: raise RuntimeError('Create failed')
status, data = request('GET', '/api/paste/'+str(data['id']), token=token)
if status!=200 or data.get('content')!=marker: raise RuntimeError('Own-data read failed')
print('PASS: synthetic own-account register/login/write/read and SQLite access', flush=True)
if os.path.exists('/var/run/docker.sock'): raise RuntimeError('Unexpected Docker socket')
try:
    with open('/silverhill-root-write-check', 'x'): pass
except OSError:
    pass
else:
    raise RuntimeError('Root filesystem was writable')
print('PASS: UID1000, read-only root and no Docker socket', flush=True)
PY
    state=$(docker_local inspect --format '{{.State.Running}} {{.State.OOMKilled}} {{.RestartCount}}' "$cid")
    [[ "$state" == 'true false 0' ]]
    echo 'Scope: temporary data only; persistent volumes, common workspace, checker and VPN remain separate.'
    exit 0
fi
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
