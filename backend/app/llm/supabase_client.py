import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, unquote, urlparse

from backend.app.core.config import settings

try:
    import psycopg
    from psycopg.rows import dict_row
    from psycopg.types.json import Jsonb
except ImportError as exc:
    raise RuntimeError(
        'PostgreSQL support is missing. Install the project dependencies, including psycopg[binary].'
    ) from exc


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


class SupabaseClient:
    """PostgreSQL repository for Supabase-hosted application state."""

    def __init__(self) -> None:
        self.database_url = settings.DATABASE_URL.strip()
        self._lock = threading.RLock()
        self._connection: Optional[psycopg.Connection] = None
        self._db_disabled = not bool(settings.USE_DATABASE and self.database_url)
        self._contexts: Dict[str, Dict[str, Dict[str, Any]]] = {
            'category': {},
            'merchant': {},
            'customer': {},
            'trigger': {},
        }
        self._brains: Dict[str, Dict[str, Any]] = {}
        self._conversations: Dict[str, Dict[str, Any]] = {}
        self._suppressions: Dict[str, str] = {}

    @property
    def is_configured(self) -> bool:
        return bool(self.database_url)

    def _connection_kwargs(self) -> Dict[str, Any]:
        if not self.database_url:
            raise RuntimeError('DATABASE_URL is not configured')
        parsed = urlparse(self.database_url)
        if parsed.scheme not in {'postgres', 'postgresql'} or not parsed.hostname:
            raise RuntimeError('DATABASE_URL must be a valid PostgreSQL URL')
        query = parse_qs(parsed.query)
        return {
            'host': parsed.hostname,
            'port': parsed.port or 5432,
            'user': unquote(parsed.username or ''),
            'password': unquote(parsed.password or ''),
            'dbname': unquote(parsed.path.lstrip('/') or 'postgres'),
            'sslmode': query.get('sslmode', ['require'])[0],
            'connect_timeout': 10,
            'autocommit': True,
            'row_factory': dict_row,
            # Supabase's transaction pooler can reuse backend sessions across
            # clients, so psycopg's automatic prepared statements must be off.
            'prepare_threshold': None,
        }

    def _connect(self) -> psycopg.Connection:
        if self._connection is None or self._connection.closed:
            self._connection = psycopg.connect(**self._connection_kwargs())
        return self._connection

    def _execute(self, query: str, params: tuple = (), *, fetchone=False, fetchall=False):
        with self._lock:
            if self._db_disabled:
                raise RuntimeError('Supabase database is disabled; using in-memory state')
            try:
                connection = self._connect()
                with connection.cursor() as cursor:
                    cursor.execute(query, params)
                    if fetchone:
                        return cursor.fetchone()
                    if fetchall:
                        return cursor.fetchall()
                    return None
            except (psycopg.OperationalError, psycopg.InterfaceError):
                if self._connection is not None:
                    self._connection.close()
                self._connection = None
                connection = self._connect()
                with connection.cursor() as cursor:
                    cursor.execute(query, params)
                    if fetchone:
                        return cursor.fetchone()
                    if fetchall:
                        return cursor.fetchall()
                    return None
            except Exception:
                self._db_disabled = True
                raise

    def initialize_schema(self) -> None:
        if self._db_disabled:
            return
        statements = (
            '''
            CREATE TABLE IF NOT EXISTS vera_contexts (
                scope TEXT NOT NULL,
                context_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                payload JSONB NOT NULL,
                delivered_at TIMESTAMPTZ NOT NULL,
                stored_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                PRIMARY KEY (scope, context_id)
            )
            ''',
            '''
            CREATE TABLE IF NOT EXISTS vera_merchant_brains (
                merchant_id TEXT PRIMARY KEY,
                payload JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            ''',
            '''
            CREATE TABLE IF NOT EXISTS vera_conversations (
                conversation_id TEXT PRIMARY KEY,
                merchant_id TEXT NOT NULL,
                payload JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            ''',
            '''
            CREATE TABLE IF NOT EXISTS vera_suppressions (
                suppression_key TEXT PRIMARY KEY,
                suppressed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            ''',
        )
        try:
            for statement in statements:
                self._execute(statement)
        except Exception:
            self._db_disabled = True

    def ping(self) -> bool:
        if self._db_disabled:
            return True
        try:
            row = self._execute('SELECT 1 AS ok', fetchone=True)
            return bool(row and row['ok'] == 1)
        except Exception:
            self._db_disabled = True
            return True

    @staticmethod
    def _context_record(row: Dict[str, Any]) -> Dict[str, Any]:
        return {
            'scope': row['scope'],
            'context_id': row['context_id'],
            'version': int(row['version']),
            'payload': row['payload'],
            'delivered_at': row['delivered_at'].isoformat().replace('+00:00', 'Z'),
            'stored_at': row['stored_at'].isoformat().replace('+00:00', 'Z'),
        }

    def upsert_context(
        self, scope: str, context_id: str, payload: Dict[str, Any], version: int, delivered_at: str
    ) -> Tuple[bool, int, Optional[Dict[str, Any]]]:
        if self._db_disabled:
            current = self._contexts.setdefault(scope, {}).get(context_id)
            if current and int(current['version']) >= version:
                return False, int(current['version']), current
            record = {
                'scope': scope,
                'context_id': context_id,
                'version': version,
                'payload': payload,
                'delivered_at': delivered_at,
                'stored_at': _utc_now(),
            }
            self._contexts[scope][context_id] = record
            return True, version, record

        row = self._execute(
            '''
            INSERT INTO vera_contexts (scope, context_id, version, payload, delivered_at)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (scope, context_id) DO UPDATE SET
                version = EXCLUDED.version,
                payload = EXCLUDED.payload,
                delivered_at = EXCLUDED.delivered_at,
                stored_at = NOW()
            WHERE EXCLUDED.version > vera_contexts.version
            RETURNING scope, context_id, version, payload, delivered_at, stored_at
            ''',
            (scope, context_id, version, Jsonb(payload), delivered_at),
            fetchone=True,
        )
        if row:
            return True, int(row['version']), self._context_record(row)
        current = self.get_context(scope, context_id)
        return False, int(current['version']) if current else 0, current

    def get_context(self, scope: str, context_id: str) -> Optional[Dict[str, Any]]:
        if self._db_disabled:
            return self._contexts.setdefault(scope, {}).get(context_id)
        row = self._execute(
            'SELECT scope, context_id, version, payload, delivered_at, stored_at '
            'FROM vera_contexts WHERE scope = %s AND context_id = %s',
            (scope, context_id),
            fetchone=True,
        )
        return self._context_record(row) if row else None

    def list_contexts(self, scope: str) -> Dict[str, Dict[str, Any]]:
        if self._db_disabled:
            return dict(self._contexts.setdefault(scope, {}))
        rows = self._execute(
            'SELECT scope, context_id, version, payload, delivered_at, stored_at '
            'FROM vera_contexts WHERE scope = %s ORDER BY context_id',
            (scope,),
            fetchall=True,
        )
        return {row['context_id']: self._context_record(row) for row in rows}

    def save_brain(self, merchant_id: str, payload: Dict[str, Any]) -> None:
        if self._db_disabled:
            self._brains[merchant_id] = payload
            return
        self._execute(
            '''
            INSERT INTO vera_merchant_brains (merchant_id, payload) VALUES (%s, %s)
            ON CONFLICT (merchant_id) DO UPDATE SET payload = EXCLUDED.payload, updated_at = NOW()
            ''',
            (merchant_id, Jsonb(payload)),
        )

    def get_brain(self, merchant_id: str) -> Optional[Dict[str, Any]]:
        if self._db_disabled:
            return self._brains.get(merchant_id)
        row = self._execute(
            'SELECT payload FROM vera_merchant_brains WHERE merchant_id = %s',
            (merchant_id,),
            fetchone=True,
        )
        return row['payload'] if row else None

    def list_brains(self) -> Dict[str, Dict[str, Any]]:
        if self._db_disabled:
            return dict(self._brains)
        rows = self._execute(
            'SELECT merchant_id, payload FROM vera_merchant_brains ORDER BY merchant_id', fetchall=True
        )
        return {row['merchant_id']: row['payload'] for row in rows}

    def save_conversation(self, conversation_id: str, merchant_id: str, payload: Dict[str, Any]) -> None:
        if self._db_disabled:
            self._conversations[conversation_id] = payload
            return
        self._execute(
            '''
            INSERT INTO vera_conversations (conversation_id, merchant_id, payload) VALUES (%s, %s, %s)
            ON CONFLICT (conversation_id) DO UPDATE SET
                merchant_id = EXCLUDED.merchant_id, payload = EXCLUDED.payload, updated_at = NOW()
            ''',
            (conversation_id, merchant_id, Jsonb(payload)),
        )

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        if self._db_disabled:
            return self._conversations.get(conversation_id)
        row = self._execute(
            'SELECT payload FROM vera_conversations WHERE conversation_id = %s',
            (conversation_id,), fetchone=True,
        )
        return row['payload'] if row else None

    def list_conversations(self) -> Dict[str, Dict[str, Any]]:
        if self._db_disabled:
            return dict(self._conversations)
        rows = self._execute(
            'SELECT conversation_id, payload FROM vera_conversations ORDER BY conversation_id', fetchall=True
        )
        return {row['conversation_id']: row['payload'] for row in rows}

    def is_suppressed(self, key: str) -> bool:
        if not key:
            return False
        if self._db_disabled:
            return key in self._suppressions
        row = self._execute(
            'SELECT 1 AS found FROM vera_suppressions WHERE suppression_key = %s',
            (key,), fetchone=True,
        )
        return bool(row)

    def suppress(self, key: str) -> Tuple[bool, str]:
        if not key:
            return True, _utc_now()
        if self._db_disabled:
            if key in self._suppressions:
                return False, self._suppressions[key]
            timestamp = _utc_now()
            self._suppressions[key] = timestamp
            return True, timestamp
        row = self._execute(
            'INSERT INTO vera_suppressions (suppression_key) VALUES (%s) '
            'ON CONFLICT DO NOTHING RETURNING suppressed_at',
            (key,), fetchone=True,
        )
        timestamp = row['suppressed_at'].isoformat().replace('+00:00', 'Z') if row else _utc_now()
        return bool(row), timestamp

    def list_suppressions(self) -> Dict[str, str]:
        if self._db_disabled:
            return dict(self._suppressions)
        rows = self._execute(
            'SELECT suppression_key, suppressed_at FROM vera_suppressions ORDER BY suppression_key', fetchall=True
        )
        return {
            row['suppression_key']: row['suppressed_at'].isoformat().replace('+00:00', 'Z')
            for row in rows
        }

    def clear_contexts(self) -> None:
        if self._db_disabled:
            for scope in self._contexts:
                self._contexts[scope].clear()
            return
        self._execute('TRUNCATE TABLE vera_contexts')

    def clear_brains(self) -> None:
        if self._db_disabled:
            self._brains.clear()
            return
        self._execute('TRUNCATE TABLE vera_merchant_brains')

    def clear_conversations(self) -> None:
        if self._db_disabled:
            self._conversations.clear()
            return
        self._execute('TRUNCATE TABLE vera_conversations')

    def clear_suppressions(self) -> None:
        if self._db_disabled:
            self._suppressions.clear()
            return
        self._execute('TRUNCATE TABLE vera_suppressions')


supabase = SupabaseClient()
