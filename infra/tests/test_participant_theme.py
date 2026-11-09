import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import generate
import participant_theme


class Theme(unittest.TestCase):
    def test_opt_in_does_not_mutate_default_compose_or_open_ports(self):
        original=generate.compose(2,'silverhill-rehearsal-theme-test',19091)
        before=copy.deepcopy(original)
        with tempfile.TemporaryDirectory() as d:
            result=participant_theme.apply(original,Path(d))
            self.assertEqual(original,before)
            self.assertFalse(result['services']['participant-web'].get('ports'))
            self.assertIn('./config/participant-ui:/srv/participant-ui:ro',
                          result['services']['participant-web']['volumes'])
            config=(Path(d)/'participant-nginx.conf').read_text()
            self.assertIn('location / { return 403; }',config)
            self.assertNotIn('location /static/',config)
            self.assertIn('location = /competition/scoreboard.json',config)
            self.assertIn("form-action 'none'",config)
            with self.assertRaises(ValueError): participant_theme.apply(original,Path(d))

    def test_generator_copies_assets_only_when_requested(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for enabled in (False,True):
                out=root/('silverhill-rehearsal-theme-'+str(enabled).lower())
                generate.generate(out,2,participant_theme=enabled)
                self.assertEqual((out/'config/participant-ui').exists(),enabled)
                role=json.loads((out/'compose.yaml').read_text())['services']['participant-web']
                self.assertEqual(any('/srv/participant-ui' in m for m in role['volumes']),enabled)


if __name__ == '__main__': unittest.main()
