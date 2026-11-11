"""Local Linux/root 8/8-MiB filesystem trial with synthetic records, no service traffic."""
import errno
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def run(*words):
    return subprocess.run([str(w) for w in words],check=True,capture_output=True,text=True,timeout=30)


def main():
    if sys.platform!='linux' or os.geteuid()!=0:raise ValueError('Local Linux/root required')
    checks=[];mounted=[]
    with tempfile.TemporaryDirectory(prefix='silverhill-small-profile-') as directory:
        root=Path(directory);root.chmod(0o755)
        try:
            for role,size in (('source',8),('data',8)):
                image=root/(role+'.img');mount=root/role;mount.mkdir()
                with image.open('xb') as handle:os.posix_fallocate(handle.fileno(),0,size*1024**2)
                run('mkfs.ext4','-q','-F','-b','4096','-m','0','-N','1024','-E','nodiscard,lazy_itable_init=0,lazy_journal_init=0',image)
                info=run('dumpe2fs','-h',image).stdout
                assert 'has_journal' in info
                run('mount','-o','loop,nosuid,nodev',image,mount);mounted.append(mount)
                os.chown(mount,1000,1000)
                usage=os.statvfs(mount)
                checks.append({'role':role,'reserved_mib':size,'usable_bytes':usage.f_bavail*usage.f_frsize,'journal_preserved':True})
            child=r'''
import errno,hashlib,json,os,sqlite3,sys
from pathlib import Path
root=Path(sys.argv[1]);source=root/'source';data=root/'data'
starter=b'# Synthetic source fixture\n'+b'# source\n'*2048
file=source/'server.py';file.write_bytes(starter);expected=hashlib.sha256(starter).hexdigest()
temp=source/'upload.tmp';temp.write_bytes(starter+b'# edited\n');os.replace(temp,file)
assert file.read_bytes()!=starter
file.write_bytes(starter)
db=sqlite3.connect(data/'fixture.db');db.execute('pragma journal_mode=wal');db.execute('pragma synchronous=full')
db.execute('create table records(id integer primary key, value text)')
for n in range(180):db.execute('insert into records values(?,?)',(n,'synthetic-'+str(n)+'x'*512))
db.commit();db.execute('pragma wal_checkpoint(truncate)')
fill=data/'fill.bin'
try:
 with fill.open('xb',buffering=0) as handle:
  while True:handle.write(b'x'*65536)
except OSError as e:
 assert e.errno==errno.ENOSPC,e
failed=False
try:
 db.execute('insert into records values(999,?)',('y'*1024**2,));db.commit()
except sqlite3.DatabaseError:
 failed=True;db.rollback()
assert failed,'Database write should fail on full bounded storage'
fill.unlink();db.execute('insert into records values(999,?)',('recovered',));db.commit();db.close()
db=sqlite3.connect(data/'fixture.db');assert db.execute('select count(*) from records where id<180').fetchone()[0]==180
assert db.execute('select value from records where id=999').fetchone()[0]=='recovered';db.close()
assert hashlib.sha256(file.read_bytes()).hexdigest()==expected
files=[]
try:
 for n in range(2048):
  p=source/('inode-'+str(n));p.touch(exist_ok=False);files.append(p)
except OSError as e:
 assert e.errno==errno.ENOSPC,e
else:raise AssertionError('Inode bound did not stop writes')
for p in files:p.unlink()
(source/'after-inode-recovery').write_text('ok')
print(json.dumps({'uid':os.getuid(),'historical_records':180,'data_full_refused':True,'data_full_recovered':True,'source_reset_preserved_data':True,'source_inode_exhaustion_recovered':True,'created_inode_test_files':len(files)}))
'''
            result=subprocess.run([sys.executable,'-I','-B','-c',child,str(root)],check=True,capture_output=True,text=True,timeout=60,preexec_fn=lambda:os.setuid(1000))
            checks.append(json.loads(result.stdout))
            for mount in reversed(mounted):run('umount',mount)
            mounted.clear()
            for role in ('source','data'):
                run('mount','-o','loop,nosuid,nodev',root/(role+'.img'),root/role);mounted.append(root/role)
            db=sqlite3.connect(root/'data/fixture.db');assert db.execute('select count(*) from records where id<180').fetchone()[0]==180;db.close()
            assert (root/'source/after-inode-recovery').read_text()=='ok'
            checks.append({'remount_history_and_source_preserved':True})
            print(json.dumps({'status':'passed-local-small-journaled-profile','checks':checks,'native_azure_tested':False},indent=2))
        finally:
            for mount in reversed(mounted):run('umount',mount)


if __name__=='__main__':main()
