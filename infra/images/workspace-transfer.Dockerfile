# Copy-only derivative of an already accepted workspace. No SSH daemon/network service.
# The private build context contains verified vendor binaries and original image
# passwd/group snapshots with one non-login UID/GID1000 player entry appended.
ARG BASE_IMAGE
FROM ${BASE_IMAGE}
COPY --chmod=0555 sftp-server /usr/local/libexec/sftp-server
COPY --chmod=0444 copyright /usr/share/doc/silverhill-sftp/copyright
COPY --chmod=0644 passwd /etc/passwd
COPY --chmod=0644 group /etc/group
USER 1000:1000
