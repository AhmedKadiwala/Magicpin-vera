import json
import urllib.request
import urllib.error
import logging
import re
import time

from backend.app.core.config import settings


logger = logging.getLogger(__name__)


class LLMRequestError(RuntimeError):
    """Raised when the configured OpenAI-compatible LLM cannot be called."""

class OpenRouterClient:
    def __init__(self):
        self.api_key = settings.LLM_API_KEY.strip()
        self.url = settings.LLM_BASE_URL.rstrip('/')
        self.model = settings.MODEL_NAME
        self.temp = settings.LLM_TEMPERATURE
        self.timeout = settings.LLM_TIMEOUT

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.url and self.model)

    def _chat_completions_url(self) -> str:
        if self.url.endswith('/chat/completions'):
            return self.url
        return self.url + '/chat/completions'
    
    def call(
        self,
        system: str,
        user: str,
        max_tokens: int = 700,
        response_format: dict | None = None,
    ) -> str:
        if not self.is_configured:
            raise LLMRequestError(
                'LLM is not configured. Set LLM_API_KEY, LLM_BASE_URL, and LLM_MODEL.'
            )

        request_body = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': system},
                {'role': 'user', 'content': user},
            ],
            'temperature': self.temp,
            'max_tokens': max_tokens,
            'reasoning': {'effort': 'none'},
            'provider': {'sort': 'throughput'},
        }
        if response_format is not None:
            request_body['response_format'] = response_format
        data = json.dumps(request_body).encode('utf-8')
        req = urllib.request.Request(
            self._chat_completions_url(),
            data=data,
            headers={
                'Authorization': 'Bearer ' + self.api_key,
                'Content-Type': 'application/json',
            },
            method='POST',
        )

        res = None
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    res = json.loads(r.read().decode())
                embedded_error = res.get('error') if isinstance(res, dict) else None
                embedded_code = embedded_error.get('code') if isinstance(embedded_error, dict) else None
                if embedded_error and embedded_code in {429, 502, 503} and attempt == 0:
                    time.sleep(0.6)
                    continue
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode('utf-8', errors='replace')[:500]
                if exc.code in {429, 502, 503} and attempt == 0:
                    logger.warning('Transient LLM HTTP %s; retrying once', exc.code)
                    time.sleep(0.6)
                    continue
                logger.error('LLM HTTP request failed with status %s: %s', exc.code, detail)
                raise LLMRequestError(f'LLM returned HTTP {exc.code}') from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                logger.error('LLM connection failed: %s', exc)
                raise LLMRequestError(f'LLM connection failed: {exc}') from exc
            except (ValueError, KeyError, TypeError) as exc:
                logger.error('LLM returned an invalid response: %s', exc)
                raise LLMRequestError('LLM returned an invalid response') from exc

        try:
            content = res['choices'][0]['message']['content']
        except (KeyError, IndexError, TypeError) as exc:
            logger.error('LLM response has no assistant content: %r', res)
            raise LLMRequestError('LLM response has no assistant content') from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMRequestError('LLM returned empty assistant content')
        return content.strip()

    def call_json(self, system: str, user: str, max_tokens: int = 700) -> dict:
        content = self.call(
            system,
            user,
            max_tokens=max_tokens,
            response_format={'type': 'json_object'},
        )
        match = re.search(r'\{[\s\S]*\}', content)
        if not match:
            raise LLMRequestError('LLM response did not contain a JSON object')
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise LLMRequestError('LLM response contained invalid JSON') from exc
        if not isinstance(parsed, dict):
            raise LLMRequestError('LLM JSON response was not an object')
        return parsed

llm = OpenRouterClient()
