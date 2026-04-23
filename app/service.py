from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from app.audio import convert_to_mono_16k_wav, download_youtube_media, load_wav_float32
from app.detect import detect_loud_segments
from app.formatters import build_result_payload


def analyze_youtube_url(
    url: str,
    threshold: float,
    window: float,
    min_duration: float = 1.0,
    merge_gap: float = 0.5,
) -> dict[str, Any]:
    """Download a YouTube URL and return detected loudness segments as JSON-ready data."""

    with tempfile.TemporaryDirectory(prefix="loudness-detect-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        media_path = download_youtube_media(url, tmp_path)
        wav_path = tmp_path / "converted.wav"
        convert_to_mono_16k_wav(media_path, wav_path, validate_extension=False)
        samples, sample_rate = load_wav_float32(wav_path)

    segments = detect_loud_segments(
        samples=samples,
        sample_rate=sample_rate,
        threshold=threshold,
        window_sec=window,
        min_duration=min_duration,
        merge_gap=merge_gap,
    )

    return build_result_payload(
        input_path=url,
        threshold=threshold,
        window=window,
        segments=segments,
    )
