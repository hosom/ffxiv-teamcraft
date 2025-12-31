"""Item lookup commands for Teamcraft CLI."""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..config import get_config
from ..data.loader import get_loader
from ..utils.display import print_error, print_warning, format_job

console = Console()


@click.command()
@click.argument("item_id", type=int)
@click.option(
    "-l", "--lang",
    default=None,
    type=click.Choice(["en", "de", "fr", "ja", "ko", "zh"]),
    help="Language for output."
)
@click.option(
    "-s", "--sources",
    is_flag=True,
    help="Show item sources (crafting, gathering, vendors, etc.)."
)
@click.option(
    "-r", "--recipes",
    is_flag=True,
    help="Show recipes that use this item."
)
def item(item_id: int, lang: str | None, sources: bool, recipes: bool):
    """Look up detailed information about an item.

    Examples:
        tc item 5057
        tc item 5057 --sources
        tc item 5057 --recipes
    """
    config = get_config()
    lang = lang or config.language
    loader = get_loader()

    # Get item data
    item_data = loader.get_item(item_id)
    if not item_data:
        print_error(f"Item with ID {item_id} not found.")
        return

    item_name = item_data.get(lang) or item_data.get("en", f"Item #{item_id}")

    # Build item info panel
    content = Text()
    content.append(f"ID: {item_id}\n", style="dim")

    # Show names in all languages
    for lang_code in ["en", "de", "fr", "ja"]:
        if lang_code in item_data:
            style = "bold white" if lang_code == lang else "dim"
            content.append(f"[{lang_code.upper()}] {item_data[lang_code]}\n", style=style)

    # Try to get additional item data
    try:
        ilvls = loader.get_item_levels()
        if str(item_id) in ilvls:
            content.append(f"\nItem Level: {ilvls[str(item_id)]}", style="cyan")
    except FileNotFoundError:
        pass

    panel = Panel(content, title=f"[bold]{item_name}[/bold]", border_style="cyan")
    console.print(panel)

    # Show item sources if requested
    if sources:
        _show_item_sources(item_id, lang, loader)

    # Show recipes that use this item if requested
    if recipes:
        _show_item_usage(item_id, lang, loader)


def _show_item_sources(item_id: int, lang: str, loader):
    """Display sources where an item can be obtained."""
    console.print("\n[bold cyan]Item Sources[/bold cyan]")

    # Check if item can be crafted
    crafting_recipes = loader.get_recipes_for_item(item_id)
    if crafting_recipes:
        items = loader.get_items()
        console.print("\n[yellow]Crafting:[/yellow]")
        for recipe in crafting_recipes:
            job_id = recipe.get("job", 0)
            level = recipe.get("lvl", 0)
            stars = "★" * recipe.get("stars", 0) if recipe.get("stars") else ""
            console.print(f"  {format_job(job_id)} Lv.{level} {stars}")

            # Show ingredients
            console.print("  [dim]Ingredients:[/dim]")
            for ing in recipe.get("ingredients", []):
                ing_id = ing.get("id")
                ing_amount = ing.get("amount", 1)
                ing_item = items.get(str(ing_id), {})
                ing_name = ing_item.get(lang) or ing_item.get("en", f"Item #{ing_id}")
                console.print(f"    - {ing_name} x{ing_amount}")

    # Try to get extract data for other sources
    try:
        extract = loader.get_item_extract(item_id)
        if extract:
            # Gathering sources
            if "nodes" in extract:
                console.print("\n[green]Gathering:[/green]")
                for node in extract["nodes"][:5]:  # Limit to 5
                    console.print(f"  - Node ID: {node}")

            # Vendor sources
            if "vendors" in extract:
                console.print("\n[blue]Vendors:[/blue]")
                npcs = loader.get_npcs()
                for vendor_id in list(extract["vendors"])[:5]:
                    npc = npcs.get(str(vendor_id), {})
                    npc_name = npc.get(lang) or npc.get("en", f"NPC #{vendor_id}")
                    console.print(f"  - {npc_name}")

            # Drop sources
            if "drops" in extract:
                console.print("\n[red]Drops:[/red]")
                mobs = loader.get_mobs()
                for mob_id in list(extract["drops"])[:5]:
                    mob = mobs.get(str(mob_id), {})
                    mob_name = mob.get(lang) or mob.get("en", f"Mob #{mob_id}")
                    console.print(f"  - {mob_name}")

    except FileNotFoundError:
        pass

    if not crafting_recipes:
        print_warning("No source data available for this item.")


def _show_item_usage(item_id: int, lang: str, loader):
    """Display recipes that use this item as an ingredient."""
    console.print("\n[bold cyan]Used In Recipes[/bold cyan]")

    recipes = loader.get_recipes()
    items = loader.get_items()

    used_in = []
    for recipe in recipes:
        for ing in recipe.get("ingredients", []):
            if ing.get("id") == item_id:
                used_in.append(recipe)
                break

    if not used_in:
        print_warning("This item is not used in any recipes.")
        return

    # Limit results
    used_in = used_in[:20]

    table = Table(show_header=True, header_style="bold")
    table.add_column("Recipe", style="white")
    table.add_column("Job", width=5)
    table.add_column("Lvl", justify="right", width=4)
    table.add_column("Qty", justify="right", width=4)

    for recipe in used_in:
        result_id = recipe.get("result")
        result_item = items.get(str(result_id), {})
        result_name = result_item.get(lang) or result_item.get("en", f"Item #{result_id}")

        # Find how many of our item is needed
        qty = 1
        for ing in recipe.get("ingredients", []):
            if ing.get("id") == item_id:
                qty = ing.get("amount", 1)
                break

        table.add_row(
            result_name,
            format_job(recipe.get("job", 0)),
            str(recipe.get("lvl", 0)),
            str(qty),
        )

    console.print(table)
    console.print(f"\n[dim]Found {len(used_in)} recipe(s) using this item[/dim]")
