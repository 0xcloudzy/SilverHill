"""Pin imported image identity across Docker classic and OCI image stores."""
import re


def verify_image(metadata, image, host_architecture=None):
    # Historical image manifests omit the platform and remain amd64-only.
    arch = metadata.get('architecture', 'amd64')
    if arch not in ('amd64', 'arm64') or metadata.get('os', 'linux') != 'linux':
        raise ValueError('Unsupported image platform')
    if host_architecture is not None and host_architecture != arch:
        raise ValueError('Host/image architecture differs; native validation required')
    accepted = {metadata['config_digest'], metadata['index_digest']}
    if not all(isinstance(value, str) and re.fullmatch(r'sha256:[0-9a-f]{64}', value) for value in accepted) \
            or image['Id'] not in accepted or image['RootFS']['Layers'] != metadata['rootfs_diff_ids'] \
            or image['Architecture'] != arch or image.get('Os', 'linux') != 'linux' or image['Config'].get('Volumes') \
            or image['Config']['User'] != '1000:1000':
        raise ValueError('Loaded image identity/platform/volumes differ')
    return image['Id']
