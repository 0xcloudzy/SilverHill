# SilverHill

Infrastructure tooling for an attack–defence CTF built around the
[FAUST Gameserver](https://github.com/fausecteam/ctf-gameserver).

The project covers isolated diagnostic deployments, backup/recovery, WireGuard
team identities, restricted application access and measured resource limits.
The final event is planned for approximately 70 teams and 144 participants.

Development is ongoing. The initial repository import is organized into logical
stages using current commit dates; it is not a reconstruction of every historical
working tree. A saved earlier broker file preserves the actual reset-limit fix.

See [architecture](docs/architecture.md) and [upstream notices](THIRD_PARTY_NOTICES.md).
No private keys, VPN credentials, database dumps or private image exports belong
in this repository. Runtime cloud tests require an organizer-approved session.
