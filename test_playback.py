import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction
from pathlib import Path

from clockfit import main, playback_scale, retime


class PlaybackTests(unittest.TestCase):
    def test_slower_playback_extends_time(self):
        self.assertEqual(playback_scale("25", "24"), Fraction(25, 24))

    def test_exact_fraction_at_one_hour(self):
        scale = playback_scale("24", "24000/1001")
        raw = b"1\r\n01:00:00,000 --> 01:00:01,000\r\nHello\r\n"
        result, count = retime(raw, scale)
        self.assertIn(b"01:00:03,600 --> 01:00:04,601", result)
        self.assertEqual(count, 1)

    def test_decimal_and_fraction(self):
        self.assertEqual(playback_scale("23.976", "24"), Fraction(999, 1000))
        self.assertEqual(playback_scale("30000/1001", "24000/1001"), Fraction(5, 4))

    def test_bad_rates(self):
        for value in ("-24", "0", "24/0", "NaN", "24fps", "2e9", "1/2/3", ""):
            with self.subTest(value=value), self.assertRaises(ValueError):
                playback_scale(value, "24")

    def test_cli_never_writes_for_bad_rate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "input.srt")
            path.write_bytes(b"1\n00:00:01,000 --> 00:00:02,000\nOk")
            out = Path(folder, "target.srt")
            args = [str(path), "-o", str(out), "--fps", "24"]
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(args + ["0"]), 2)
            self.assertFalse(out.exists())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(args + ["25"]), 0)
            self.assertIn(b"00:00:00,960 --> 00:00:01,920", out.read_bytes())
