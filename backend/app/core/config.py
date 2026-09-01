import os
from pathlib import Path

from pydantic import BaseModel, Field


def _load_local_env(path: Path) -> None:
    """Load simple KEY=VALUE settings without overriding the process environment."""
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if value and value[0:1] == value[-1:] and value.startswith(('"', "'")):
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


_load_local_env(Path(__file__).resolve().parents[3] / '.env')

class Settings(BaseModel):
    APP_NAME: str = 'Magicpin VERA AI Engine'
    VERSION: str = '2.0.0'
    TEAM_NAME: str = 'Vera-Pro-Deepmind'
    TEAM_MEMBERS: list[str] = Field(default_factory=lambda: ['Principal AI Engineer'])
    MODEL_NAME: str = os.getenv('LLM_MODEL', 'gpt-4o')
    LLM_PROVIDER: str = os.getenv('LLM_PROVIDER', 'openai')
    LLM_API_KEY: str = os.getenv('LLM_API_KEY', '')
    LLM_BASE_URL: str = os.getenv('LLM_BASE_URL', 'https://api.openai.com/v1')
    LLM_TEMPERATURE: float = 0.0
    LLM_TIMEOUT: int = int(os.getenv('LLM_TIMEOUT', '20'))
    DATABASE_URL: str = os.getenv('DATABASE_URL', '')
    USE_DATABASE: bool = os.getenv('USE_DATABASE', '').lower() in {'1', 'true', 'yes'}
    OLLAMA_URL: str = os.getenv('OLLAMA_URL', 'http://localhost:11434')
    HOST: str = os.getenv('HOST', '0.0.0.0')
    PORT: int = int(os.getenv('PORT', '8080'))
    TICK_TIMEOUT_SECONDS: float = float(os.getenv('LLM_TIMEOUT', '20'))
    REPLY_TIMEOUT_SECONDS: float = float(os.getenv('LLM_TIMEOUT', '20'))
    LLM_TIMEOUT_SECONDS: float = float(os.getenv('LLM_TIMEOUT', '20'))
    MAX_ACTIONS_PER_TICK: int = 20
    CRITIC_MIN_SCORE: float = 7.0
    ENABLE_CRITIC: bool = True
    ENABLE_EVIDENCE_GRAPH: bool = True

settings = Settings()
