#!/usr/bin/env bash
# One approved 12-minute diagnostic; always stop this project's containers afterward.
set -euo pipefail
infra=/home/ubuntu/ad-ctf/silverhill-infra-20261101/infra
project=/home/ubuntu/ad-ctf/silverhill-rehearsal-50d
report=/home/ubuntu/ad-ctf/silverhill-infra-20261101/50d-final-report.json
cleanup() {
    if [ -f "$project/compose.yaml" ]; then
        sudo -n docker compose --project-directory "$project" -f "$project/compose.yaml" \
            stop --timeout 5 </dev/null >/dev/null 2>&1 || true
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

test ! -e "$project"
# Remove only the stopped preceding diagnostic's containers/networks; retain its volumes.
sudo -n docker compose --project-directory /home/ubuntu/ad-ctf/silverhill-rehearsal-50c \
    -f /home/ubuntu/ad-ctf/silverhill-rehearsal-50c/compose.yaml down </dev/null >/dev/null 2>&1
python3 "$infra/generate.py" --teams 50 --out "$project" </dev/null
sudo -n docker compose --project-directory "$project" -f "$project/compose.yaml" \
    up -d --wait db </dev/null >/dev/null 2>&1
sudo -n docker compose --project-directory "$project" -f "$project/compose.yaml" \
    run --rm init </dev/null >/dev/null 2>&1
sudo -n docker compose --project-directory "$project" -f "$project/compose.yaml" \
    up -d --wait </dev/null >/dev/null 2>&1
sudo -n docker compose --project-directory "$project" -f "$project/compose.yaml" \
    exec -T --interactive=false web python /demo/start_game.py --minutes 12 </dev/null
sudo -n python3 "$infra/monitor.py" --project-dir "$project" --minutes 13 --interval 30 </dev/null
sudo -n python3 "$infra/final_report.py" --project-dir "$project" --output "$report" </dev/null
sudo -n python3 "$infra/operate.py" --project-dir "$project" backup </dev/null
sudo -n chown ubuntu:ubuntu "$report"
sudo -n chmod 600 "$report"
echo 'Bounded diagnostic finished; stopping only its temporary containers.'
