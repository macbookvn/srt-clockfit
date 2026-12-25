# SRT Clockfit

Fix a constant offset or gradual clock drift in a UTF-8 SubRip file. Requires Python 3.9+ and no external packages. All processing stays on your device.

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

## Chỉnh thời gian phụ đề

Dùng `--shift-ms 250` để hiện phụ đề chậm hơn 250 mili giây. Dùng số âm để hiện sớm hơn. Khi đầu phim khớp nhưng cuối phim lệch dần, chọn hai mốc cách xa nhau, nhập theo dạng `thời_gian_cũ=thời_gian_mới` như ví dụ trên. Nếu không có `-o`, chương trình chỉ kiểm tra và báo kết quả dự kiến.

## Development

Run `python3 -m unittest -v` from this folder. To report an issue, include a small synthetic SRT, the command and expected timestamps. Please omit client files. MIT licensed.
