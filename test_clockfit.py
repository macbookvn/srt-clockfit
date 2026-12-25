import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction
from pathlib import Path
from clockfit import calibration, main, parse, retime, stamp


class ClockTests(unittest.TestCase):
    raw = b"1\n00:00:00,100 --> 00:00:01,100\nA\n"

    def test_clock_roundtrip(self):
        for n in (0, 1, 59999, 3600000, 360000001):
            self.assertEqual(parse(stamp(n)), n)

    def test_identity(self):
        data = Path(__file__).with_name("example.srt").read_bytes()
        self.assertEqual(retime(data), (data, 2))

    def test_bom_crlf_coordinates_and_unicode(self):
        raw = "\ufeff7\r\n 00:00:00.100  --> 00:00:01,100 X1:42\r\nTàu\r\nA --> B".encode()
        self.assertEqual(retime(raw, offset=100)[0], raw.replace(b"100", b"200"))

    def test_single(self):
        self.assertEqual(calibration(["00:00:01,000=00:00:00,900"]), (1, -100))
        self.assertIn(b"00:00:00,000", retime(self.raw, offset=-100)[0])

    def test_drift(self):
        scale, off = calibration(["00:00:02,000=00:00:03,000", "00:00:12,000=00:00:13,100"])
        self.assertEqual((scale, off), (Fraction(101, 100), 980))
        self.assertIn(b"00:00:01,081 --> 00:00:02,091", retime(self.raw, scale, off)[0])

    def test_invalid_anchors(self):
        a = "00:00:02,000=00:00:01,000"
        for pairs in ([], ["oops"], [a, a], [a, a, a], [a, "00:00:03,000=00:00:00,000"]):
            with self.assertRaises(ValueError):
                calibration(pairs)

    def test_invalid_times(self):
        for options in (dict(offset=-101), dict(scale=Fraction(1, 3000)), dict(scale=0)):
            with self.assertRaises(ValueError):
                retime(self.raw, **options)

    def test_malformed(self):
        for data in (b"", b"1", b"\xff", self.raw[:-3], self.raw * 2,
                     self.raw.replace(b"00:00", b"00:60"), self.raw.replace(b"-->","→".encode())):
            with self.assertRaises(ValueError):
                retime(data)

    def test_no_overwrite_or_dry_run_writes(self):
        with tempfile.TemporaryDirectory() as t, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            p = Path(t, "a.srt")
            p.write_bytes(self.raw)
            args = [str(p), "--shift-ms", "5"]
            self.assertEqual(main(args), 0)
            self.assertEqual(main(args + ["-o", str(p)]), 2)
            self.assertEqual(p.read_bytes(), self.raw)
            q = Path(t, "b.srt")
            self.assertEqual(main(args + ["-o", str(q)]), 0)
            self.assertEqual(q.read_bytes(), retime(self.raw, offset=5)[0])
