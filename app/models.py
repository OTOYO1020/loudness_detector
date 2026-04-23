from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """Represents a detected time range in seconds."""

    start_sec: float
    end_sec: float
