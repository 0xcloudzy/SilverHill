import json
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import public_site_bridge as bridge
import public_site_install as installer


class Bridge(unittest.TestCase):
    def test_wrong_session_dates_refuse_before_any_docker_action(self):
        def load(path):
            if str(path).endswith('schedule.json'):return {'start':100,'end':200}
            return {}
        with patch.object(bridge,'trusted'),patch.object(bridge.public_site,'read',side_effect=load), \
             patch.object(Path,'read_text',return_value=json.dumps({'schedule':{'start_unix':101,'end_unix':200}})), \
             patch.object(bridge,'run') as run:
            with self.assertRaisesRegex(ValueError,'schedule refused'):
                bridge.capture(Path('/opt/silverhill-events/silverhill-event-test'),Path('/site'),150)
            run.assert_not_called()
    def test_site_service_is_unprivileged_and_has_no_game_shutdown_deadline(self):
        text=installer.unit_text()
        self.assertIn('DynamicUser=yes',text);self.assertIn('ProtectSystem=strict',text)
        self.assertNotIn('RuntimeMaxSec',text);self.assertNotIn('docker.sock',text)
        self.assertNotIn('ExecStopPost',text)
    def test_finish_closes_writers_before_export_and_keeps_database_web_running(self):
        stage=Path('/opt/silverhill-events/silverhill-event-test');roles=['db','web','submission','controller','checker-alpha']
        config={'services':{n:{'image':'sha256:'+str(i)*64} for i,n in enumerate(roles,1)}}
        rows=[{'Id':str(i)*64,'Image':config['services'][n]['image'],'State':{'Running':True},
            'Config':{'Labels':{'com.docker.compose.service':n,'com.docker.compose.project.working_dir':str(stage)}}}
            for i,n in enumerate(roles,1)]
        calls=[]
        def run(words,**kw):
            calls.append(words)
            if 'ps' in words:return SimpleNamespace(stdout=' '.join(r['Id'] for r in rows))
            if 'inspect' in words:
                selected=[r for r in rows if r['Id'] in words]
                if len(selected)!=len(rows):
                    selected=[dict(r,State={'Running':False}) for r in selected]
                return SimpleNamespace(stdout=json.dumps(selected))
            if 'exec' in words:return SimpleNamespace(stdout='{"real_export":true}')
            return SimpleNamespace(stdout='')
        def files(path,**kw):
            return json.dumps(config if path.name=='compose.yaml' else {'schedule':{'start_unix':100,'end_unix':200}})
        with patch.object(bridge,'trusted'),patch.object(bridge.public_site,'read',return_value={'start':100,'end':200}), \
             patch.object(Path,'read_text',files),patch.object(Path,'exists',return_value=False), \
             patch.object(bridge,'run',side_effect=run),patch.object(bridge.public_site,'publish',return_value={'status':'final-results-frozen'}) as publish:
            bridge.capture(stage,Path('/site'),200)
        stops=[c for c in calls if 'stop' in c]
        self.assertEqual(stops[0][-1],'3'*64)
        self.assertTrue(all('1'*64 not in c and '2'*64 not in c for c in stops))
        self.assertIn('exec',calls[-1]);publish.assert_called_once()


if __name__=='__main__':unittest.main()
