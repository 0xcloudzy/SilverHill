"""Submission report parsing must not accept another flag's response or unknown status."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pilot'))
from run_submission_probe import response_code


class SubmissionFraming(unittest.TestCase):
    def test_acceptance_and_rejection_text(self):
        self.assertEqual(response_code(b'synthetic',b'synthetic OK\n'),'OK')
        self.assertEqual(response_code(b'synthetic',b'synthetic DUP Already submitted\n'),'DUP')

    def test_another_flag_response_is_not_evidence(self):
        with self.assertRaisesRegex(ValueError,'framing'):
            response_code(b'synthetic',b'other OK\n')

    def test_unknown_code_refused(self):
        with self.assertRaisesRegex(ValueError,'code'):
            response_code(b'synthetic',b'synthetic SUCCESS\n')
