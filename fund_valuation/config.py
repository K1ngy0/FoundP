import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    database_path: Path
    cache_ttl_seconds: int
    max_retries: int
    request_timeout: int
    scheduler_state_path: Path
    log_level: str


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB_PATH = PROJECT_ROOT / "funds.db"
DEFAULT_SCHEDULER_STATE = PROJECT_ROOT / "scheduler_state.json"


def get_config() -> Config:
    db_path = Path(os.getenv("FUND_DB_PATH", DEFAULT_DB_PATH))
    cache_ttl = int(os.getenv("FUND_CACHE_TTL", "60"))
    max_retries = int(os.getenv("FUND_MAX_RETRIES", "3"))
    request_timeout = int(os.getenv("FUND_REQUEST_TIMEOUT", "10"))
    scheduler_state = Path(os.getenv("FUND_SCHEDULER_STATE", DEFAULT_SCHEDULER_STATE))
    log_level = os.getenv("FUND_LOG_LEVEL", "INFO")
    return Config(
        database_path=db_path,
        cache_ttl_seconds=cache_ttl,
        max_retries=max_retries,
        request_timeout=request_timeout,
        scheduler_state_path=scheduler_state,
        log_level=log_level,
    )
