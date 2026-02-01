from fund_valuation.database import Database
from fund_valuation.fund_crawler import FundInfo
from fund_valuation.valuation import ValuationService


def test_value_portfolio(tmp_path):
    db_path = tmp_path / "test.db"
    database = Database(db_path)
    database.create_portfolio("portfolio")
    database.add_portfolio_fund("portfolio", "000001", 10)
    fund_info = FundInfo(code="000001", name="Test Fund", nav=1.5, change_rate=2.0, timestamp="2025-01-01")
    service = ValuationService(database)
    valuation = service.value_portfolio("portfolio", {"000001": fund_info})
    assert valuation.total_value == 15.0
    assert valuation.components[0]["weight"] == 1.0
