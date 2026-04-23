from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from app.audio import AudioError, convert_to_mono_16k_wav, download_youtube_media, load_wav_float32
from app.detect import detect_loud_segments
from app.formatters import build_result_payload, format_segment_label, write_json_result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for loudness detection."""

    parser = argparse.ArgumentParser(
        description="Detect time ranges where local video/audio exceeds an RMS threshold.",
    )
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--input", help="Input file path: mp4, mp3, or wav")
    source_group.add_argument("--url", help="YouTube URL to download and analyze")
    parser.add_argument("--threshold", required=True, type=float, help="RMS threshold from 0 to 1")
    parser.add_argument("--window", type=float, default=0.5, help="Window size in seconds")
    parser.add_argument("--min-duration", type=float, default=1.0, help="Minimum segment duration in seconds")
    parser.add_argument("--merge-gap", type=float, default=0.5, help="Maximum gap to merge in seconds")
    parser.add_argument("--json-out", required=True, help="Output JSON file path")
    return parser.parse_args(argv)


def validate_args(args: argparse.Namespace) -> None:
    """Validate numeric CLI arguments before doing audio work."""

    if args.threshold < 0 or args.threshold > 1:
        raise ValueError("threshold must be between 0 and 1")
    if args.window <= 0:
        raise ValueError("window must be greater than 0")
    if args.min_duration < 0:
        raise ValueError("min-duration must be 0 or greater")
    if args.merge_gap < 0:
        raise ValueError("merge-gap must be 0 or greater")


def run(args: argparse.Namespace) -> int:
    """Execute conversion, detection, stdout formatting, and JSON output."""

    validate_args(args)

    json_out = Path(args.json_out)

    with tempfile.TemporaryDirectory(prefix="loudness-detect-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        wav_path = Path(tmp_dir) / "converted.wav"
        if args.url:
            source_label = args.url
            media_path = download_youtube_media(args.url, tmp_path)
            convert_to_mono_16k_wav(media_path, wav_path, validate_extension=False)
        else:
            source_label = args.input
            media_path = Path(args.input)
            convert_to_mono_16k_wav(media_path, wav_path)
        samples, sample_rate = load_wav_float32(wav_path)

    segments = detect_loud_segments(
        samples=samples,
        sample_rate=sample_rate,
        threshold=args.threshold,
        window_sec=args.window,
        min_duration=args.min_duration,
        merge_gap=args.merge_gap,
    )

    for segment in segments:
        print(format_segment_label(segment))

    payload = build_result_payload(
        input_path=source_label,
        threshold=args.threshold,
        window=args.window,
        segments=segments,
    )
    write_json_result(payload, json_out)
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point with user-friendly error messages."""

    args = parse_args(argv)
    try:
        return run(args)
    except (AudioError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
