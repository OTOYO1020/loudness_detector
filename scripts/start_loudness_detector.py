from __future__ import annotations

import argparse
import importlib.util
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def find_project_dir() -> Path:
    """Find the project root from this launcher script location."""

    return Path(__file__).resolve().parents[1]


def is_port_open(host: str, port: int) -> bool:
    """Return True when a local web server is already listening."""

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def ensure_runtime_dependencies() -> None:
    """Fail early when Python dependencies required by the web app are missing."""

    missing = []
    for module_name, package_name in [
        ("numpy", "numpy"),
        ("yt_dlp", "yt-dlp"),
    ]:
        if importlib.util.find_spec(module_name) is None:
            missing.append(package_name)

    if missing:
        packages = ", ".join(missing)
        raise RuntimeError(
            f"Missing Python package(s): {packages}. "
            "Run: python -m pip install -r requirements.txt"
        )


def start_server(project_dir: Path, host: str, port: int) -> subprocess.Popen[bytes]:
    """Start the web frontend server with the current Python interpreter."""

    return subprocess.Popen(
        [
            sys.executable,
            "-m",
            "app.web",
            "--host",
            host,
            "--port",
            str(port),
        ],
        cwd=project_dir,
    )


def parse_args() -> argparse.Namespace:
    """Parse launcher arguments shared by macOS and Windows wrappers."""

    parser = argparse.ArgumentParser(description="Start Loudness Detector and open the browser.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    return parser.parse_args()


def main() -> int:
    """Open the web app, starting the local server first when needed."""

    args = parse_args()
    project_dir = find_project_dir()
    url = f"http://{args.host}:{args.port}"

    try:
        ensure_runtime_dependencies()
    except RuntimeError as exc:
        print(exc)
        return 1

    if is_port_open(args.host, args.port):
        print(f"Loudness Detector is already running at {url}")
        webbrowser.open(url)
        return 0

    print(f"Starting Loudness Detector at {url}")
    print(f"Project: {project_dir}")
    process = start_server(project_dir, args.host, args.port)

    for _ in range(30):
        if process.poll() is not None:
            return process.returncode or 1
        if is_port_open(args.host, args.port):
            webbrowser.open(url)
            break
        time.sleep(0.2)

    try:
        return process.wait()
    except KeyboardInterrupt:
        process.terminate()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
