from __future__ import annotations

import argparse
import json
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.audio import AudioError
from app.service import analyze_youtube_url


STATIC_DIR = Path(__file__).parent / "static"


def _validate_number(value: Any, name: str, minimum: float, maximum: float | None = None) -> float:
    """Convert and validate numeric values received from the browser."""

    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a number") from exc

    if number < minimum:
        raise ValueError(f"{name} must be {minimum} or greater")
    if maximum is not None and number > maximum:
        raise ValueError(f"{name} must be {maximum} or less")
    return number


class LoudnessRequestHandler(BaseHTTPRequestHandler):
    """Serve the frontend and handle YouTube loudness analysis requests."""

    def do_GET(self) -> None:
        """Serve the single-page frontend and static assets."""

        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            self._send_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
        elif parsed.path == "/styles.css":
            self._send_file(STATIC_DIR / "styles.css", "text/css; charset=utf-8")
        elif parsed.path == "/app.js":
            self._send_file(STATIC_DIR / "app.js", "application/javascript; charset=utf-8")
        else:
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        """Run analysis for JSON requests sent by the frontend."""

        if urlparse(self.path).path != "/api/analyze":
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            request_body = self.rfile.read(content_length)
            data = json.loads(request_body.decode("utf-8"))

            url = str(data.get("url", "")).strip()
            if not url:
                raise ValueError("YouTube URL is required")

            threshold = _validate_number(data.get("threshold"), "threshold", 0.0, 1.0)
            window = _validate_number(data.get("window"), "window", 0.01)
            min_duration = _validate_number(data.get("minDuration", 1.0), "min-duration", 0.0)
            merge_gap = _validate_number(data.get("mergeGap", 0.5), "merge-gap", 0.0)

            payload = analyze_youtube_url(
                url=url,
                threshold=threshold,
                window=window,
                min_duration=min_duration,
                merge_gap=merge_gap,
            )
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON request"}, status=HTTPStatus.BAD_REQUEST)
        except (AudioError, ValueError) as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            self._send_json({"error": f"Unexpected error: {exc}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
        else:
            self._send_json(payload)

    def log_message(self, format: str, *args: Any) -> None:
        """Keep server logs compact while preserving useful request lines."""

        print(f"{self.address_string()} - {format % args}", file=sys.stderr)

    def _send_file(self, file_path: Path, content_type: str) -> None:
        """Send a static file response."""

        if not file_path.exists():
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            return

        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        """Send a JSON response to the browser."""

        content = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse web server arguments."""

    parser = argparse.ArgumentParser(description="Start the loudness detector web frontend.")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind")
    parser.add_argument("--port", default=8000, type=int, help="Port to bind")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Start the web frontend server."""

    args = parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), LoudnessRequestHandler)
    print(f"Serving loudness detector at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
