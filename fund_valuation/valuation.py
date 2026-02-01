from dataclasses import dataclass
from typing import Dict, List, Optional

from .database import Database
from .fund_crawler import FundInfo


@dataclass
class FundValuation:
    code: str
    name: str
    nav: float
    change_rate: float
    market_value: float


@dataclass
class PortfolioValuation:
    name: str
    total_value: float
    change_rate: float
    components: List[Dict[str, float]]


class ValuationService:
    def __init__(self, database: Optional[Database] = None) -> None:
        self.database = database or Database()

    def value_fund(self, fund: FundInfo, quantity: float = 1.0) -> FundValuation:
        market_value = fund.nav * quantity
        return FundValuation(
            code=fund.code,
            name=fund.name,
            nav=fund.nav,
            change_rate=fund.change_rate,
            market_value=market_value,
        )

    def value_portfolio(self, name: str, fund_infos: Dict[str, FundInfo]) -> PortfolioValuation:
        holdings = self.database.get_portfolio_funds(name)
        if not holdings:
            raise ValueError(f"Portfolio {name} has no funds")
        total_value = 0.0
        weighted_change = 0.0
        components: List[Dict[str, float]] = []
        for holding in holdings:
            code = holding["code"]
            quantity = holding["quantity"]
            info = fund_infos.get(code)
            if not info:
                raise ValueError(f"Missing fund info for {code}")
            value = info.nav * quantity
            total_value += value
        for holding in holdings:
            code = holding["code"]
            quantity = holding["quantity"]
            info = fund_infos[code]
            value = info.nav * quantity
            weight = value / total_value if total_value else 0
            weighted_change += info.change_rate * weight
            components.append(
                {
                    "code": code,
                    "name": info.name,
                    "quantity": quantity,
                    "value": round(value, 4),
                    "weight": round(weight, 4),
                    "change_rate": info.change_rate,
                }
            )
        return PortfolioValuation(
            name=name,
            total_value=round(total_value, 4),
            change_rate=round(weighted_change, 4),
            components=components,
        )

    def compare_history(self, history: List[Dict[str, float]]) -> Dict[str, float]:
        if len(history) < 2:
            return {"change": 0.0, "change_rate": 0.0}
        start = history[0]["nav"]
        end = history[-1]["nav"]
        change = end - start
        change_rate = change / start * 100 if start else 0
        return {"change": round(change, 4), "change_rate": round(change_rate, 4)}
