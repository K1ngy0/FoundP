import json
from typing import Optional

import click
from rich.console import Console
from rich.table import Table

from .database import Database
from .fund_crawler import FundCrawler
from .logger import get_logger
from .scheduler import FundScheduler
from .valuation import ValuationService

console = Console()
logger = get_logger(__name__)


def _render_fund_table(funds):
    table = Table(title="Fund Monitor")
    table.add_column("Code")
    table.add_column("Name")
    table.add_column("NAV", justify="right")
    table.add_column("Change %", justify="right")
    table.add_column("Updated")
    for fund in funds:
        table.add_row(
            fund["code"],
            fund["name"],
            f"{fund['latest_nav']:.4f}" if fund["latest_nav"] is not None else "-",
            f"{fund['change_rate']:.2f}%" if fund["change_rate"] is not None else "-",
            fund.get("updated_at", "-") or "-",
        )
    console.print(table)


@click.group()
@click.version_option("1.0.0")
def cli():
    """Fund valuation tool."""


@cli.command()
@click.argument("code")
def search(code):
    """Search fund by code."""
    crawler = FundCrawler()
    info = crawler.fetch_fund(code)
    console.print(
        f"{info.code} | {info.name} | NAV {info.nav:.4f} | Change {info.change_rate:.2f}% | {info.timestamp}"
    )


@cli.command()
@click.argument("code")
@click.argument("name")
def add(code, name):
    """Add fund to monitor list."""
    database = Database()
    database.upsert_fund(code, name, None, None, None)
    console.print(f"Added {code} {name}")


@cli.command("list")
def list_funds():
    """List monitored funds."""
    database = Database()
    funds = database.list_funds()
    if not funds:
        console.print("No funds found")
        return
    _render_fund_table(funds)


@cli.command()
@click.argument("code")
def remove(code):
    """Remove fund from monitoring."""
    database = Database()
    database.remove_fund(code)
    console.print(f"Removed {code}")


@cli.command()
@click.argument("code", required=False)
@click.option("--all", "all_funds", is_flag=True, help="Value all monitored funds")
def valuation(code: Optional[str], all_funds: bool):
    """View valuation for fund(s)."""
    database = Database()
    crawler = FundCrawler()
    service = ValuationService(database)
    if all_funds:
        funds = database.list_funds()
        codes = [fund["code"] for fund in funds]
        infos = crawler.fetch_funds(codes)
        table = Table(title="Fund Valuation")
        table.add_column("Code")
        table.add_column("Name")
        table.add_column("NAV")
        table.add_column("Change %")
        table.add_column("Market Value")
        for info in infos:
            valuation = service.value_fund(info)
            table.add_row(
                valuation.code,
                valuation.name,
                f"{valuation.nav:.4f}",
                f"{valuation.change_rate:.2f}%",
                f"{valuation.market_value:.4f}",
            )
        console.print(table)
        return
    if not code:
        raise click.UsageError("Provide fund code or use --all")
    info = crawler.fetch_fund(code)
    valuation_data = service.value_fund(info)
    console.print(
        f"{valuation_data.code} | {valuation_data.name} | NAV {valuation_data.nav:.4f} | "
        f"Change {valuation_data.change_rate:.2f}% | Value {valuation_data.market_value:.4f}"
    )


@cli.group()
def portfolio():
    """Portfolio management."""


@portfolio.command("create")
@click.argument("name")
def create_portfolio(name):
    database = Database()
    database.create_portfolio(name)
    console.print(f"Portfolio {name} created")


@portfolio.command("add")
@click.argument("name")
@click.argument("code")
@click.argument("quantity", type=float)
def add_portfolio(name, code, quantity):
    database = Database()
    database.add_portfolio_fund(name, code, quantity)
    console.print(f"Added {code} to {name} with quantity {quantity}")


@portfolio.command("view")
@click.argument("name")
def view_portfolio(name):
    database = Database()
    crawler = FundCrawler()
    service = ValuationService(database)
    holdings = database.get_portfolio_funds(name)
    if not holdings:
        console.print("Portfolio not found or empty")
        return
    codes = [holding["code"] for holding in holdings]
    infos = crawler.fetch_funds(codes)
    info_map = {info.code: info for info in infos}
    valuation = service.value_portfolio(name, info_map)
    table = Table(title=f"Portfolio {name}")
    table.add_column("Code")
    table.add_column("Name")
    table.add_column("Quantity")
    table.add_column("Value")
    table.add_column("Weight")
    table.add_column("Change %")
    for component in valuation.components:
        table.add_row(
            component["code"],
            component["name"],
            f"{component['quantity']:.2f}",
            f"{component['value']:.4f}",
            f"{component['weight']:.2%}",
            f"{component['change_rate']:.2f}%",
        )
    console.print(table)
    console.print(
        f"Total Value: {valuation.total_value:.4f} | Weighted Change: {valuation.change_rate:.2f}%"
    )


@portfolio.command("list")
def list_portfolios():
    database = Database()
    portfolios = database.list_portfolios()
    if not portfolios:
        console.print("No portfolios found")
        return
    table = Table(title="Portfolios")
    table.add_column("Name")
    for name in portfolios:
        table.add_row(name)
    console.print(table)


@cli.command()
@click.argument("code")
@click.option("--days", type=int)
@click.option("--start-date")
@click.option("--end-date")
def history(code, days, start_date, end_date):
    database = Database()
    histories = database.get_history(code, start_date=start_date, end_date=end_date, days=days)
    if not histories:
        console.print("No history found")
        return
    table = Table(title=f"History for {code}")
    table.add_column("Timestamp")
    table.add_column("NAV")
    table.add_column("Market Value")
    for row in histories:
        table.add_row(row["timestamp"], f"{row['nav']:.4f}", f"{row['market_value'] or 0:.4f}")
    console.print(table)


@cli.group()
def scheduler():
    """Scheduler commands."""


@scheduler.command("start")
@click.option("--foreground", is_flag=True, help="Run scheduler in foreground")
def start_scheduler(foreground):
    sched = FundScheduler(run_in_background=not foreground)
    sched.start()


@scheduler.command("stop")
def stop_scheduler():
    sched = FundScheduler()
    sched.stop()


@scheduler.command("status")
def status_scheduler():
    sched = FundScheduler()
    status = sched.status()
    console.print("running" if status else "stopped")


@cli.command()
@click.argument("identifier")
@click.option("--format", "format_", type=click.Choice(["csv", "json"]), default="json")
def export(identifier, format_):
    database = Database()
    data = database.export_data(identifier)
    if format_ == "json":
        console.print_json(json.dumps(data, ensure_ascii=False, indent=2))
        return
    if "history" in data:
        csv_rows = [data["fund"]] + data["history"]
    else:
        csv_rows = data["funds"]
    import pandas as pd

    df = pd.DataFrame(csv_rows)
    console.print(df.to_csv(index=False))
