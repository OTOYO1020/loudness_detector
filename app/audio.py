from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from numpy.typing import NDArray


SUPPORTED_EXTENSIONS = {".mp4", ".mp3", ".wav"}


class AudioError(Exception):
    """Raised when audio conversion or loading fails."""


def ensure_supported_input(input_path: Path) -> None:
    """Validate that the input file exists and has a supported extension."""

    if not input_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")
    if not input_path.is_file():
        raise AudioError(f"Input path is not a file: {input_path}")
    if input_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise AudioError(f"Unsupported input format: {input_path.suffix}. Supported: {supported}")


def ensure_ffmpeg_available() -> None:
    """Check that ffmpeg is available on PATH."""

    if shutil.which("ffmpeg") is None:
        raise AudioError("ffmpeg was not found. Please install ffmpeg and ensure it is on PATH.")


def download_youtube_media(url: str, output_dir: Path) -> Path:
    """Download a YouTube URL to a local media file using yt-dlp."""

    try:
        from yt_dlp import YoutubeDL
        from yt_dlp.utils import DownloadError
    except ImportError as exc:
        raise AudioError("yt-dlp is not installed. Please run: pip install -r requirements.txt") from exc

    output_template = str(output_dir / "%(id)s.%(ext)s")
    options = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            downloaded_path = Path(ydl.prepare_filename(info))
    except DownloadError as exc:
        raise AudioError(f"YouTube download failed: {exc}") from exc

    if not downloaded_path.exists():
        raise AudioError(f"YouTube download did not produce a file: {downloaded_path}")

    return downloaded_path


def convert_to_mono_16k_wav(
    input_path: Path,
    output_path: Path,
    *,
    validate_extension: bool = True,
) -> Path:
    """Convert an input media file to mono 16 kHz WAV using ffmpeg."""

    if validate_extension:
        ensure_supported_input(input_path)
    elif not input_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {input_path}")

    ensure_ffmpeg_available()

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-vn",
        str(output_path),
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except subprocess.CalledProcessError as exc:
        raise AudioError(f"ffmpeg conversion failed: {exc.stderr.strip()}") from exc

    return output_path


def load_wav_float32(wav_path: Path) -> tuple[NDArray[np.float32], int]:
    """Load mono PCM WAV data and normalize it to float32 in the -1.0..1.0 range."""

    try:
        with wave.open(str(wav_path), "rb") as wav_file:
            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()
            frame_count = wav_file.getnframes()
            raw = wav_file.readframes(frame_count)
    except wave.Error as exc:
        raise AudioError(f"Failed to read WAV file: {wav_path}") from exc

    if channels != 1:
        raise AudioError(f"Expected mono WAV, got {channels} channels")

    if sample_width == 1:
        samples = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sample_width == 2:
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    elif sample_width == 4:
        samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
    else:
        raise AudioError(f"Unsupported WAV sample width: {sample_width} bytes")

    return samples.astype(np.float32, copy=False), sample_rate
