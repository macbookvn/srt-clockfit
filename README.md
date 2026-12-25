# SRT Clockfit

Fix a constant offset or gradual clock drift in a UTF-8 SubRip file. Requires Python 3.9+ and no external packages. All processing stays on your device.

## Install from GitHub

Use a virtual environment with Python 3.9+ and Git. This installs the command and the importable package. You can also run the original script directly without installing it.

```sh
python3 -m pip install "srt-clockfit @ git+https://github.com/macbookvn/srt-clockfit.git"
srt-clockfit --help
```

## Quick start

Run a preview, then write to a **new** path.

```sh
python3 clockfit.py example.srt --shift-ms 250
python3 clockfit.py example.srt --shift-ms 250 -o shifted.srt
```

Positive values delay the subtitles. Negative values advance them. An existing destination is never overwritten.

## Correct drift with two reference points

The first subtitle starts at 2 seconds but should start at 3. The second starts at 12 seconds but should start at 13.1. Anchor both starts to their desired positions.

```sh
python3 clockfit.py example.srt --anchor 00:00:02,000=00:00:03,000 --anchor 00:00:12,000=00:00:13,100 -o synced.srt
```

One anchor shifts every timestamp equally. Two increasing anchors apply a single linear transformation across the entire file, including before and after the reference points. In this example the time scale is 1.01 and the offset is 980 ms. Clockfit uses rational arithmetic and rounds each result to the nearest millisecond, ties to even.

Use numbered, blank-line-separated cues. Commas and dots are accepted for milliseconds. The tool preserves UTF-8 BOM, line endings, text, numbering and position suffixes. Missing data, malformed times, negative output or a collapsed interval stop processing before any output file is opened. Exit code 0 indicates success and 2 means an input or file error.

A linear adjustment cannot repair inserted scenes, cuts or irregular drift. Review both ends and the middle against your video. To check for overlaps or reading-speed issues, use [CueProof SRT](https://github.com/pgonzalez0099-wq/cueproof-srt) on the resulting file.

## Correct a playback speed change

```sh
srt-clockfit example.srt --fps 25 24000/1001 -o cinema.srt
```

Use this only when the **same frames** are played at a new speed. For example, 24 seconds at 25 fps becomes 25 seconds at 24 fps. If a transcode adds or drops frames to preserve the original running time, leave the timestamps alone. Use exact rates such as `24000/1001` when applicable.

## Python API

```python
from clockfit import playback_scale, retime

data = b"1\n00:00:24,000 --> 00:00:48,000\nHello\n"
result, count = retime(data, scale=playback_scale("25", "24"))
assert count == 1
assert b"00:00:25,000 --> 00:00:50,000" in result
```

`retime(data, scale, offset)` returns new UTF-8 bytes and a cue count. The offset is in milliseconds and applies after scaling. Invalid input raises `ValueError`. Use `calibration([old_new, ...])` with one or two anchor strings to compute the scale and offset from reference times.

## Chỉnh thời gian phụ đề

Dùng `--shift-ms 250` để hiện phụ đề chậm hơn 250 mili giây. Dùng số âm để hiện sớm hơn. Khi đầu phim khớp nhưng cuối phim lệch dần, chọn hai mốc cách xa nhau, nhập theo dạng `thời_gian_cũ=thời_gian_mới` như ví dụ trên. Nếu không có `-o`, chương trình chỉ kiểm tra và báo kết quả dự kiến.

Nếu phát cùng số khung hình ở tốc độ khác, dùng `--fps 25 24` để chuyển từ 25 sang 24 khung hình/giây. Nếu thời lượng video không đổi thì không cần chuyển.

## Development

Run `python3 -m unittest -v` from this folder. To report an issue, include a small synthetic SRT, the command and expected timestamps. Please omit client files. MIT licensed.
