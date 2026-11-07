"""Image assembly smoke checks, executed by BuildKit; not native-host acceptance."""
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

import argon2
import django
import psycopg2
from PIL import Image

if platform.machine() not in ('aarch64', 'arm64') or sys.version_info[:3] != (3, 13, 17):
    raise RuntimeError('Expected the frozen ARM64 Python runtime')
if django.get_version() != '5.2.18' or psycopg2.__version__.split()[0] != '2.9.13':
    raise RuntimeError('Database/web dependency versions changed')

hasher = argon2.PasswordHasher(time_cost=1, memory_cost=8192, parallelism=1)
if not hasher.verify(hasher.hash('synthetic-image-build-probe'), 'synthetic-image-build-probe'):
    raise RuntimeError('Native password-hashing module failed')
if Image.new('RGB', (2, 2)).size != (2, 2):
    raise RuntimeError('Native image module failed')

for command in ('ctf-controller', 'ctf-submission', 'ctf-checkermaster', 'gunicorn'):
    subprocess.run([command, '--help'], capture_output=True, check=True, timeout=25)
subprocess.run(['sudo', '-V'], capture_output=True, check=True, timeout=10)
if not os.access('/opt/faust/examples/checker/example_checker.py', os.X_OK):
    raise RuntimeError('Example checker entry point is not executable')
web = Path('/opt/faust/src/ctf_gameserver/web')
for relative in ('static/ext/jquery.min.js', 'static/ext/bootstrap/css/bootstrap.min.css',
                 'static/ext/fontawesome-free/css/all.min.css', 'registration/countries.csv'):
    if not (web / relative).is_file() or not (web / relative).stat().st_size:
        raise RuntimeError('Frozen public web asset missing: ' + relative)
if len(list(web.glob('*/migrations/0001_*.py'))) < 4:
    raise RuntimeError('Previously accepted database schema is incomplete')
print(json.dumps({'status': 'passed-image-assembly-smoke', 'architecture': platform.machine(),
                  'native_host_acceptance': False, 'entry_points_checked': 4,
                  'binary_password_database_image_modules': True,
                  'existing_schema_and_web_assets': True}))
