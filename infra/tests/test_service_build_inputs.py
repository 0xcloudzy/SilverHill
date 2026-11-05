"""Private build context must exclude caches, author material and linked files."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_python_service import source_files


class BuildInputs(unittest.TestCase):
    def test_only_release_files_are_selected_and_dependencies_are_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); (root/'release/__pycache__').mkdir(parents=True)
            (root/'release/server.py').write_text('print("fixture")')
            (root/'release/__pycache__/server.pyc').write_bytes(b'generated')
            (root/'requirements.lock').write_text('# stdlib only\n')
            (root/'private-author-material').mkdir()
            (root/'private-author-material/solution.py').write_text('never send')
            self.assertEqual(source_files(root),[root/'release/server.py'])
            (root/'requirements.lock').write_text('requests==2.0\n')
            with self.assertRaisesRegex(ValueError,'stdlib-only'): source_files(root)

    def test_secret_and_symlink_inputs_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); (root/'release').mkdir()
            (root/'requirements.lock').write_text('')
            (root/'release/server.py').write_text('fixture')
            (root/'release/accidental.key').write_text('synthetic')
            with self.assertRaisesRegex(ValueError,'Unexpected'): source_files(root)
            with patch.object(Path,'is_symlink',return_value=True):
                with self.assertRaisesRegex(ValueError,'Symlinked'): source_files(root)


if __name__=='__main__': unittest.main()
