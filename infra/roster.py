"""Shared enrollment bounds; device counts describe actual enrollment, not reserved seats."""
import json
import re
from pathlib import Path

MAX_TEAMS = 250
MAX_DEVICES = 6


def team_count(value):
    if type(value) is not int or not 2 <= value <= MAX_TEAMS:
        raise ValueError(f'Use 2..{MAX_TEAMS} teams')
    return value


def normalize(rows):
    if not isinstance(rows, list):
        raise ValueError('Roster teams must be a list')
    team_count(len(rows))
    counts = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'team', 'devices'}:
            raise ValueError('Each roster row needs exactly team and devices')
        number, devices = row['team'], row['devices']
        if type(number) is not int or not 1 <= number <= MAX_TEAMS or number in counts:
            raise ValueError('Duplicate or invalid team number')
        if type(devices) is not int or not 1 <= devices <= MAX_DEVICES:
            raise ValueError(f'Use 1..{MAX_DEVICES} actual devices per team')
        counts[number] = devices
    if sorted(counts) != list(range(1, len(rows) + 1)):
        raise ValueError('Internal team numbers must be consecutive, starting at 1')
    return dict(sorted(counts.items()))


def load(path):
    document = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(document, dict) or set(document) != {'teams'}:
        raise ValueError('Roster must contain exactly a teams list')
    return normalize(document['teams'])


def uniform(teams, devices):
    team_count(teams)
    return normalize([{'team': number, 'devices': devices} for number in range(1, teams + 1)])


def gateway_namespace(value):
    match = re.fullmatch(r'sh-gateway-([0-9]+)', value)
    if not match or str(team_count(int(match[1]))) != match[1]:
        raise ValueError('Unexpected gateway namespace')
    return value
