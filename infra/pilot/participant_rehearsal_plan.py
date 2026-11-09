"""Strict two-team composition for the private participant integration rehearsal."""
import copy
import re

GAME='10.189.0.0/16'
BACKEND='10.190.0.0/24'
CONTROL='/opt/silverhill/network-state.json'
WORKSPACE='sha256:c5f12e3dd4a73e8954816518f6a5c8b780cc48701d6fe5ec36155a9aa864011d'
MANAGED_VOLUMES={'pgdata':512,'staticfiles':128}


def policy(original,project):
    if not re.fullmatch('silverhill-rehearsal-native-[0-9a-f]{12}',project):raise ValueError('Unexpected integration project')
    if original['network']!='none' or original['network_guard_required'] is not False \
            or set(original['teams'])!={'1','2'} or original.get('architecture')!='arm64' \
            or original.get('workspace_file_transfer_enabled') is not True:
        raise ValueError('Require the accepted two-team source-transfer policy')
    result=copy.deepcopy(original)
    result.update(network=project+'_game',network_guard_required=True,network_state=CONTROL,
        participant_endpoints={'submission':dict(address='10.189.0.10',port=6666),
                               'scoreboard':dict(address='10.189.0.11',port=8080)})
    for team,services in result['teams'].items():
        if set(services)!={'secretbin'}:raise ValueError('Unexpected service mapping')
        services['secretbin'].update(game_address=f'10.189.{team}.2',port=8080)
    return result


def compose(prepared,policy,workspace_config,project,label):
    config=copy.deepcopy(prepared);services=config['services']
    if set(services)!={'db','init','web','participant-web','controller','submission','checker','team1','team2'}:
        raise ValueError('Unexpected accepted game role set')
    # Both bridges are created and verified before installing the guard. Compose
    # must only attach endpoints, never create a later bridge and rewrite hooks.
    config['networks']={'backend':dict(external=True,name=project+'_backend'),
                        'game':dict(external=True,name=policy['network'])}
    for team in (1,2):
        selected=policy['teams'][str(team)]['secretbin'];item=services[f'team{team}']
        if selected['container']!=f'silverhill-team{team:03}-secretbin' \
                or selected['source_volume']!=selected['container']+'-source' \
                or selected['data_volume']!=selected['container']+'-data' \
                or item['image']!=selected['image']:raise ValueError('Canonical service/storage/image identity differs')
        item.update(container_name=selected['container'],dns=['127.0.0.1'],
            networks={'game':dict(ipv4_address=selected['game_address'])},
            labels={label:project,'silverhill.kind':'team-service','silverhill.team':str(team),'silverhill.service':'secretbin'})
        config['volumes'][f't{team}source']=dict(external=True,name=selected['source_volume'])
        config['volumes'][f't{team}data']=dict(external=True,name=selected['data_volume'])
        name=f'silverhill-team{team:03}-workspace'
        workspace=copy.deepcopy(workspace_config['services'][name])
        if workspace['image']!=WORKSPACE or workspace['network_mode']!='none':raise ValueError('Workspace image/network differs')
        workspace['command']=['python','-I','-B','-c','import time;time.sleep(540)']
        workspace['labels'][label]=project
        services[f'workspace{team}']=workspace
    config['volumes'].update(copy.deepcopy(workspace_config['volumes']))
    submission=services['submission'];command=submission['command']
    listen=command.index('--listen')+1;regex=command.index('--teamregex')+1
    if command[listen]!='10.186.0.10:6666' or command[regex]!=r'^10\.186\.(1|2)\.254$':
        raise ValueError('Unexpected submission binding/identity expression')
    command[listen]='10.189.0.10:6666';command[regex]=r'^10\.189\.(1|2)\.254$'
    submission['networks']['game']['ipv4_address']='10.189.0.10'
    services['participant-web']['networks']['game']['ipv4_address']='10.189.0.11'
    checker=services['checker'];needle="--ippattern '10.186.%d.2'"
    if checker['command'][-1].count(needle)!=1:
        raise ValueError('Checker address pattern differs')
    checker['command'][-1]=checker['command'][-1].replace(needle,"--ippattern '10.189.%d.2'")
    checker['networks']={'backend':{},'game':dict(ipv4_address='10.189.0.12')}
    # Every old/redundant source/data volume becomes explicit external storage;
    # only the two platform RAM volumes may be created or removed by the fixture.
    for name,entry in config['volumes'].items():
        if name not in MANAGED_VOLUMES and not entry.get('external'):
            raise ValueError('Unexpected managed integration volume')
    for role,item in services.items():
        if item.get('ports') or item.get('privileged') or item.get('restart')!='no':
            raise ValueError('Unexpected public access/privilege/restart in '+role)
    return config
