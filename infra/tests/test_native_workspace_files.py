"""Native pilot construction/ownership tests; no Docker or remote operations."""
import ast
import copy
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock

path=Path(__file__).resolve().parents[1]/'pilot/native_workspace_files.py'
spec=importlib.util.spec_from_file_location('native_workspace_files_tests',path)
files=importlib.util.module_from_spec(spec);spec.loader.exec_module(files)


class NativeWorkspaceFiles(unittest.TestCase):
    def test_cleanup_ownership_refuses_other_image_name_or_token(self):
        info={'Name':'/owned','Image':files.APP,'Config':{'Labels':{'silverhill.native-files':'token'}}}
        files.ownership(info,'owned','token',files.APP)
        for field,value in [('Name','/foreign'),('Image',files.SHELL)]:
            changed=copy.deepcopy(info);changed[field]=value
            with self.assertRaises(ValueError):files.ownership(changed,'owned','token',files.APP)
        with self.assertRaises(ValueError):files.ownership(info,'owned','other-token',files.APP)

    def test_workspace_constructor_requires_source_only_native_restrictions(self):
        pilot=files.Pilot(None,Path('/reviewed'),'token');pilot.command=Mock(return_value='created')
        source=files.volume(1,'source');destination='/workspace/challenges/secretbin'
        info={'Name':'/silverhill-native-files-token-1-workspace','Image':files.SHELL,
            'Config':{'User':'1000:1000','Labels':{'silverhill.native-files':'token'}},
            'HostConfig':{'Runtime':'runsc','NetworkMode':'none','ReadonlyRootfs':True,
                'Memory':128*1024**2,'NanoCpus':250000000,'PidsLimit':64,
                'CapDrop':['ALL'],'SecurityOpt':['no-new-privileges:true']},
            'Mounts':[{'Type':'volume','Destination':destination,'Name':source}]}
        pilot.info=Mock(return_value=info)
        pilot.create('workspace',1,[(source,destination)],arguments=['python','-c','pass'])
        words=pilot.command.call_args.args[0]
        self.assertIn('runsc',words);self.assertIn('none',words);self.assertIn('1000:1000',words)
        self.assertIn(f'type=volume,src={source},dst={destination}',words)
        self.assertNotIn('--publish',words);self.assertFalse(any('/data' in word or 'type=bind' in word for word in words))

    def test_foreign_sources_host_binds_or_workspace_root_refused_before_docker(self):
        pilot=files.Pilot(None,Path('/reviewed'),'token');pilot.command=Mock()
        own=[(files.volume(1,'source'),'/workspace/challenges/secretbin')]
        invalid=[dict(mounts=[(files.volume(2,'source'),own[0][1])]),
            dict(mounts=own,binds=[('/var/run/docker.sock','/socket')]),dict(mounts=own,root=True)]
        for options in invalid:
            with self.assertRaises(ValueError):pilot.create('workspace',1,**options)
        pilot.command.assert_not_called()

    def test_embedded_seed_and_own_account_client_compile(self):
        for code in (files.SEED,files.API):compile(ast.parse(code),'<native-pilot>','exec')
        self.assertIn('timeout=8',files.API)
        self.assertNotIn('/data',files.SEED)


if __name__=='__main__':unittest.main()
