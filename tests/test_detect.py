import numpy as np

from app.detect import detect_loud_segments, filter_short_segments, merge_segments
from app.models import Segment


def test_merge_segments_combines_contiguous_windows() -> None:
    segments = [
        Segment(0.0, 0.5),
        Segment(0.5, 1.0),
        Segment(1.0, 1.5),
    ]

    assert merge_segments(segments, merge_gap=0.5) == [Segment(0.0, 1.5)]


def test_merge_segments_combines_gap_within_merge_gap() -> None:
    segments = [
        Segment(0.0, 1.0),
        Segment(1.5, 2.5),
    ]

    assert merge_segments(segments, merge_gap=0.5) == [Segment(0.0, 2.5)]


def test_merge_segments_keeps_gap_larger_than_merge_gap() -> None:
    segments = [
        Segment(0.0, 1.0),
        Segment(1.6, 2.5),
    ]

    assert merge_segments(segments, merge_gap=0.5) == [
        Segment(0.0, 1.0),
        Segment(1.6, 2.5),
    ]


def test_filter_short_segments_removes_less_than_min_duration() -> None:
    segments = [
        Segment(0.0, 0.9),
        Segment(1.0, 2.0),
    ]

    assert filter_short_segments(segments, min_duration=1.0) == [Segment(1.0, 2.0)]


def test_detect_loud_segments_end_to_end_with_merge_and_filter() -> None:
    sample_rate = 4
    samples = np.array(
        [
            0.2,
            0.2,
            0.0,
            0.0,
            0.3,
            0.3,
            0.3,
            0.3,
            0.0,
            0.0,
        ],
        dtype=np.float32,
    )

    segments = detect_loud_segments(
        samples=samples,
        sample_rate=sample_rate,
        threshold=0.12,
        window_sec=0.5,
        min_duration=1.0,
        merge_gap=0.5,
    )

    assert segments == [Segment(0.0, 2.0)]
