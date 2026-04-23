from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray

from app.models import Segment


def calculate_rms_windows(
    samples: NDArray[np.float32],
    sample_rate: int,
    window_sec: float,
) -> list[tuple[float, float, float]]:
    """Split audio into windows and return start, end, and RMS for each window."""

    if window_sec <= 0:
        raise ValueError("window must be greater than 0")
    if sample_rate <= 0:
        raise ValueError("sample_rate must be greater than 0")

    window_size = max(1, int(round(sample_rate * window_sec)))
    windows: list[tuple[float, float, float]] = []

    for start_index in range(0, len(samples), window_size):
        end_index = min(start_index + window_size, len(samples))
        chunk = samples[start_index:end_index]
        if len(chunk) == 0:
            continue

        rms = float(np.sqrt(np.mean(np.square(chunk, dtype=np.float32), dtype=np.float32)))
        start_sec = start_index / sample_rate
        end_sec = end_index / sample_rate
        windows.append((start_sec, end_sec, rms))

    return windows


def detect_loud_windows(
    rms_windows: list[tuple[float, float, float]],
    threshold: float,
) -> list[Segment]:
    """Convert RMS windows at or above threshold into raw loudness segments."""

    if threshold < 0 or threshold > 1:
        raise ValueError("threshold must be between 0 and 1")

    return [
        Segment(start_sec=start_sec, end_sec=end_sec)
        for start_sec, end_sec, rms in rms_windows
        if rms >= threshold
    ]


def merge_segments(segments: list[Segment], merge_gap: float) -> list[Segment]:
    """Merge overlapping or nearby segments whose gap is within merge_gap seconds."""

    if merge_gap < 0:
        raise ValueError("merge_gap must be 0 or greater")
    if not segments:
        return []

    sorted_segments = sorted(segments, key=lambda segment: segment.start_sec)
    merged: list[Segment] = [sorted_segments[0]]

    for segment in sorted_segments[1:]:
        previous = merged[-1]
        gap = segment.start_sec - previous.end_sec
        if gap <= merge_gap or math.isclose(gap, merge_gap):
            merged[-1] = Segment(
                start_sec=previous.start_sec,
                end_sec=max(previous.end_sec, segment.end_sec),
            )
        else:
            merged.append(segment)

    return merged


def filter_short_segments(segments: list[Segment], min_duration: float) -> list[Segment]:
    """Remove segments shorter than min_duration seconds."""

    if min_duration < 0:
        raise ValueError("min_duration must be 0 or greater")

    return [
        segment
        for segment in segments
        if (segment.end_sec - segment.start_sec) >= min_duration
    ]


def detect_loud_segments(
    samples: NDArray[np.float32],
    sample_rate: int,
    threshold: float,
    window_sec: float,
    min_duration: float,
    merge_gap: float,
) -> list[Segment]:
    """Run RMS calculation, threshold detection, merging, and duration filtering."""

    rms_windows = calculate_rms_windows(samples, sample_rate, window_sec)
    loud_windows = detect_loud_windows(rms_windows, threshold)
    merged = merge_segments(loud_windows, merge_gap)
    return filter_short_segments(merged, min_duration)
