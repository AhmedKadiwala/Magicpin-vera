import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from backend.app.schemas.api import ContextPushRequest, TickRequest, ReplyRequest
from backend.app.docs import root_response, openapi_schema, swagger_ui_html
from backend.app.services.context_service import context_service
from backend.app.services.tick_service import tick_service
from backend.app.services.reply_service import reply_service
from backend.app.services.health_service import health_service
from backend.app.stores.context_store import context_store
from backend.app.stores.merchant_brain_store import merchant_brain_store
from backend.app.stores.conversation_store import conversation_store
from backend.app.stores.suppression_store import suppression_store
from backend.app.core.config import settings
from backend.app.llm.supabase_client import supabase

logger = logging.getLogger(__name__)

_bootstrapped = False


def _ensure_bootstrapped() -> None:
    global _bootstrapped

    if not _bootstrapped:
        supabase.initialize_schema()
        if not supabase.ping():
            raise RuntimeError('Supabase database health check failed')
        _bootstrapped = True


class VeraRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, data: dict, status_code: int = 200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html: str, status_code: int = 200):
        body = html.encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def _send_no_content(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        if path == '':
            self._send_json(root_response())
        elif path == '/docs':
            self._send_html(swagger_ui_html())
        elif path == '/openapi.json':
            self._send_json(openapi_schema())
        elif path in ('/favicon.ico', '/favicon.png'):
            self._send_no_content()
        elif path == '/v1/healthz' or path == '/healthz':
            _ensure_bootstrapped()
            resp = health_service.get_healthz()
            self._send_json(resp.model_dump())
        elif path == '/v1/metadata' or path == '/metadata':
            _ensure_bootstrapped()
            resp = health_service.get_metadata()
            self._send_json(resp.model_dump())
        # DEV API ENDPOINTS
        elif path == '/dev/contexts':
            _ensure_bootstrapped()
            scope = parse_qs(parsed.query).get('scope', [None])[0]
            if scope:
                data = context_store.list_contexts(scope)
            else:
                data = {s: context_store.list_contexts(s) for s in ['category', 'merchant', 'customer', 'trigger']}
            self._send_json({'status': 'ok', 'data': data})
        elif path == '/dev/brains':
            _ensure_bootstrapped()
            brains = {mid: brain.model_dump() for mid, brain in merchant_brain_store.list_brains().items()}
            self._send_json({'status': 'ok', 'data': brains})
        elif path == '/dev/conversations':
            _ensure_bootstrapped()
            convos = conversation_store.list_conversations()
            self._send_json({'status': 'ok', 'data': convos})
        elif path == '/dev/suppression':
            _ensure_bootstrapped()
            self._send_json({'status': 'ok', 'data': list(suppression_store.list_suppressions().keys())})
        else:
            self._send_json({'error': 'Not Found', 'path': path}, status_code=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')
        content_length = int(self.headers.get('Content-Length', 0))
        
        body_bytes = self.rfile.read(content_length) if content_length > 0 else b'{}'
        try:
            body_json = json.loads(body_bytes.decode('utf-8'))
        except Exception as e:
            self._send_json({'accepted': False, 'reason': 'invalid_json', 'details': str(e)}, status_code=400)
            return

        if path == '/v1/context':
            _ensure_bootstrapped()
            try:
                req = ContextPushRequest(**body_json)
                res = context_service.process_context_push(req)
                status = 200 if res.accepted else (409 if res.reason == 'stale_version' else 400)
                self._send_json(res.model_dump(exclude_none=True), status_code=status)
            except Exception as e:
                self._send_json({'accepted': False, 'reason': 'invalid_request', 'details': str(e)}, status_code=400)

        elif path == '/v1/tick':
            _ensure_bootstrapped()
            try:
                req = TickRequest(**body_json)
                res = tick_service.process_tick(req)
                self._send_json(res.model_dump())
            except Exception as e:
                logger.exception('Tick processing failed')
                self._send_json({'actions': [], 'error': str(e)}, status_code=200)

        elif path == '/v1/reply':
            _ensure_bootstrapped()
            try:
                req = ReplyRequest(**body_json)
                res = reply_service.process_reply(req)
                self._send_json(res.model_dump(exclude_none=True))
            except Exception as e:
                logger.exception('Reply processing failed')
                self._send_json({'action': 'end', 'rationale': f'Error processing reply: {str(e)}'}, status_code=200)

        elif path == '/v1/teardown' or path == '/dev/teardown':
            _ensure_bootstrapped()
            context_store.clear()
            merchant_brain_store.clear()
            conversation_store.clear()
            suppression_store.clear()
            self._send_json({'status': 'wiped'})

        else:
            self._send_json({'error': 'Not Found', 'path': path}, status_code=404)

    def log_message(self, format, *args):
        # Silence default HTTP server logging for performance
        pass

def run_server(host: str = settings.HOST, port: int = settings.PORT):
    server_address = (host, port)
    httpd = ThreadingHTTPServer(server_address, VeraRequestHandler)
    print(f"Vera AI Server listening on {host}:{port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("Server stopped.")

if __name__ == '__main__':
    run_server()
