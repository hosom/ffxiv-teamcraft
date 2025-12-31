"""Search commands for Teamcraft CLI."""

import click
from rich.console import Console

from ..api.client import get_teamcraft_client
from ..config import get_config
from ..data.loader import get_loader
from ..utils.display import print_search_results, print_warning, create_item_table

console = Console()


@click.command()
@click.argument("query")
@click.option(
    "-t", "--type",
    "content_type",
    default="Item",
    type=click.Choice([
        "Item", "Recipe", "Action", "Instance", "Quest", "Npc",
        "Leve", "Mob", "Fate", "Achievement", "Fishing-spot", "Gathering-node"
    ], case_sensitive=False),
    help="Type of content to search for."
)
@click.option(
    "-l", "--lang",
    default=None,
    type=click.Choice(["en", "de", "fr", "ja", "ko", "zh"]),
    help="Language for search and results."
)
@click.option(
    "-n", "--limit",
    default=25,
    type=int,
    help="Maximum number of results."
)
@click.option(
    "--local/--online",
    default=True,
    help="Use local data instead of API."
)
def search(query: str, content_type: str, lang: str | None, limit: int, local: bool):
    """Search for items, recipes, actions, and more.

    Examples:
        tc search "Iron Ingot"
        tc search "Exarchic" --type Recipe
        tc search "fishing" --type Leve --lang ja
    """
    config = get_config()
    lang = lang or config.language

    if local and content_type.lower() == "item":
        # Use local data for item search
        _search_items_local(query, lang, limit)
    elif local and content_type.lower() == "recipe":
        # Use local data for recipe search
        _search_recipes_local(query, lang, limit)
    else:
        # Use API for other content types
        _search_api(query, content_type, lang, limit)


def _search_items_local(query: str, lang: str, limit: int):
    """Search items using local data."""
    loader = get_loader()
    items = loader.get_items()

    query_lower = query.lower()
    results = []

    for item_id, item_data in items.items():
        # Search in all languages
        for item_lang, name in item_data.items():
            if query_lower in name.lower():
                results.append({
                    "id": int(item_id),
                    "name": item_data.get(lang) or item_data.get("en", name),
                    **item_data
                })
                break

        if len(results) >= limit:
            break

    if not results:
        print_warning(f"No items found matching '{query}'")
        return

    table = create_item_table(results, lang)
    console.print(table)
    console.print(f"\n[dim]Found {len(results)} result(s)[/dim]")


def _search_recipes_local(query: str, lang: str, limit: int):
    """Search recipes using local data."""
    loader = get_loader()
    recipes = loader.get_recipes()
    items = loader.get_items()

    query_lower = query.lower()
    results = []

    for recipe in recipes:
        result_id = recipe.get("result")
        item_data = items.get(str(result_id), {})

        # Search by result item name
        for item_lang, name in item_data.items():
            if query_lower in name.lower():
                results.append(recipe)
                break

        if len(results) >= limit:
            break

    if not results:
        print_warning(f"No recipes found matching '{query}'")
        return

    from ..utils.display import create_recipe_table
    table = create_recipe_table(results, items, lang)
    console.print(table)
    console.print(f"\n[dim]Found {len(results)} result(s)[/dim]")


def _search_api(query: str, content_type: str, lang: str, limit: int):
    """Search using the Teamcraft API."""
    client = get_teamcraft_client()
    results = client.search(query, content_type, lang, limit=limit)
    print_search_results(results, content_type)
