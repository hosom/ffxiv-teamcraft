"""Market board commands for Teamcraft CLI."""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..api.client import get_universalis_client, APIError
from ..config import get_config
from ..data.loader import get_loader
from ..utils.display import print_error, print_warning, print_info, format_gil, create_market_table

console = Console()


@click.command()
@click.argument("item_id", type=int)
@click.option(
    "-w", "--world",
    default=None,
    help="World or datacenter to search (e.g., 'Gilgamesh' or 'Aether')."
)
@click.option(
    "--hq/--nq",
    default=None,
    help="Filter by HQ or NQ only."
)
@click.option(
    "-n", "--listings",
    default=10,
    type=int,
    help="Number of listings to show."
)
@click.option(
    "--history",
    is_flag=True,
    help="Show recent sale history instead of current listings."
)
def market(item_id: int, world: str | None, hq: bool | None, listings: int, history: bool):
    """Look up market board data for an item.

    Uses Universalis API for real-time market data.

    Examples:
        tc market 5057
        tc market 5057 --world Gilgamesh
        tc market 5057 --hq --listings 20
        tc market 5057 --history
    """
    config = get_config()
    loader = get_loader()
    client = get_universalis_client()

    # Get world/DC
    world_or_dc = world or config.world or config.datacenter
    if not world_or_dc:
        print_warning("No world/datacenter configured. Using 'Aether' as default.")
        print_info("Set your world with: tc config set world <WorldName>")
        world_or_dc = "Aether"

    # Get item name
    item_data = loader.get_item(item_id)
    item_name = "Unknown Item"
    if item_data:
        item_name = item_data.get(config.language) or item_data.get("en", f"Item #{item_id}")

    try:
        if history:
            _show_history(client, item_id, item_name, world_or_dc)
        else:
            _show_listings(client, item_id, item_name, world_or_dc, hq, listings)
    except APIError as e:
        print_error(f"Failed to fetch market data: {e}")


def _show_listings(client, item_id: int, item_name: str, world_or_dc: str, hq: bool | None, limit: int):
    """Show current market listings."""
    data = client.get_market_data(item_id, world_or_dc, hq=hq, listings=limit)

    if not data:
        print_warning(f"No market data available for '{item_name}'")
        return

    listings = data.get("listings", [])
    if not listings:
        print_warning(f"No listings found for '{item_name}' on {world_or_dc}")
        return

    # Determine if we're searching a DC (show world column) or a world
    is_dc = data.get("dcName") is not None
    world_col = is_dc

    table = create_market_table(item_name, listings[:limit], world_col=world_col)
    console.print(table)

    # Summary statistics
    if listings:
        min_price = min(l.get("pricePerUnit", 0) for l in listings)
        avg_price = sum(l.get("pricePerUnit", 0) for l in listings) // len(listings)

        console.print(f"\n[dim]Min: {format_gil(min_price)} | Avg: {format_gil(avg_price)}[/dim]")
        console.print(f"[dim]Data from: {world_or_dc}[/dim]")

        # Last update time
        last_update = data.get("lastUploadTime")
        if last_update:
            import datetime
            dt = datetime.datetime.fromtimestamp(last_update / 1000)
            console.print(f"[dim]Last updated: {dt.strftime('%Y-%m-%d %H:%M:%S')}[/dim]")


def _show_history(client, item_id: int, item_name: str, world_or_dc: str):
    """Show recent sale history."""
    data = client.get_market_data(item_id, world_or_dc, listings=0, entries=20)

    if not data:
        print_warning(f"No market data available for '{item_name}'")
        return

    history = data.get("recentHistory", [])
    if not history:
        print_warning(f"No recent sales found for '{item_name}' on {world_or_dc}")
        return

    table = Table(title=f"Sale History: {item_name}", show_header=True, header_style="bold cyan")
    table.add_column("Price", justify="right", style="green")
    table.add_column("Qty", justify="right", width=5)
    table.add_column("Total", justify="right", style="yellow")
    table.add_column("HQ", width=3)
    table.add_column("World", width=12)
    table.add_column("Buyer", style="dim")
    table.add_column("Time", style="dim")

    import datetime
    for sale in history:
        price = sale.get("pricePerUnit", 0)
        qty = sale.get("quantity", 1)
        total = price * qty
        hq = "[yellow]★[/yellow]" if sale.get("hq") else ""

        timestamp = sale.get("timestamp", 0)
        dt = datetime.datetime.fromtimestamp(timestamp)
        time_str = dt.strftime("%m/%d %H:%M")

        table.add_row(
            format_gil(price),
            str(qty),
            format_gil(total),
            hq,
            sale.get("worldName", ""),
            sale.get("buyerName", ""),
            time_str,
        )

    console.print(table)

    # Average price from history
    if history:
        avg = sum(s.get("pricePerUnit", 0) for s in history) // len(history)
        console.print(f"\n[dim]Average sale price: {format_gil(avg)}[/dim]")


@click.command("market-compare")
@click.argument("item_id", type=int)
@click.option(
    "-d", "--datacenter",
    default=None,
    help="Datacenter to compare across."
)
def market_compare(item_id: int, datacenter: str | None):
    """Compare market prices across worlds in a datacenter.

    Examples:
        tc market-compare 5057
        tc market-compare 5057 --datacenter Primal
    """
    config = get_config()
    loader = get_loader()
    client = get_universalis_client()

    dc = datacenter or config.datacenter
    if not dc:
        print_warning("No datacenter configured. Using 'Aether' as default.")
        print_info("Set your datacenter with: tc config set datacenter <DatacenterName>")
        dc = "Aether"

    # Get item name
    item_data = loader.get_item(item_id)
    item_name = "Unknown Item"
    if item_data:
        item_name = item_data.get(config.language) or item_data.get("en", f"Item #{item_id}")

    try:
        data = client.get_market_data(item_id, dc, listings=50)

        if not data or not data.get("listings"):
            print_warning(f"No listings found for '{item_name}' on {dc}")
            return

        # Group by world and find cheapest
        world_prices: dict[str, list] = {}
        for listing in data.get("listings", []):
            world = listing.get("worldName", "Unknown")
            if world not in world_prices:
                world_prices[world] = []
            world_prices[world].append(listing.get("pricePerUnit", 0))

        # Calculate min price per world
        table = Table(title=f"Price Comparison: {item_name} ({dc})", show_header=True, header_style="bold cyan")
        table.add_column("World", style="white")
        table.add_column("Min Price", justify="right", style="green")
        table.add_column("Avg Price", justify="right")
        table.add_column("Listings", justify="right", width=8)

        sorted_worlds = sorted(world_prices.items(), key=lambda x: min(x[1]))

        for world, prices in sorted_worlds:
            min_price = min(prices)
            avg_price = sum(prices) // len(prices)
            table.add_row(
                world,
                format_gil(min_price),
                format_gil(avg_price),
                str(len(prices)),
            )

        console.print(table)

        # Find absolute cheapest
        cheapest_world, cheapest_prices = sorted_worlds[0]
        console.print(f"\n[green]Cheapest on {cheapest_world}: {format_gil(min(cheapest_prices))}[/green]")

    except APIError as e:
        print_error(f"Failed to fetch market data: {e}")
