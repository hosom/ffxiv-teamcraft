"""Display utilities for formatted terminal output."""

from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.tree import Tree

console = Console()

# Job color mapping for FFXIV classes
JOB_COLORS = {
    # Tanks
    "PLD": "blue", "WAR": "red", "DRK": "magenta", "GNB": "yellow",
    # Healers
    "WHM": "white", "SCH": "purple", "AST": "yellow", "SGE": "cyan",
    # Melee DPS
    "MNK": "yellow", "DRG": "blue", "NIN": "red", "SAM": "red", "RPR": "magenta", "VPR": "green",
    # Physical Ranged DPS
    "BRD": "green", "MCH": "cyan", "DNC": "magenta",
    # Magical Ranged DPS
    "BLM": "magenta", "SMN": "green", "RDM": "red", "PCT": "magenta",
    # Crafters
    "CRP": "yellow", "BSM": "cyan", "ARM": "white", "GSM": "yellow",
    "LTW": "red", "WVR": "magenta", "ALC": "green", "CUL": "yellow",
    # Gatherers
    "MIN": "cyan", "BTN": "green", "FSH": "blue",
}

# Job ID to abbreviation mapping
JOB_ABBR = {
    8: "CRP", 9: "BSM", 10: "ARM", 11: "GSM", 12: "LTW", 13: "WVR", 14: "ALC", 15: "CUL",
    16: "MIN", 17: "BTN", 18: "FSH",
    1: "GLA", 2: "PGL", 3: "MRD", 4: "LNC", 5: "ARC", 6: "CNJ", 7: "THM",
    19: "PLD", 20: "MNK", 21: "WAR", 22: "DRG", 23: "BRD", 24: "WHM", 25: "BLM",
    26: "ACN", 27: "SMN", 28: "SCH", 29: "ROG", 30: "NIN", 31: "MCH", 32: "DRK",
    33: "AST", 34: "SAM", 35: "RDM", 36: "BLU", 37: "GNB", 38: "DNC", 39: "RPR",
    40: "SGE", 41: "VPR", 42: "PCT",
}


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[green]✓[/green] {message}")


def print_error(message: str) -> None:
    """Print an error message."""
    console.print(f"[red]✗[/red] {message}")


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"[yellow]![/yellow] {message}")


def print_info(message: str) -> None:
    """Print an info message."""
    console.print(f"[blue]i[/blue] {message}")


def format_gil(amount: int) -> str:
    """Format a gil amount with commas."""
    return f"{amount:,} gil"


def format_job(job_id: int) -> str:
    """Format a job ID as colored abbreviation."""
    abbr = JOB_ABBR.get(job_id, "???")
    color = JOB_COLORS.get(abbr, "white")
    return f"[{color}]{abbr}[/{color}]"


def create_item_table(items: list[dict], lang: str = "en", show_id: bool = True) -> Table:
    """Create a table displaying items."""
    table = Table(title="Items", show_header=True, header_style="bold cyan")

    if show_id:
        table.add_column("ID", style="dim", width=8)
    table.add_column("Name", style="white")
    table.add_column("Level", justify="right", width=6)

    for item in items:
        row = []
        if show_id:
            row.append(str(item.get("id", item.get("ID", "?"))))

        # Handle both dict with localized names and search result format
        if "name" in item:
            row.append(item["name"])
        elif lang in item:
            row.append(item[lang])
        elif "en" in item:
            row.append(item["en"])
        else:
            row.append("Unknown")

        row.append(str(item.get("lvl", item.get("ilvl", ""))))
        table.add_row(*row)

    return table


def create_recipe_table(recipes: list[dict], items_data: dict, lang: str = "en") -> Table:
    """Create a table displaying recipes."""
    table = Table(title="Recipes", show_header=True, header_style="bold cyan")

    table.add_column("ID", style="dim", width=6)
    table.add_column("Result", style="white")
    table.add_column("Job", width=5)
    table.add_column("Lvl", justify="right", width=4)
    table.add_column("Stars", width=6)
    table.add_column("Yields", justify="right", width=6)

    for recipe in recipes:
        result_id = recipe.get("result")
        result_item = items_data.get(str(result_id), {})
        result_name = result_item.get(lang) or result_item.get("en", f"Item #{result_id}")

        stars = "★" * recipe.get("stars", 0) if recipe.get("stars") else ""

        table.add_row(
            str(recipe.get("id")),
            result_name,
            format_job(recipe.get("job", 0)),
            str(recipe.get("lvl", 0)),
            stars or "-",
            str(recipe.get("yields", 1)),
        )

    return table


