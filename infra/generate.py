"""Generate a fresh, isolated FAUST diagnostic deployment, using no external packages."""
import argparse
import base64
import copy
import json
import re
import secrets
import shutil
from pathlib import Path
from roster import MAX_TEAMS, team_count
from platform_images import validate as validate_platform_lock, load as load_platform_lock

APP = 'sha256:4cace38ab0e92b410dd30b9842d689b0474a77c4427f63d4e1ae507ed75b33d4'
POSTGRES = 'sha256:686f8a98bf44847d4c9060d9eb851939fd4e8a56925097679c1cc699c85cde9e'
NGINX = 'sha256:ffd136ccde8154eff64f7ceeb3ba67a1fcb5fe2339eb37ff2f28cb6af502cce8'


def compose(teams, project, port, platform_lock=None):
    team_count(teams)
    lock = validate_platform_lock(platform_lock) if platform_lock is not None else None
    ids = lock['images'] if lock else {'app': APP, 'postgres': POSTGRES, 'nginx': NGINX}
    logging = {'driver': 'json-file', 'options': {'max-size': '5m', 'max-file': '2'}}
    app = dict(image=ids['app'], init=True, restart='unless-stopped', mem_limit='384m',
               pids_limit=128, logging=logging, networks=['backend'])
    web_env = dict(DJANGO_SETTINGS_MODULE='event_settings', PYTHONPATH='/demo:/opt/faust/src',
                   POSTGRES_PASSWORD='${POSTGRES_PASSWORD:?required}',
                   DJANGO_SECRET_KEY='${DJANGO_SECRET_KEY:?required}')
    engine_env = dict(CTF_DBHOST='db', CTF_DBNAME='faustdemo', CTF_DBUSER='faustdemo',
                      CTF_DBPASSWORD='${POSTGRES_PASSWORD:?required}', CTF_LOGLEVEL='WARNING')
    def component(**overrides):
        return dict(copy.deepcopy(app), **overrides)
    healthy_db = {'db': {'condition': 'service_healthy'}}
    health = lambda url: dict(test=['CMD', 'python', '-c',
        f"import urllib.request; urllib.request.urlopen('{url}', timeout=3)"],
        interval='5s', timeout='5s', retries=24)
    services = {
        'db': dict(image=ids['postgres'], environment=dict(POSTGRES_DB='faustdemo',
            POSTGRES_USER='faustdemo', POSTGRES_PASSWORD='${POSTGRES_PASSWORD:?required}'),
            volumes=['pgdata:/var/lib/postgresql/data'], networks=['backend'],
            healthcheck=dict(test=['CMD-SHELL', 'pg_isready -U faustdemo -d faustdemo'],
                             interval='5s', timeout='3s', retries=24),
            restart='unless-stopped', mem_limit='768m', shm_size='128m', logging=logging),
        'init': component(restart='no', profiles=['tools'], environment=web_env,
            volumes=['./config:/demo:ro', 'staticfiles:/srv/static'], depends_on=healthy_db,
            command=['sh', '-ec', 'django-admin migrate auth --noinput; '
                'django-admin migrate --noinput; django-admin collectstatic --noinput --verbosity 0; '
                'python /demo/initialize.py']),
        'web': component(environment=web_env, volumes=['./config:/demo:ro'],
            command=['gunicorn', 'ctf_gameserver.web.wsgi:application', '--bind=0.0.0.0:8000',
                     '--workers=2', '--error-logfile=-'], depends_on=healthy_db,
            healthcheck=health('http://127.0.0.1:8000/admin/login/')),
        'proxy': dict(image=ids['nginx'], ports=[f'127.0.0.1:{port}:80'],
            volumes=['./config/nginx.conf:/etc/nginx/conf.d/default.conf:ro',
                     'staticfiles:/srv/static:ro'], networks=['frontend', 'backend'],
            depends_on={'web': {'condition': 'service_healthy'}}, restart='unless-stopped',
            mem_limit='64m', pids_limit=64, logging=logging),
        'participant-web': dict(image=ids['nginx'], user='101:101', read_only=True,
            cap_drop=['ALL'], security_opt=['no-new-privileges:true'],
            entrypoint=['nginx', '-g', 'daemon off;'],
            volumes=['./config/participant-nginx.conf:/etc/nginx/conf.d/default.conf:ro',
                     './config/public-proxy.inc:/etc/nginx/conf.d/public-proxy.inc:ro',
                     'staticfiles:/srv/static:ro'],
            tmpfs=['/var/cache/nginx:rw,size=16m,mode=1777', '/var/run:rw,size=1m,mode=1777'],
            networks={'backend': {}, 'game': {'ipv4_address': '10.78.0.20'}},
            depends_on={'web': {'condition': 'service_healthy'}}, restart='unless-stopped',
            mem_limit='64m', pids_limit=64, logging=logging),
        'controller': component(environment=engine_env, depends_on=healthy_db,
            command=['ctf-controller', '--metrics-listen', '0.0.0.0:9100'],
            healthcheck=health('http://127.0.0.1:9100/')),
        'submission': component(environment=dict(engine_env,
            CTF_FLAGSECRET='${FAUST_FLAG_SECRET:?required}'),
            depends_on=healthy_db, networks={'backend': {}, 'game': {'ipv4_address': '10.78.0.10'}},
            command=['ctf-submission', '--listen', '10.78.0.10:6666', '--teamregex',
                     r'^10\.78\.(' + '|'.join(map(str, range(1, teams + 1))) + r')\.(?:2|254)$',
                     '--metrics-listen', '0.0.0.0:9100'],
            healthcheck=health('http://127.0.0.1:9100/')),
        'checker': component(environment=dict(engine_env,
            CTF_FLAGSECRET='${FAUST_FLAG_SECRET:?required}'),
            volumes=['./config:/demo:ro'], networks=['backend', 'game'], mem_limit='3g',
            pids_limit=512, depends_on=healthy_db,
            command=['sh', '-ec', 'cp /demo/checker.sudoers /etc/sudoers.d/silverhill; '
                'chmod 0440 /etc/sudoers.d/silverhill; visudo -cf /etc/sudoers >/dev/null; '
                'exec ctf-checkermaster --service practice-store '
                '--checkerscript /opt/faust/examples/checker/example_checker.py '
                "--ippattern '10.78.%d.2' --checkercount 1 --interval 3 --sudouser nobody "
                '--metrics-listen 0.0.0.0:9100'],
            healthcheck=health('http://127.0.0.1:9100/')),
    }
    for number in range(1, teams + 1):
        services[f'team{number}'] = component(user='65534:65534', mem_limit='64m',
            read_only=True, cap_drop=['ALL'], security_opt=['no-new-privileges:true'],
            volumes=['./config/practice_service.py:/demo/practice_service.py:ro'],
            environment={'PYTHONDONTWRITEBYTECODE': '1'},
            command=['python', '-u', '/demo/practice_service.py'],
            networks={'game': {'ipv4_address': f'10.78.{number}.2'}},
            healthcheck=dict(test=['CMD', 'python', '-c', "import socket; "
                "s=socket.create_connection(('127.0.0.1',9999),3); s.sendall(b'XXX\\n'); "
                "assert s.recv(32)==b'INVALID\\n'; s.close()"],
                interval='30s', timeout='5s', retries=6))
    for spec in services.values():
        spec.update(platform='linux/' + (lock['architecture'] if lock else 'amd64'), pull_policy='never')
    return dict(name=project, services=services, volumes={'pgdata': {}, 'staticfiles': {}},
                networks={'backend': {'internal': True}, 'frontend': {},
                          'game': {'internal': True, 'ipam': {'config': [{'subnet': '10.78.0.0/16'}]}}})


