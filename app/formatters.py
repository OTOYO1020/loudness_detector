from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.models import Segment


def format_mm_ss(seconds: float) -> str:
    """Format seconds as mm:ss, rounding to the nearest display second."""

    rounded_seconds = int(round(seconds))
    minutes, secs = divmod(rounded_seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


def format_h_mm_ss(seconds: float) -> str:
    """Format seconds as h:mm:ss, rounding to the nearest display second."""

    rounded_seconds = int(round(seconds))
    hours, remainder = divmod(rounded_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"


def format_segment_label(segment: Segment) -> str:
    """Format a segment as an mm:ss - mm:ss label."""

    return f"{format_mm_ss(segment.start_sec)} - {format_mm_ss(segment.end_sec)}"


def segment_to_json(segment: Segment) -> dict[str, str]:
    """Convert a segment into the JSON object expected by the CLI."""

    return {
        "start": format_h_mm_ss(segment.start_sec),
        "end": format_h_mm_ss(segment.end_sec),
        "label": f"{format_h_mm_ss(segment.start_sec)} - {format_h_mm_ss(segment.end_sec)}",
    }


def build_result_payload(
    input_path: str,
    threshold: float,
    window: float,
    segments: list[Segment],
) -> dict[str, Any]:
    """Build the top-level JSON payload for detected segments."""

    return {
        "input": input_path,
        "threshold": threshold,
        "window": window,
        "segments": [segment_to_json(segment) for segment in segments],
    }


def write_json_result(payload: dict[str, Any], json_out: Path) -> None:
    """Write detection results to a UTF-8 JSON file."""

    json_out.parent.mkdir(parents=True, exist_ok=True)
    json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
