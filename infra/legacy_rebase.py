"""Explicitly rebase a cloned pilot on a verified previous-event cleanup receipt.

Historical bundles, stores and reports are never rewritten. The native clone
checks the root-owned original backup and cleanup journals on every use.
"""
import hashlib
import json
import re


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def baseline(receipt, metadata, image_receipts=None):
    required = ('all_images_preserved', 'all_volumes_preserved',
                'silverhill_resources_preserved', 'bind_data_preserved')
    ids = receipt.get('removed', [])
    if receipt.get('status') != 'passed-exact-legacy-container-removal' or not all(receipt.get(k) is True for k in required):
        raise ValueError('Actual successful preservation receipt required')
    if receipt.get('filesystem_deletions') != [] or len(ids) != 46 or len(set(ids)) != 46 or not all(re.fullmatch('[0-9a-f]{64}', x) for x in ids):
        raise ValueError('Cleanup scope differs')
    if metadata.get('session') != 'legacy-20261110T143618Z-2f14698d' or set(ids) != {r['Id'] for r in metadata['containers']} or len(metadata.get('snapshots', [])) != 46:
        raise ValueError('Cleanup receipt does not match actual frozen backup')
    result=dict(schema=1, mode='post-legacy-cleanup', expected_originals=[],
                session=metadata['session'], cleanup_receipt=receipt,
                cleanup_sha256=canonical(receipt), metadata_sha256=canonical(metadata))
    if image_receipts:
        entries=[]
        for item in image_receipts:
            status=item.get('status')
            names={'passed-exact-backed-up-image-cleanup':'image-cleanup.json',
                   'passed-exact-silverhill-image-retention':'silverhill-image-cleanup.json'}
            if status not in names or item.get('metadata_sha256')!=canonical(metadata) or item.get('silverhill_resources_preserved') is not True or item.get('volumes_preserved') is not True or item.get('filesystem_deletions')!=[]:
                raise ValueError('Successful exact image-preservation receipt required')
            entries.append(dict(filename=names[status],sha256=canonical(item),receipt=item))
        result['image_cleanup_receipts']=entries
    return result


