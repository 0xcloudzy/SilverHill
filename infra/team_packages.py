"""Prepare private team check-in packages from team IDs/names only; no cloud calls."""
import argparse
import base64
import csv
import hashlib
import ipaddress
import json
import re
import secrets
import shutil
import subprocess
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from roster import MAX_DEVICES, MAX_TEAMS


def teams_from_csv(path, id_column='team_id', name_column='team_name'):
    with Path(path).open(encoding='utf-8-sig',newline='') as source:
        reader=csv.DictReader(source)
        if not {id_column,name_column} <= set(reader.fieldnames or []):
            raise ValueError('Team CSV needs the selected team ID and team name columns')
        teams=[];seen={}
        for row in reader:
            identifier=(row.get(id_column) or '').strip();name=(row.get(name_column) or '').strip()
            if not identifier or not name or len(identifier)>128 or len(name)>200:
                raise ValueError('Missing, duplicate or oversized team ID/name')
            if any(ord(c)<32 for c in identifier+name):raise ValueError('Control characters in team data')
            if identifier in seen:
                if seen[identifier]!=name:raise ValueError('Conflicting names for the same team ID')
                continue
            seen[identifier]=name;teams.append({'number':len(teams)+1,'registration_id':identifier,'name':name})
            if len(teams)>MAX_TEAMS:raise ValueError(f'Use at most {MAX_TEAMS} registered teams')
    if not 2<=len(teams)<=MAX_TEAMS:raise ValueError(f'Use 2..{MAX_TEAMS} distinct registered teams')
    return teams


def wg_keypair(executable):
    private=subprocess.check_output([str(executable),'genkey'],text=True,timeout=10).strip()
    public=subprocess.check_output([str(executable),'pubkey'],input=private+'\n',text=True,timeout=10).strip()
    return private,public


def wg_psk(executable):
    return subprocess.check_output([str(executable),'genpsk'],text=True,timeout=10).strip()


def ssh_keypair(path):
    subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-C','','-f',str(path)],
                   capture_output=True,check=True,timeout=15)
    return path.with_name(path.name+'.pub').read_text(encoding='utf-8').strip()


def key32(value):
    if len(base64.b64decode(value,validate=True))!=32:raise ValueError('Invalid generated WireGuard key')
    return value


def host_key(value):
    parts=value.strip().split()
    if len(parts)<2 or parts[0]!='ssh-ed25519':raise ValueError('Expected trusted Ed25519 SSH host public key')
    data=base64.b64decode(parts[1],validate=True)
    if len(data)!=51 or data[:19]!=b'\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20':
        raise ValueError('Invalid SSH host public-key encoding')
    return ' '.join(parts[:2])


def write_private(path,text):
    with path.open('x',encoding='utf-8',newline='\n') as output:
        path.chmod(0o600);output.write(text)


def safe_csv(value):
    return "'"+value if value.lstrip().startswith(('=','+','-','@')) else value


