from fund_valuation.database import Database


def test_database_crud(tmp_path):
    db_path = tmp_path / "test.db"
    database = Database(db_path)
    database.upsert_fund("000001", "Test Fund", 1.23, 0.5, "2025-01-01")
    fund = database.get_fund("000001")
    assert fund["name"] == "Test Fund"
    database.add_history("000001", 1.23, 100.0, "2025-01-01")
    history = database.get_history("000001")
    assert len(history) == 1
    database.create_portfolio("myportfolio")
    database.add_portfolio_fund("myportfolio", "000001", 10)
    portfolio_funds = database.get_portfolio_funds("myportfolio")
    assert portfolio_funds[0]["code"] == "000001"
