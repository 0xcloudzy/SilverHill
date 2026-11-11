# Participant request-format documentation

Each service has its own application interface. Participants receive its editable
server.py in /workspace/challenges/SERVICE. The participant README.md should sit
beside it and describe ports, ordinary request/response formats, authentication,
error codes and limits. Vulnerability discovery remains part of the challenge.
Checkers, author solutions and private patches are not participant documents.

The frozen 11 November full rehearsal included an API README for ArchiveRoom;
the other five release folders contained only server.py. Their protocol notes
existed in parent service folders, which the input collector does not copy.

The five missing README copies are now in the actual private source release
folders. The offline input collector confirms all six future inputs include
README.md plus server.py; their code is unchanged. SecretBin's older startup/SSH
instructions were adapted to the common workspace controls. These source inputs
will be picked up by the next fresh build. Existing frozen archives, the running
VM and installed public website were not changed by this documentation work.

A private six-service reference handout is available locally under
infra/private/participant-protocols-20261111-1. It includes a manifest binding
each README to the corresponding frozen server's SHA256. Do not publish private
challenge handouts to the public repository before event release approval.

Final release acceptance must inspect the actual newly generated participant
source tree and confirm README.md is present for all six services. Check that
its port, message format and workspace controls match that exact release.
Document the VPN flag-ID metadata feed separately: its identifiers are locators,
not secret flag contents, authentication tokens or values derived from ticks.
