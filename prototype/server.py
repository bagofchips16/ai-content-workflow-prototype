"""
Simple Local Web App & Webhook Server for the AI Content Generation Workflow.

Uses ONLY Python's built-in standard library (no pip install needed!).
Run with:
    python server.py
Then open http://localhost:8000 in your browser.
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from diversity import CONTENT_STYLES, DiversityManager
from workflow import (
    BASE_DIR,
    DEFAULT_HISTORY_PATH,
    DEFAULT_OUTPUT_DIR,
    execute_workflow,
    load_dotenv,
)


STATIC_DIR = BASE_DIR / "static"


class WorkflowHTTPHandler(BaseHTTPRequestHandler):
    """Serves the beginner-friendly Web UI and JSON Webhook/API endpoints."""

    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, file_path: Path) -> None:
        if not file_path.exists() or not file_path.is_file():
            self._send_json({"error": "File not found"}, status=HTTPStatus.NOT_FOUND)
            return
        mime, _ = mimetypes.guess_type(str(file_path))
        if file_path.suffix.lower() == ".svg":
            mime = "image/svg+xml"
        elif file_path.suffix.lower() == ".md":
            mime = "text/markdown; charset=utf-8"
        content_type = mime or "application/octet-stream"
        data = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path in ("/", "/index.html"):
            self._send_file(STATIC_DIR / "index.html")
            return

        if path == "/api/health":
            load_dotenv(BASE_DIR / ".env")
            has_key = bool((os.environ.get("OPENAI_API_KEY") or "").strip())
            self._send_json(
                {
                    "status": "ok",
                    "mode": "Live OpenAI Mode" if has_key else "Demo Mode (No API Key Needed)",
                    "has_env_api_key": has_key,
                    "styles": list(CONTENT_STYLES.values()),
                }
            )
            return

        if path == "/api/history":
            manager = DiversityManager(DEFAULT_HISTORY_PATH)
            history = list(reversed(manager.load_history()))
            self._send_json({"runs": history})
            return

        if path.startswith("/outputs/"):
            rel = path[len("/outputs/") :].lstrip("/")
            candidate = (DEFAULT_OUTPUT_DIR / rel).resolve()
            # Prevent path traversal outside the outputs folder.
            if DEFAULT_OUTPUT_DIR.resolve() not in candidate.parents:
                self._send_json({"error": "Invalid path"}, status=HTTPStatus.FORBIDDEN)
                return
            self._send_file(candidate)
            return

        self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/generate":
            self._send_json({"error": "Unknown endpoint"}, status=HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            payload = json.loads(raw_body)
        except (ValueError, json.JSONDecodeError):
            self._send_json(
                {"error": "Request body must be valid JSON, e.g. {\"topic\": \"Remote work\"}"},
                status=HTTPStatus.BAD_REQUEST,
            )
            return

        topic = str(payload.get("topic", ""))
        style = str(payload.get("style", "auto"))
        api_key = str(payload.get("api_key", "")).strip() or None
        simulate_error = bool(payload.get("simulate_error", False))

        try:
            result = execute_workflow(
                topic=topic,
                requested_style=style,
                api_key=api_key,
                simulate_error=simulate_error,
            )
            result["urls"] = {
                "image": f"/outputs/{result['run_id']}/{result['files']['image']}",
                "article": f"/outputs/{result['run_id']}/{result['files']['article']}",
                "metadata": f"/outputs/{result['run_id']}/{result['files']['metadata']}",
            }
            self._send_json(result, status=HTTPStatus.OK)
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
        except Exception as exc:
            self._send_json(
                {"error": f"Workflow failed after retries: {exc}"},
                status=HTTPStatus.INTERNAL_SERVER_ERROR,
            )

    def log_message(self, format: str, *args: object) -> None:
        # Clean concise console logging
        sys.stdout.write(f"[Server] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    server = ThreadingHTTPServer((host, port), WorkflowHTTPHandler)
    mode = "Live OpenAI Mode" if os.environ.get("OPENAI_API_KEY") else "Demo Mode (Works Offline)"
    print("=" * 64)
    print("  AI Content Generation Workflow Prototype")
    print(f"  Mode     : {mode}")
    print(f"  Web Form : http://{host}:{port}")
    print(f"  Webhook  : POST http://{host}:{port}/api/generate")
    print("  Press Ctrl+C to stop.")
    print("=" * 64)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    main()
