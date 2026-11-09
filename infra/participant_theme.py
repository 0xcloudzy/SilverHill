"""Opt-in static participant pages; retain the exact public JSON allowlist."""
import copy
import shutil
from pathlib import Path


def apply(configuration, config_directory):
    result = copy.deepcopy(configuration)
    role = result['services']['participant-web']
    required = './config/participant-nginx.conf:/etc/nginx/conf.d/default.conf:ro'
    if role.get('ports') or required not in role.get('volumes', []) \
            or './config/public-proxy.inc:/etc/nginx/conf.d/public-proxy.inc:ro' not in role['volumes']:
        raise ValueError('Expected the private participant proxy, without published ports')
    target = Path(config_directory)/'participant-ui'
    if target.exists() or target.is_symlink():
        raise ValueError('Theme already exists; preserve the current bundle')
    shutil.copytree(Path(__file__).parent/'participant_ui', target)
    shutil.copyfile(target/'nginx.conf', Path(config_directory)/'participant-nginx.conf')
    role['volumes'].append('./config/participant-ui:/srv/participant-ui:ro')
    role['volumes'].append('./config/participant-ui/main.conf:/etc/nginx/nginx.conf:ro')
    return result
