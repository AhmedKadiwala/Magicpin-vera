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
    def do_GET(self):
        _ensure_bootstrapped()
        super().do_GET()

    def do_POST(self):
        _ensure_bootstrapped()
        super().do_POST()

