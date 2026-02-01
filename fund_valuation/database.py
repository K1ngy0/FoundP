import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from .config import get_config
from .logger import get_logger

logger = get_logger(__name__)


class Database:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        config = get_config()
        self.db_path = Path(db_path or config.database_path)
        self._initialize()

    @contextmanager
    def _connect(self) -> Iterable[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _initialize(self) -> None:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS funds (
                    code TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    latest_nav REAL,
                    change_rate REAL,
                    updated_at TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS fund_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL,
                    nav REAL NOT NULL,
                    market_value REAL,
                    timestamp TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS portfolios (
                    name TEXT PRIMARY KEY,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS portfolio_funds (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    portfolio_name TEXT NOT NULL,
                    code TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    FOREIGN KEY (portfolio_name) REFERENCES portfolios(name)
                )
                """
            )

    def upsert_fund(
        self,
        code: str,
        name: str,
        nav: Optional[float],
        change_rate: Optional[float],
        updated_at: Optional[str],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO funds (code, name, latest_nav, change_rate, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    name=excluded.name,
                    latest_nav=excluded.latest_nav,
                    change_rate=excluded.change_rate,
                    updated_at=excluded.updated_at
                """,
                (code, name, nav, change_rate, updated_at),
            )

    def list_funds(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM funds ORDER BY code").fetchall()
        return [dict(row) for row in rows]

    def get_fund(self, code: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM funds WHERE code = ?", (code,)).fetchone()
        return dict(row) if row else None

    def remove_fund(self, code: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM funds WHERE code = ?", (code,))

    def add_history(
        self,
        code: str,
        nav: float,
        market_value: Optional[float],
        timestamp: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO fund_history (code, nav, market_value, timestamp)
                VALUES (?, ?, ?, ?)
                """,
                (code, nav, market_value, timestamp),
            )

    def get_history(
        self,
        code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        days: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        query = "SELECT * FROM fund_history WHERE code = ?"
        params: List[Any] = [code]
        if days is not None:
            query += " AND timestamp >= datetime('now', ?)"
            params.append(f"-{days} days")
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date)
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date)
        query += " ORDER BY timestamp ASC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def create_portfolio(self, name: str) -> None:
        with self._connect() as conn:
            conn.execute("INSERT INTO portfolios (name) VALUES (?)", (name,))

    def list_portfolios(self) -> List[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT name FROM portfolios ORDER BY name").fetchall()
        return [row[0] for row in rows]

    def add_portfolio_fund(self, portfolio_name: str, code: str, quantity: float) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO portfolio_funds (portfolio_name, code, quantity)
                VALUES (?, ?, ?)
                """,
                (portfolio_name, code, quantity),
            )

    def get_portfolio_funds(self, portfolio_name: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT code, quantity FROM portfolio_funds
                WHERE portfolio_name = ?
                ORDER BY code
                """,
                (portfolio_name,),
            ).fetchall()
        return [dict(row) for row in rows]

    def export_fund(self, code: str) -> Dict[str, Any]:
        fund = self.get_fund(code)
        if not fund:
            raise ValueError(f"Fund {code} not found")
        history = self.get_history(code)
        return {"fund": fund, "history": history}

    def export_portfolio(self, name: str) -> Dict[str, Any]:
        funds = self.get_portfolio_funds(name)
        return {"portfolio": name, "funds": funds}

    def export_data(self, identifier: str) -> Dict[str, Any]:
        fund = self.get_fund(identifier)
        if fund:
            return self.export_fund(identifier)
        portfolios = self.list_portfolios()
        if identifier in portfolios:
            return self.export_portfolio(identifier)
        raise ValueError(f"Unknown fund or portfolio: {identifier}")
