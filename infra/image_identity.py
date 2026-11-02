"""Pin imported image identity across Docker classic and OCI image stores."""


def verify_image(metadata, image):
    accepted = {metadata['config_digest'], metadata['index_digest']}
    if image['Id'] not in accepted or image['RootFS']['Layers'] != metadata['rootfs_diff_ids'] \
            or image['Architecture'] != 'amd64' or image['Config'].get('Volumes') \
            or image['Config']['User'] != '1000:1000':
        raise ValueError('Loaded image identity/platform/volumes differ')
    return image['Id']
