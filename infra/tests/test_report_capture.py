"""Report framing/checksum handling without a new post-shutdown SSH login."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import capture_report


class ReportCapture(unittest.TestCase):
    def frame(self):
        report={'status':'passed','checks':['retained data'],'host_reboot_tested':True}
        payload=(json.dumps(report,indent=2)+'\n').encode()
        frame=(b'initial log\nSILVERHILL_REPORT_BEGIN\n'+payload+b'SILVERHILL_REPORT_END\n'
               b'SILVERHILL_REPORT_SHA256='+hashlib.sha256(payload).hexdigest().encode()+b'\n')
        return report,payload,frame

    def test_existing_channel_capture_preserves_exact_report_bytes(self):
        report,payload,frame=self.frame()
        parsed,data=capture_report.decode_stream(frame)
        self.assertEqual(parsed,report);self.assertEqual(data,payload)
        self.assertEqual(capture_report.decode_stream(frame.replace(b'\n',b'\r\n'))[1],payload)

    def test_corrupt_truncated_duplicate_and_oversized_streams_are_refused(self):
        _,_,frame=self.frame()
        cases=[frame.replace(b'retained data',b'corrupted data'),frame[:-70],frame+frame,
               b'x'*(capture_report.MAX_BYTES+1)]
        for data in cases:
            with self.subTest(size=len(data)),self.assertRaises(ValueError):capture_report.decode_stream(data)


if __name__=='__main__':unittest.main()