NATIVE = '''
def _canonical_cleanup(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def cleanup_baseline(bundle):
    proof=bundle/'post-cleanup-baseline.json'
    if not proof.exists():
        return None
    value=read(proof)
    expected={'schema','mode','expected_originals','session','cleanup_receipt','cleanup_sha256','metadata_sha256'}
    if set(value)-expected-{'image_cleanup_receipts'} or not expected<=set(value) or value['schema']!=1 or value['mode']!='post-legacy-cleanup' or value['expected_originals']!=[] or value['session']!='legacy-20261110T143618Z-2f14698d':
        raise ValueError('Unexpected explicit cleanup baseline')
    journal=Path('/var/backups/silverhill')/value['session']
    for name in ('state.json','container-cleanup.json'):
        path=journal/name
        for entry in (path,*path.parents):
            info=entry.lstat()
            if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
                raise ValueError('Untrusted original cleanup journal')
    old=read(journal/'state.json')
    receipt=read(journal/'container-cleanup.json')
    if _canonical_cleanup(old)!=value['metadata_sha256'] or _canonical_cleanup(receipt)!=value['cleanup_sha256'] or receipt!=value['cleanup_receipt']:
        raise ValueError('Original cleanup/backup journal changed')
    if receipt.get('status')!='passed-exact-legacy-container-removal' or len(receipt.get('removed',[]))!=46 or set(receipt['removed'])!={r['Id'] for r in old['containers']} or receipt.get('filesystem_deletions')!=[] or not all(receipt.get(k) is True for k in ('all_images_preserved','all_volumes_preserved','silverhill_resources_preserved','bind_data_preserved')):
        raise ValueError('Cleanup does not prove the reviewed preservation scope')
    for entry in value.get('image_cleanup_receipts',[]):
        if set(entry)!={'filename','sha256','receipt'} or entry['filename'] not in ('image-cleanup.json','silverhill-image-cleanup.json'):
            raise ValueError('Unexpected image cleanup proof')
        path=journal/entry['filename']
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
            raise ValueError('Untrusted original image cleanup journal')
        actual=read(path)
        if actual!=entry['receipt'] or _canonical_cleanup(actual)!=entry['sha256'] or actual.get('metadata_sha256')!=value['metadata_sha256'] or actual.get('status') not in ('passed-exact-backed-up-image-cleanup','passed-exact-silverhill-image-retention') or actual.get('silverhill_resources_preserved') is not True or actual.get('volumes_preserved') is not True or actual.get('filesystem_deletions')!=[]:
            raise ValueError('Original image cleanup receipt differs')
    return old,receipt

def validate_originals(bundle,originals):
    if cleanup_baseline(bundle) is not None:
        if originals!=[]:
            raise ValueError('Post-cleanup trial requires the exact empty original inventory')
    elif len(originals)!=46 or any(not re.fullmatch(r'[0-9a-f]{64} [a-zA-Z0-9_.-]+ (?:exited|created)',r) for r in originals) or len({r.split()[0] for r in originals})!=46:
        raise ValueError('Original stopped inventory contract differs')

def prior_inventory_matches(bundle,old,before):
    proof=cleanup_baseline(bundle)
    if old['originals']==before and old['images']==images():
        return True
    if proof is None:
        return old['originals']==before and old['images']==images()
    metadata,receipt=proof
    entries=read(bundle/'post-cleanup-baseline.json').get('image_cleanup_receipts',[])
    if entries:
        # The final cleanup receipt becomes the explicit new image baseline.
        # Historical bundles/images are not rewritten to fake old equivalence.
        latest=entries[-1]['receipt']
        current=set(docker('image','ls','-aq','--no-trunc').stdout.split())
        if current!=set(latest['remaining_image_ids']):
            return False
        rows=json.loads(docker('image','inspect',*sorted(current)).stdout) if current else []
        summaries={r['Id']:{'Id':r['Id'],'tags':sorted(r.get('RepoTags') or []),'digests':sorted(r.get('RepoDigests') or [])} for r in rows}
        return before==[] and {r.split()[0] for r in old['originals']}==set(receipt['removed']) and all(summaries.get(r['Id'])==r for r in latest['protected_images'])
    expected={row['tag']+' '+row['image'] for row in metadata['snapshots']}
    current=set(images())
    previous=set(old['images'])
    if before!=[] or {row.split()[0] for row in old['originals']}!=set(receipt['removed']) or not current-previous<=expected:
        return False
    # A commit can turn a dangling parent into a hidden intermediate image.
    # Accept that listing change only after inspecting the exact frozen ID.
    original_ids={row['Id'] for row in metadata.get('original_images',[])}
    for line in previous-current:
        tag,identity=line.rsplit(' ',1)
        if tag!='<none>:<none>' or identity not in original_ids:
            return False
        row=json.loads(docker('image','inspect',identity).stdout)
        if len(row)!=1 or row[0]['Id']!=identity:
            return False
    return True

'''


def adapt(source):
    # Match the frozen source literally. A drifted implementation requires
    # review rather than fuzzy replacement of its protections.
    old = """    if len(originals)!=46 or any(not re.fullmatch(r'[0-9a-f]{64} [a-zA-Z0-9_.-]+ (?:exited|created)',r) for r in originals) \\
            or len({r.split()[0] for r in originals})!=46:
        raise ValueError('Original stopped inventory contract differs')"""
    if source.count(old) != 1:
        raise ValueError('Frozen state inventory guard differs')
    source = source.replace(old, '    validate_originals(stage,originals)')
    old = """    if len(before)!=46 or any(r.split()[-1] not in ('exited','created') for r in before):
        raise ValueError('Require the reviewed 46 stopped original containers')"""
    if source.count(old) != 1:
        raise ValueError('Frozen preflight inventory guard differs')
    source = source.replace(old, '    validate_originals(bundle,before)')
    old = "or old['originals']!=before or old['images']!=images():"
    if source.count(old) != 1:
        raise ValueError('Frozen retained-storage inventory guard differs')
    source = source.replace(old, 'or not prior_inventory_matches(bundle,old,before):')
    anchor = 'def validate_state(stage,state):'
    if source.count(anchor) != 1:
        raise ValueError('Frozen validator anchor differs')
    source = source.replace(anchor, NATIVE + '\n' + anchor)
    compile(source, '<explicit-cleanup-rebase>', 'exec')
    return source
