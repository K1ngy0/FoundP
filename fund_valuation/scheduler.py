import json
from pathlib import Path
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.blocking import BlockingScheduler

from .config import get_config
from .database import Database
from .fund_crawler import FundCrawler
from .logger import get_logger

logger = get_logger(__name__)


class FundScheduler:
    def __init__(self, database: Optional[Database] = None, run_in_background: bool = True) -> None:
        self.config = get_config()
        self.database = database or Database()
        self.crawler = FundCrawler()
        self.run_in_background = run_in_background
        self.scheduler = (
            BackgroundScheduler() if run_in_background else BlockingScheduler()
        )

    def _state_path(self) -> Path:
        return self.config.scheduler_state_path

    def _save_state(self, running: bool) -> None:
        self._state_path().write_text(json.dumps({"running": running}))

    def _load_state(self) -> bool:
        if not self._state_path().exists():
            return False
        try:
            state = json.loads(self._state_path().read_text())
            return bool(state.get("running"))
        except json.JSONDecodeError:
            return False

    def _update(self) -> None:
        funds = self.database.list_funds()
        codes = [fund["code"] for fund in funds]
        if not codes:
            logger.info("No funds to update")
            return
        infos = self.crawler.fetch_funds(codes)
        for info in infos:
            logger.info("Updating %s", info.code)
            self.database.upsert_fund(info.code, info.name, info.nav, info.change_rate, info.timestamp)
            self.database.add_history(info.code, info.nav, None, info.timestamp)

    def start(self) -> None:
        if self._load_state():
            logger.warning("Scheduler already running")
            return
        self.scheduler.add_job(self._update, "interval", minutes=1)
        self._save_state(True)
        logger.info("Scheduler started")
        self.scheduler.start()

    def stop(self) -> None:
        if not self._load_state():
            logger.warning("Scheduler not running")
            return
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
        self._save_state(False)
        logger.info("Scheduler stopped")

    def status(self) -> bool:
        return self._load_state()
