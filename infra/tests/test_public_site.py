import copy
from datetime import datetime,timezone
import json
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import urlopen,Request
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import public_site as site
import connection_check
from http.server import ThreadingHTTPServer


class PublicSite(unittest.TestCase):
    def setup_data(self,root,start=100,end=200):
        iso=lambda v:datetime.fromtimestamp(v,timezone.utc).isoformat()
        data=root/'data';site.configure(data,iso(start),iso(end));return data
    def payload(self):
        return {'start':100.,'end':200.,'html':'<html><head></head><body><nav><div><a href="/login/">Login</a></div></nav><ul class="nav nav-pills"><li>Services</li></ul><table><tr id="team-template-row"></tr></table></body></html>',
            'scoreboard':{'tick':1,'teams':[{'id':1,'rank':1,'name':'Team01','offense':2,'defense':-1,'sla':100,'total':101,
              'services':[{'status':0,'offense':2,'defense':-1,'sla':100,'flagstores':[]}]}],
              'status-descriptions':{'0':'OK'}}}
    def test_schedule_gate_and_frozen_results_survive_later_publications(self):
        with tempfile.TemporaryDirectory() as d:
            data=self.setup_data(Path(d));payload=self.payload()
            with self.assertRaises(ValueError):site.publish(data,payload,99)
            site.publish(data,payload,101)
            with self.assertRaises(ValueError):site.publish(data,payload,200)
            payload.update(final=True,finalized=True,captures_closed=True)
            site.publish(data,payload,200);before=(data/'final.json').read_bytes()
            payload['scoreboard']['teams'][0]['total']=99999
            with self.assertRaises(ValueError):site.publish(data,payload,201)
            self.assertEqual((data/'final.json').read_bytes(),before)
            self.assertEqual(site.phase(data,99),'upcoming');self.assertEqual(site.phase(data,150),'live')
            self.assertEqual(site.phase(data,250),'frozen')
    def test_wrong_rehearsal_dates_and_nonfinite_scores_refuse(self):
        with tempfile.TemporaryDirectory() as d:
            data=self.setup_data(Path(d));payload=self.payload();payload['start']=101
            with self.assertRaises(ValueError):site.publish(data,payload,150)
            payload=self.payload();payload['scoreboard']['teams'][0]['total']=float('nan')
            with self.assertRaises(ValueError):site.publish(data,payload,150)
            self.assertFalse((data/'live.json').exists())
    def test_nav_removed_but_native_table_and_renderer_contract_preserved(self):
        value=site.clean_board(self.payload()['html'])
        self.assertNotIn('<nav',value);self.assertNotIn('Login',value);self.assertNotIn('Services',value)
        self.assertIn('<table><tr id="team-template-row">',value)
    def test_http_site_is_independent_of_backend_and_never_exposes_private_routes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);data=self.setup_data(root,time.time()+60,time.time()+120)
            assets=Path(site.__file__).parent/'participant_ui'
            http=ThreadingHTTPServer(('127.0.0.1',0),site.handler(assets,data))
            thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
            base='http://127.0.0.1:'+str(http.server_port)
            try:
                self.assertEqual(urlopen(base+'/').status,200)
                page=urlopen(base+'/competition/scoreboard/').read().decode()
                self.assertIn('leaderboard opens',page);self.assertNotIn('team-template-row',page)
                for path in ('/login/','/admin/','/competition/teams.json','/assets/nginx.conf','/../schedule.json'):
                    with self.assertRaises(HTTPError) as e:urlopen(base+path)
                    self.assertEqual(e.exception.code,404)
                with self.assertRaises(HTTPError) as e:urlopen(Request(base+'/',method='POST',data=b'ignored'))
                self.assertEqual(e.exception.code,405)
            finally:http.shutdown();http.server_close();thread.join()
    def test_connection_probe_sends_no_protocol_bytes_and_reports_stage(self):
        with patch.object(connection_check.socket,'create_connection') as connect:
            value=connection_check.check(2,'bit-vault')
            connect.assert_called_once_with(('10.78.2.7',8085),timeout=5)
            self.assertEqual(value['application_bytes_sent'],0)
            connect.return_value.__enter__.return_value.sendall.assert_not_called()
        with patch.object(connection_check.socket,'create_connection',side_effect=TimeoutError('timed out')):
            value=connection_check.check(2,'bit-vault')
            self.assertEqual(value['phase'],'tcp-connect');self.assertEqual(value['status'],'connection-failed')


if __name__=='__main__':unittest.main()