def create_market_table(
    item_name: str,
    listings: list[dict],
    world_col: bool = True,
) -> Table:
    """Create a table displaying market listings."""
    table = Table(title=f"Market Listings: {item_name}", show_header=True, header_style="bold cyan")

    table.add_column("Price", justify="right", style="green")
    table.add_column("Qty", justify="right", width=5)
    table.add_column("Total", justify="right", style="yellow")
    table.add_column("HQ", width=3)
    if world_col:
        table.add_column("World", width=12)
    table.add_column("Retainer", style="dim")

    for listing in listings:
        price = listing.get("pricePerUnit", 0)
        qty = listing.get("quantity", 1)
        total = price * qty
        hq = "[yellow]★[/yellow]" if listing.get("hq") else ""

        row = [
            format_gil(price),
            str(qty),
            format_gil(total),
            hq,
        ]
        if world_col:
            row.append(listing.get("worldName", ""))
        row.append(listing.get("retainerName", ""))

        table.add_row(*row)

    return table


def create_character_panel(character: dict) -> Panel:
    """Create a panel displaying character information."""
    char_data = character.get("Character", {})

    content = Text()
    content.append(char_data.get("Name", "Unknown"), style="bold white")
    content.append("\n")
    content.append(f"Server: {char_data.get('Server', 'Unknown')}", style="cyan")
    content.append("\n")
    content.append(f"Title: {char_data.get('Title', {}).get('Name', 'None')}", style="dim")
    content.append("\n\n")

    # Active class
    active_job = char_data.get("ActiveClassJob", {})
    if active_job:
        job_name = active_job.get("Job", {}).get("Name", "Unknown")
        level = active_job.get("Level", 0)
        content.append(f"Active: {job_name} Lv.{level}", style="yellow")
        content.append("\n")

    # Grand Company
    gc = char_data.get("GrandCompany", {})
    if gc:
        gc_name = gc.get("Company", {}).get("Name", "None")
        gc_rank = gc.get("Rank", {}).get("Name", "")
        content.append(f"GC: {gc_name}", style="dim")
        if gc_rank:
            content.append(f" ({gc_rank})", style="dim")
        content.append("\n")

    # Free Company
    fc = char_data.get("FreeCompany", {})
    if fc:
        content.append(f"FC: {fc.get('Name', 'None')}", style="blue")

    return Panel(content, title="Character", border_style="cyan")


def create_ingredient_tree(
    recipe: dict,
    items_data: dict,
    lang: str = "en",
    depth: int = 0,
    max_depth: int = 3,
) -> Tree:
    """Create a tree showing recipe ingredients."""
    result_id = recipe.get("result")
    result_item = items_data.get(str(result_id), {})
    result_name = result_item.get(lang) or result_item.get("en", f"Item #{result_id}")

    yields = recipe.get("yields", 1)
    title = f"[bold]{result_name}[/bold]"
    if yields > 1:
        title += f" (x{yields})"

    tree = Tree(title)

    for ing in recipe.get("ingredients", []):
        ing_id = ing.get("id")
        amount = ing.get("amount", 1)
        ing_item = items_data.get(str(ing_id), {})
        ing_name = ing_item.get(lang) or ing_item.get("en", f"Item #{ing_id}")

        tree.add(f"{ing_name} x{amount}")

    return tree


def print_search_results(results: list[dict], content_type: str) -> None:
    """Print search results in a formatted way."""
    if not results:
        print_warning(f"No {content_type.lower()}s found.")
        return

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("ID", style="dim", width=8)
    table.add_column("Name", style="white")

    if content_type.lower() in ("item", "recipe"):
        table.add_column("Level", justify="right", width=6)

    for result in results:
        row = [
            str(result.get("id", result.get("ID", "?"))),
            result.get("name", result.get("en", "Unknown")),
        ]
        if content_type.lower() in ("item", "recipe"):
            row.append(str(result.get("lvl", result.get("ilvl", ""))))
        table.add_row(*row)

    console.print(table)
    console.print(f"\n[dim]Found {len(results)} result(s)[/dim]")
