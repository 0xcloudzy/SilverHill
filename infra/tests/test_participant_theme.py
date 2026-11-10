import copy
import json
import sys
import tempfile
import unittest
import shutil
import stat
from unittest.mock import patch
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import generate
import participant_theme


class Theme(unittest.TestCase):
    @unittest.skipIf(sys.platform=='win32','Linux permission modes')
    def test_private_bundle_permissions_do_not_make_public_assets_unreadable(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);private=root/'private';private.mkdir()
            shutil.copytree(Path(participant_theme.__file__).parent/'participant_ui',private/'participant_ui')
            for path in (private,*private.rglob('*')):path.chmod(0o700 if path.is_dir() else 0o600)
            output=root/'config';output.mkdir()
            with patch.object(participant_theme,'__file__',str(private/'participant_theme.py')):
                participant_theme.apply(generate.compose(2,'test',19091),output)
            self.assertEqual(stat.S_IMODE((private/'participant_ui').stat().st_mode),0o700)
            for path in (output/'participant-ui',*(output/'participant-ui').rglob('*')):
                self.assertEqual(stat.S_IMODE(path.stat().st_mode),0o755 if path.is_dir() else 0o644)
            self.assertEqual(stat.S_IMODE((output/'participant-nginx.conf').stat().st_mode),0o644)

    def test_guide_anchors_and_commands_match_the_participant_workflow(self):
        class Links(HTMLParser):
            def __init__(self):super().__init__();self.ids=set();self.links=[]
            def handle_starttag(self,tag,attrs):
                attrs=dict(attrs)
                if 'id' in attrs:self.ids.add(attrs['id'])
                if tag=='a':self.links.append(attrs.get('href',''))
        guide=(Path(participant_theme.__file__).parent/'participant_ui/guide.html').read_text(encoding='utf-8')
        parsed=Links();parsed.feed(guide)
        self.assertTrue(all(link[1:] in parsed.ids for link in parsed.links if link.startswith('#')))
        for command in ('ssh -F ssh_config -t silverhill-team','silverhill reset-source secretbin',
                        'scp -F ssh_config ./server.py silverhill-team:secretbin/server.py'):
            self.assertIn(command,guide)
        self.assertNotIn('sudo ',guide)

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
            self.assertIn('sub_filter',config)
            self.assertNotIn('try_files /scoreboard.html',config)
            self.assertIn('location = /static/scoreboard.js',config)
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
