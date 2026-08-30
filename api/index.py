import json
from urllib.parse import urlparse

from backend.app.llm.supabase_client import supabase
from backend.app.server import VeraRequestHandler


_bootstrapped = False


def _ensure_bootstrapped() -> None:
    global _bootstrapped

    if not _bootstrapped:
        supabase.initialize_schema()

        if not supabase.ping():
            raise RuntimeError("Supabase database health check failed")

        _bootstrapped = True


class handler(VeraRequestHandler):
    def _send_json(self, data: dict, status_code: int = 200) -> None:
        body = json.dumps(data).encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

        self.wfile.write(body)

    def _send_no_content(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path

        # Root endpoint for Vercel/browser requests
        if path in ("", "/"):
            self._send_json(
                {
                    "status": "ok",
                    "service": "VERA API",
                    "message": "VERA backend is running successfully",
                },
            )
            return

        # Browsers automatically request these.
        # Avoid unnecessary 404 logs.
        if path in ("/favicon.ico", "/favicon.png"):
            self._send_no_content()
            return

        # Bootstrap database only for actual API requests.
        _ensure_bootstrapped()

        super().do_GET()

    def do_POST(self):
        _ensure_bootstrapped()

        super().do_POST()