def generate(csv_path,out,vpn_endpoint,download_origin,ssh_address,ssh_host_key,
             slots=MAX_DEVICES,game_subnet='10.78.0.0/16',wg='wg',id_column='team_id',name_column='team_name',common_workspace=False,
             source_transfer=False):
    if source_transfer and not common_workspace:
        raise ValueError('Source transfer instructions require the validated common-workspace entry')
    teams=teams_from_csv(csv_path,id_column,name_column)
    if type(slots)!=int or not 1<=slots<=MAX_DEVICES:raise ValueError('Reserve 1..6 device slots per team')
    if not re.fullmatch(r'[a-zA-Z0-9.-]+:[0-9]{1,5}',vpn_endpoint) or not 1<=int(vpn_endpoint.rsplit(':',1)[1])<=65535:
        raise ValueError('Supply the approved VPN DNS/IPv4 endpoint and port')
    origin=urlsplit(download_origin)
    if origin.scheme!='https' or not origin.hostname or origin.username or origin.password or origin.path not in ('','/') or origin.query or origin.fragment:
        raise ValueError('Use the HTTPS origin of the approved onboarding website')
    network=ipaddress.IPv4Network(game_subnet)
    if network.prefixlen!=16 or not network.subnet_of(ipaddress.IPv4Network('10.0.0.0/8')) or network.overlaps(ipaddress.IPv4Network('10.79.0.0/16')):
        raise ValueError('Use a separate private /16 game subnet')
    if ipaddress.IPv4Address(ssh_address) not in network:raise ValueError('SSH gateway must be inside the game subnet')
    public_host=host_key(ssh_host_key)
    out=Path(out).resolve()
    repository=Path(__file__).resolve().parents[1]
    if out==repository or repository in out.parents:raise ValueError('Keep real credential packages outside this checkout')
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for name in ('teams','ssh-public-keys','portal','portal/packages'):(out/name).mkdir(mode=0o700)
    server_private,server_public=wg_keypair(wg);key32(server_private);key32(server_public)
    server=f'[Interface]\nPrivateKey = {server_private}\nListenPort = {vpn_endpoint.rsplit(":",1)[1]}\n'
    allocation={'schema_version':1,'allocation_kind':'reserved-device-slots','actual_assigned_devices':None,
                'team_count':len(teams),'slots_per_team':slots,'reserved_slot_count':len(teams)*slots,'teams':[]}
    downloads={'schema_version':1,'downloads':[]};cards=[];publics={server_public}
    for team in teams:
        number=team['number'];folder=out/'teams'/f'team{number:03}';folder.mkdir(mode=0o700)
        ssh_public=host_key(ssh_keypair(folder/'team-key'))
        write_private(out/'ssh-public-keys'/f'silverhill-team{number:03}.pub',ssh_public+'\n')
        members=[]
        for slot in range(1,slots+1):
            private,public=wg_keypair(wg);key32(private);key32(public);psk=key32(wg_psk(wg))
            if public in publics:raise ValueError('Generated VPN device identity repeated')
            publics.add(public);address=f'10.79.{number}.{slot}'
            server+=f'\n[Peer]\nPublicKey = {public}\nPresharedKey = {psk}\nAllowedIPs = {address}/32\n'
            name=f'SilverHill-Team{number:03}-Device{slot:02}.conf'
            config=f'[Interface]\nPrivateKey = {private}\nAddress = {address}/32\nMTU = 1380\n\n[Peer]\nPublicKey = {server_public}\nPresharedKey = {psk}\nEndpoint = {vpn_endpoint}\nAllowedIPs = {network}\nPersistentKeepalive = 25\n'
            write_private(folder/name,config)
            members.append({'slot':slot,'address':address,'public_key':public,'file':name,'assigned':False})
        write_private(folder/'known_hosts','silverhill-event '+public_host+'\n')
        config=f'Host silverhill-team\n    HostName {ssh_address}\n    Port 2222\n    User silverhill-team{number:03}\n    IdentityFile ./team-key\n    UserKnownHostsFile ./known_hosts\n    HostKeyAlias silverhill-event\n    IdentitiesOnly yes\n    StrictHostKeyChecking yes\n    ConnectTimeout 5\n    ServerAliveInterval 5\n    ServerAliveCountMax 2\n'
        write_private(folder/'ssh_config',config)
        prepare=r'''@echo off
setlocal
set "SILVERHILL_KEY_PATH=%~dp0team-key"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; $key=[IO.Path]::GetFullPath($env:SILVERHILL_KEY_PATH); if ([IO.File]::GetAttributes($key) -band [IO.FileAttributes]::ReparsePoint) { throw 'Refusing a linked key file' }; $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User; $old=[IO.File]::GetAccessControl($key); if ($old.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) { throw 'The key must belong to your Windows user' }; $acl=[Security.AccessControl.FileSecurity]::new(); $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false); $rule=[Security.AccessControl.FileSystemAccessRule]::new($sid,[Security.AccessControl.FileSystemRights]::Read,[Security.AccessControl.AccessControlType]::Allow); $acl.AddAccessRule($rule); [IO.File]::SetAccessControl($key,$acl); Write-Host 'Team SSH key prepared for your Windows user.'"
if errorlevel 1 (
 echo Key setup failed. Read the message above.
 if not defined SILVERHILL_NONINTERACTIVE pause
 exit /b 1
)
echo You can now follow START_HERE.md.
if not defined SILVERHILL_NONINTERACTIVE pause
'''
        write_private(folder/'prepare-key.cmd',prepare)
        guide=f'''# SilverHill — Team {number:03}

Registered team: {team['name']} ({team['registration_id']}).

Captain: assign a different DeviceXX VPN file to each connecting laptop. Unused
profiles are spare slots; they do not start more challenge containers. Do not
activate the same VPN file on two laptops. Keep this package inside your team.

1. Install WireGuard, import your assigned `.conf` file and activate it.
2. Extract this ZIP. On Windows, run `prepare-key.cmd` once to make only your
   Windows user able to read this extracted SSH key. It needs no administrator
   access and does not change your PowerShell execution policy. On Linux/macOS,
   run `chmod 600 team-key`. Open a terminal in the extracted folder. Keep
   `team-key`, `ssh_config` and `known_hosts` together. The team SSH key works
   concurrently for teammates; there is no SSH password to collect or type.
3. Read the separately supplied challenge list for the SERVICE slug, then use:

```text
ssh -F ssh_config -t silverhill-team shell SERVICE
ssh -F ssh_config silverhill-team status SERVICE
ssh -F ssh_config silverhill-team restart SERVICE
ssh -F ssh_config silverhill-team reset-source SERVICE
```

Source lives in `/workspace`, persistent application data in `/data`. Source
reset discards source edits and keeps application data. Wait 15 seconds between
restart/reset operations. Disconnect the VPN after the event. All members share
the team's challenge environment.
'''
        if common_workspace:
            guide=guide[:guide.index('3. Read the separately supplied challenge list')]+'''3. Connect to your team's common workspace:

```text
ssh -F ssh_config -t silverhill-team
```

Inside the shell, `pwd` shows `/workspace/challenges`. Use `ls` to see the
challenge folders, `cd SERVICE` to enter one, and `vi server.py` to edit source.
Only your team's source folders are mounted. Applications run separately; the
workspace stays available when they are stopped.

```text
silverhill status SERVICE
silverhill start SERVICE
silverhill stop SERVICE
silverhill restart SERVICE
silverhill logs SERVICE
silverhill reset-source SERVICE
```

Source reset discards edits and preserves the application's separate data. The
shell may briefly pause during reset so edits cannot race the reset. Wait 15
seconds between service changes. Run attacks from your laptop using the approved
VPN target list; this editing workspace has no general network access.
All members share their team's sources, service data and controls. Exit SSH and
deactivate WireGuard after the event.
'''
        if source_transfer:
            guide=guide.replace('and `vi server.py` to edit source.',
                'and optionally use `vi server.py` to edit source. You can also use your own editor as below.')
            guide=guide.replace('shell may briefly pause during reset so edits cannot race the reset.',
                'shell may briefly pause during reset. Close file transfers before resetting source.')
            guide+='''
## Edit files with your own editor

Open a second terminal on your laptop, in this extracted package folder. Keep
WireGuard active. The examples below use SecretBin's `server.py`; for another
challenge, use its folder and filename from the challenge README.

Download a copy:

```text
scp -F ssh_config silverhill-team:secretbin/server.py ./server.py
```

Edit the downloaded `server.py` locally, save it, then upload and restart:

```text
scp -F ssh_config ./server.py silverhill-team:secretbin/server.py
ssh -F ssh_config silverhill-team restart secretbin
```

Check the service status afterward. Wait 15 seconds between service changes.
Uploading changes the running source files; restarting loads your edited code.
Coordinate with teammates so you do not overwrite each other's edits.

You may also use an SFTP client. From this same local terminal:

```text
sftp -F ssh_config silverhill-team
```

At its `sftp>` prompt, use `ls`, `get secretbin/server.py server.py`,
`put server.py secretbin/server.py`, then `bye`. Close it when finished; the
team has two simultaneous file-transfer slots. These share your team's files.
Source reset discards uploaded edits and keeps the application's separate data.
'''
        write_private(folder/'START_HERE.md',guide)
        archive=out/'portal/packages'/f'team{number:03}.zip'
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as destination:
            for file in sorted(folder.iterdir()):
                member=zipfile.ZipInfo(file.name);member.create_system=3
                member.external_attr=0o100600<<16;member.compress_type=zipfile.ZIP_DEFLATED
                destination.writestr(member,file.read_bytes())
        archive.chmod(0o600)
        digest=hashlib.sha256(archive.read_bytes()).hexdigest();token=secrets.token_urlsafe(32)
        downloads['downloads'].append({'team':number,'token_sha256':hashlib.sha256(token.encode()).hexdigest(),
                                      'file':f'packages/team{number:03}.zip','sha256':digest})
        cards.append([str(number),safe_csv(team['registration_id']),safe_csv(team['name']),
                      download_origin.rstrip('/')+'/download/'+token,str(slots)])
        allocation['teams'].append({**team,'devices':members,'shared_team_ssh_public_key':ssh_public})
    write_private(out/'server.wg.conf',server)
    write_private(out/'allocation.json',json.dumps(allocation,indent=2)+'\n')
    write_private(out/'portal/downloads.json',json.dumps(downloads,indent=2)+'\n')
    with (out/'checkin_cards.csv').open('x',encoding='utf-8',newline='') as destination:
        (out/'checkin_cards.csv').chmod(0o600);writer=csv.writer(destination)
        writer.writerow(['internal_team','registration_id','team_name','private_download_url','reserved_device_slots']);writer.writerows(cards)
    return {'teams':len(teams),'reserved_slots':len(teams)*slots,'actual_assigned_devices':None,
            'private_output':str(out),'keys_printed':False,'cloud_actions':False,
            'ssh_entry':'common-workspace' if common_workspace else 'named-service',
            'source_transfer_instructions':source_transfer}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--teams',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--vpn-endpoint',required=True);parser.add_argument('--download-origin',required=True)
    parser.add_argument('--ssh-address',required=True);parser.add_argument('--ssh-host-public-key',type=Path,required=True)
    parser.add_argument('--slots-per-team',type=int,default=MAX_DEVICES);parser.add_argument('--game-subnet',default='10.78.0.0/16')
    parser.add_argument('--wg',default=shutil.which('wg') or 'C:/Program Files/WireGuard/wg.exe')
    parser.add_argument('--id-column',default='team_id');parser.add_argument('--name-column',default='team_name')
    parser.add_argument('--common-workspace',action='store_true',help='Generate common-shell instructions only after that deployment is validated')
    parser.add_argument('--source-transfer',action='store_true',help='Include SFTP/modern-SCP instructions for a validated common-workspace transfer deployment')
    args=parser.parse_args()
    print(json.dumps(generate(args.teams,args.out,args.vpn_endpoint,args.download_origin,args.ssh_address,
        args.ssh_host_public_key.read_text(encoding='utf-8'),args.slots_per_team,args.game_subnet,args.wg,args.id_column,args.name_column,args.common_workspace,args.source_transfer)))
