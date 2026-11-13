# SilverHill participant quick start

Event window: **14 November 2026, 12:00–17:00 IST**. Check-in/setup time and final
rules will be announced separately. Use the service list and access pack issued
for this event; rehearsal credentials have been retired.

## Connect

1. Extract your team's private ZIP into a folder on your laptop. Your assigned
   label is Team1, Team2, etc. Keep the pack within your registered team.
2. On Windows, run `prepare-key.cmd` from the pack. On Linux/macOS, open a
   terminal in that folder and run `chmod 600 team-key`.
3. Import your assigned device `.conf` file into WireGuard and activate it.
   Each simultaneous laptop needs a different device profile. Coordinate with
   your captain; sharing one active profile causes connection problems.
4. In a laptop terminal opened in the extracted team folder, run:

```text
ssh -F ssh_config -t silverhill-team
```

This opens your team's common editing workspace. It does not give a host shell.
Use `ls` to see the service folders under `/workspace/challenges`.

## Read, edit and manage your service

Replace `SERVICE` below with a folder shown by `ls`. Read that folder's
`README.md` for its actual port, normal requests and response formats.

```sh
cd /workspace/challenges/SERVICE
cat README.md
silverhill status SERVICE
silverhill start SERVICE
silverhill logs SERVICE
```

Edit `server.py` with `vi`, or download it to your local editor. From a separate
laptop terminal in the extracted team folder:

```text
scp -F ssh_config silverhill-team:SERVICE/server.py ./server.py
scp -F ssh_config ./server.py silverhill-team:SERVICE/server.py
```

After uploading or saving changes, run this inside the SSH workspace:

```sh
silverhill restart SERVICE
```

Wait for each control command to finish. Keep dependencies, backups and build
folders on your laptop; the editable server filesystem is deliberately small.
All teammates share the same service files, so coordinate edits and restarts.

`silverhill reset-source SERVICE` restores starter source and discards source
edits while retaining application data. Close file transfers and save a local
backup of your work before a reset.

## Attack and submit

Run attack/testing tools on your laptop through the VPN, using the organizer's
approved target list and scope. The editing workspace has no general network
access. A flag ID is a locator used by a service; it is not itself a secret flag.

Submit one captured flag per line to the private submission listener. If Ncat is
installed, open this from your laptop, paste a flag and press Enter:

```text
ncat 10.78.0.10 6666
```

The server's `OK` response means acceptance. Points appear after the scoring
update; do not expect the board to change on the same screen refresh. Flags
expire, and the same team cannot score the same captured flag repeatedly.

While connected to the VPN, the participant scoreboard is:

```text
http://10.78.0.20:8080/competition/scoreboard/
```

Keep your own services functional while patching. Automated checks test normal
behavior and stored flags; a process merely being running is not enough.

## If access fails

Check your assigned WireGuard profile is active, you are using the new event
pack and the terminal is in its extracted folder. Disconnect an old tunnel before
activating the event profile. Ask the organizer for help if SSH still fails;
do not disable host-key checking or share your key/profile in a public chat.
Tell support your Team number, device slot, time and exact error. Never send
private-key contents. Exit SSH and deactivate the tunnel when finished.

Organizer: release this guide alongside the final tested pack. Final challenge
selection, source-transfer enrollment, setup timing and rules are still pending.
