import requests
import json
from typing import Dict, List, Any
import time

class SimulatorHarness:
    def __init__(self, bot_url: str = 'http://localhost:8080'):
        self.bot_url = bot_url
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})

    def healthz(self) -> tuple:
        try:
            start = time.time()
            res = self.session.get(f'{self.bot_url}/v1/healthz', timeout=5)
            latency = (time.time() - start) * 1000
            data = res.json()
            return data, None, latency
        except Exception as e:
            return None, str(e), 0

    def metadata(self) -> tuple:
        try:
            res = self.session.get(f'{self.bot_url}/v1/metadata', timeout=5)
            return res.json(), None, 0
        except Exception as e:
            return None, str(e), 0

    def push_context(self, scope: str, context_id: str, version: int, payload: Dict[str, Any]) -> tuple:
        try:
            start = time.time()
            body = {
                'scope': scope,
                'context_id': context_id,
                'version': version,
                'payload': payload,
                'delivered_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            }
            res = self.session.post(f'{self.bot_url}/v1/context', json=body, timeout=5)
            latency = (time.time() - start) * 1000
            return res.json(), None, latency
        except Exception as e:
            return None, str(e), 0

    def tick(self, available_triggers: List[str]) -> tuple:
        try:
            start = time.time()
            body = {
                'now': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'available_triggers': available_triggers
            }
            res = self.session.post(f'{self.bot_url}/v1/tick', json=body, timeout=25)
            latency = (time.time() - start) * 1000
            return res.json(), None, latency
        except Exception as e:
            return None, str(e), 0

    def reply(self, conversation_id: str, merchant_id: str, message: str, turn_number: int) -> tuple:
        try:
            start = time.time()
            body = {
                'conversation_id': conversation_id,
                'merchant_id': merchant_id,
                'from_role': 'merchant',
                'message': message,
                'received_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                'turn_number': turn_number
            }
            res = self.session.post(f'{self.bot_url}/v1/reply', json=body, timeout=25)
            latency = (time.time() - start) * 1000
            return res.json(), None, latency
        except Exception as e:
            return None, str(e), 0

simulator_harness = SimulatorHarness()
