#!/usr/bin/env python3
"""Translate or stretch SubRip timestamps using exact rational arithmetic."""
import argparse
import re
import sys
from fractions import Fraction
from pathlib import Path

STAMP = r"[0-9]{2,}:[0-5][0-9]:[0-5][0-9][,.][0-9]{3}"
TIMING = re.compile(rf"([ \t]*)({STAMP})([ \t]*-->[ \t]*)({STAMP})([ \t].*)?")


def parse(value):
    if not re.fullmatch(STAMP, value):
        raise ValueError(f"expected HH:MM:SS,mmm, got {value!r}")
    h, m, s, ms = map(int, re.split(r"[:,.]", value))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def stamp(ms, separator=","):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}{separator}{ms:03}"


def playback_scale(source_fps, target_fps):
    """Scale timestamps when the same frames are played at a different rate."""
    def rate(value):
        if not re.fullmatch(r"[0-9]{1,9}(?:[./][0-9]{1,9})?", value):
            raise ValueError("expected positive frame rate, e.g. 25 or 24000/1001")
        try:
            number = Fraction(value)
        except ZeroDivisionError as exc:
            raise ValueError("frame rate denominator cannot be zero") from exc
        if number <= 0:
            raise ValueError("frame rate must be positive")
        return number

    return rate(source_fps) / rate(target_fps)


def calibration(anchors):
    if len(anchors) not in (1, 2):
        raise ValueError("supply one or two anchors")
    points = []
    for pair in anchors:
        left, sep, right = pair.partition("=")
        if not sep:
            raise ValueError("anchors use OLD=NEW")
        points.append((parse(left), parse(right)))
    x, y = points[0]
    scale = Fraction(1)
    if len(points) == 2:
        u, v = points[1]
        if u <= x or v <= y:
            raise ValueError("both anchor timelines must increase")
        scale = Fraction(v - y, u - x)
    return scale, y - scale * x


def retime(raw, scale=Fraction(1), offset=0):
    """Return (bytes, cue count). Keep BOM, line endings, layout and payload."""
    if scale <= 0:
        raise ValueError("scale must be positive")
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    parts = re.split(r"(\r\n|\r|\n)", raw[len(bom):].decode("utf-8"))
    count = 0
    state = "index"
    for i in range(0, len(parts), 2):
        line = parts[i]
        number = i // 2 + 1
        if not line.strip():
            if state in ("time", "first text"):
                raise ValueError(f"line {number}: missing {state}")
            state = "index"
        elif state == "index":
            if not re.fullmatch("[0-9]+", line.strip()):
                raise ValueError(f"line {number}: expected cue number")
            state = "time"
        elif state == "time":
            match = TIMING.fullmatch(line)
            if not match:
                raise ValueError(f"line {number}: malformed timing")
            pad, start, arrow, end, tail = match.groups()
            a, b = (round(parse(t) * scale + offset) for t in (start, end))
            if a < 0 or b <= a:
                raise ValueError(f"line {number}: negative time or nonpositive duration")
            parts[i] = pad + stamp(a, start[-4]) + arrow + stamp(b, end[-4]) + (tail or "")
            count += 1
            state = "first text"
        else:
            if TIMING.fullmatch(line):
                raise ValueError(f"line {number}: missing blank line between cues")
            state = "text"
    if state in ("time", "first text") or not count:
        raise ValueError("empty or incomplete subtitle file")
    return bom + "".join(parts).encode("utf-8"), count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--shift-ms", type=int, help="signed offset in milliseconds")
    mode.add_argument("--fps", nargs=2, metavar=("SOURCE", "TARGET"),
                      help="same frames at a new playback rate, e.g. 25 24000/1001")
    mode.add_argument("--anchor", action="append", metavar="OLD=NEW",
                      help="one matching pair for offset, two pairs for drift")
    parser.add_argument("-o", "--output", type=Path, help="new SRT path, omit for dry run")
    args = parser.parse_args(argv)
    try:
        if args.anchor:
            scale, offset = calibration(args.anchor)
        elif args.fps:
            scale, offset = playback_scale(*args.fps), 0
        else:
            scale, offset = Fraction(1), args.shift_ms
        data, count = retime(args.input.read_bytes(), scale, offset)
        if args.output:
            with args.output.open("xb") as target:
                target.write(data)
        print(f"{count} cues | scale {scale} | offset {offset} ms | {args.output or 'dry run'}")
    except (OSError, ValueError) as error:
        print(f"clockfit: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