def generate(out, teams, port=19091, platform_lock=None, participant_theme=False):
    project = out.name
    if not re.fullmatch(r'silverhill-rehearsal-[a-z0-9-]+', project):
        raise ValueError('Output directory must be named silverhill-rehearsal-<unique-label>')
    team_count(teams)
    if not 1024 <= port <= 65535:
        raise ValueError(f'Use 2..{MAX_TEAMS} teams and a nonprivileged port')
    configuration = compose(teams, project, port, platform_lock)
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    config = out / 'config'
    shutil.copytree(Path(__file__).parent / 'templates', config,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for p in config.iterdir():
        if p.is_file():
            p.chmod(0o644)
    config.chmod(0o755)
    if participant_theme:
        from participant_theme import apply as apply_theme
        configuration = apply_theme(configuration, config)
    manifest = dict(purpose='diagnostic-only', teams=teams, project=project,
                    tick_seconds=120, port=port, pinned_source='4d144510f319bf6f87f6acfcfcb2f9d4bb1bfe39',
                    architecture=platform_lock['architecture'] if platform_lock else 'amd64',
                    images={role: configuration['services'][service]['image'] for role, service in
                            [('app', 'web'), ('postgres', 'db'), ('nginx', 'proxy')]})
    if platform_lock:
        (out/'platform-lock.json').write_text(json.dumps(platform_lock, indent=2)+'\n', encoding='utf-8')
    (config / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (out / 'compose.yaml').write_text(json.dumps(configuration, indent=2) + '\n', encoding='utf-8')
    values = dict(POSTGRES_PASSWORD=secrets.token_urlsafe(32), DJANGO_SECRET_KEY=secrets.token_urlsafe(48),
                  FAUST_FLAG_SECRET=base64.b64encode(secrets.token_bytes(32)).decode())
    env = out / '.env'
    env.write_text(''.join(f'{k}={v}\n' for k, v in values.items()), encoding='utf-8')
    env.chmod(0o600)
    print(json.dumps({'generated': str(out), 'teams': teams, 'project': project,
                      'website': f'http://127.0.0.1:{port}', 'purpose': 'diagnostic-only'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--teams', type=int, default=3)
    parser.add_argument('--port', type=int, default=19091)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--platform-lock', type=Path)
    parser.add_argument('--participant-theme', action='store_true', help='Opt-in read-only static participant pages')
    args = parser.parse_args()
    generate(args.out.expanduser().resolve(), args.teams, args.port,
             load_platform_lock(args.platform_lock) if args.platform_lock else None, args.participant_theme)
