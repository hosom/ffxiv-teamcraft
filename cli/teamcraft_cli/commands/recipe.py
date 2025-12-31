"""Recipe lookup and analysis commands for Teamcraft CLI."""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from ..config import get_config
from ..data.loader import get_loader
from ..utils.display import print_error, print_warning, format_job, format_gil

console = Console()


@click.command()
@click.argument("recipe_id", type=int)
@click.option(
    "-l", "--lang",
    default=None,
    type=click.Choice(["en", "de", "fr", "ja", "ko", "zh"]),
    help="Language for output."
)
@click.option(
    "-t", "--tree",
    "show_tree",
    is_flag=True,
    help="Show full ingredient tree with sub-recipes."
)
@click.option(
    "-c", "--count",
    default=1,
    type=int,
    help="Number of items to craft (multiplies ingredients)."
)
def recipe(recipe_id: int, lang: str | None, show_tree: bool, count: int):
    """Look up detailed information about a recipe.

    Examples:
        tc recipe 1234
        tc recipe 1234 --tree
        tc recipe 1234 --count 5
    """
    config = get_config()
    lang = lang or config.language
    loader = get_loader()

    # Get recipe data
    recipe_data = loader.get_recipe(recipe_id)
    if not recipe_data:
        print_error(f"Recipe with ID {recipe_id} not found.")
        return

    items = loader.get_items()
    result_id = recipe_data.get("result")
    result_item = items.get(str(result_id), {})
    result_name = result_item.get(lang) or result_item.get("en", f"Item #{result_id}")

    # Build recipe info panel
    job_id = recipe_data.get("job", 0)
    level = recipe_data.get("lvl", 0)
    stars = "★" * recipe_data.get("stars", 0) if recipe_data.get("stars") else ""
    yields = recipe_data.get("yields", 1)

    info_lines = [
        f"Recipe ID: {recipe_id}",
        f"Result: {result_name} (ID: {result_id})",
        f"Job: {format_job(job_id)} Level {level} {stars}",
        f"Yields: {yields}",
        f"",
        f"[dim]Crafting Parameters:[/dim]",
        f"  Durability: {recipe_data.get('durability', 0)}",
        f"  Progress: {recipe_data.get('progress', 0)}",
        f"  Quality: {recipe_data.get('quality', 0)}",
        f"  Recipe Level: {recipe_data.get('rlvl', level)}",
    ]

    if recipe_data.get("craftsmanshipReq", 0) > 0:
        info_lines.append(f"  Craftsmanship Req: {recipe_data['craftsmanshipReq']}")
    if recipe_data.get("controlReq", 0) > 0:
        info_lines.append(f"  Control Req: {recipe_data['controlReq']}")
    if recipe_data.get("expert"):
        info_lines.append("  [yellow]Expert Recipe[/yellow]")
    if recipe_data.get("hq"):
        info_lines.append("  HQ Available: Yes")

    panel = Panel("\n".join(info_lines), title=f"[bold]{result_name}[/bold]", border_style="cyan")
    console.print(panel)

    # Show ingredients
    console.print("\n[bold cyan]Ingredients[/bold cyan]")

    if show_tree:
        _show_ingredient_tree(recipe_data, items, lang, count, loader)
    else:
        _show_ingredients_table(recipe_data, items, lang, count)


def _show_ingredients_table(recipe_data: dict, items: dict, lang: str, count: int):
    """Show ingredients in a simple table."""
    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", style="dim", width=8)
    table.add_column("Ingredient", style="white")
    table.add_column("Qty", justify="right", width=6)
    if count > 1:
        table.add_column("Total", justify="right", width=8)

    yields = recipe_data.get("yields", 1)
    crafts_needed = (count + yields - 1) // yields  # Ceiling division

    for ing in recipe_data.get("ingredients", []):
        ing_id = ing.get("id")
        ing_amount = ing.get("amount", 1)
        ing_item = items.get(str(ing_id), {})
        ing_name = ing_item.get(lang) or ing_item.get("en", f"Item #{ing_id}")

        row = [str(ing_id), ing_name, str(ing_amount)]
        if count > 1:
            row.append(str(ing_amount * crafts_needed))
        table.add_row(*row)

    console.print(table)

    if count > 1:
        console.print(f"\n[dim]To craft {count}x {recipe_data.get('result')}, "
                     f"you need {crafts_needed} craft(s)[/dim]")


def _show_ingredient_tree(recipe_data: dict, items: dict, lang: str, count: int, loader):
    """Show full ingredient tree including sub-recipes."""
    recipes = loader.get_recipes()
    yields = recipe_data.get("yields", 1)
    crafts_needed = (count + yields - 1) // yields

    result_id = recipe_data.get("result")
    result_item = items.get(str(result_id), {})
    result_name = result_item.get(lang) or result_item.get("en", f"Item #{result_id}")

    tree = Tree(f"[bold]{result_name}[/bold] x{count}")
    _build_ingredient_tree(tree, recipe_data, items, recipes, lang, crafts_needed, loader, set())
    console.print(tree)

    # Calculate totals
    console.print("\n[bold cyan]Total Materials Needed[/bold cyan]")
    totals = _calculate_totals(recipe_data, recipes, count, loader)

    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", style="dim", width=8)
    table.add_column("Material", style="white")
    table.add_column("Total", justify="right", width=8)

    for item_id, amount in sorted(totals.items()):
        ing_item = items.get(str(item_id), {})
        ing_name = ing_item.get(lang) or ing_item.get("en", f"Item #{item_id}")
        table.add_row(str(item_id), ing_name, str(amount))

    console.print(table)


def _build_ingredient_tree(
    tree: Tree,
    recipe_data: dict,
    items: dict,
    recipes: list,
    lang: str,
    multiplier: int,
    loader,
    seen: set,
):
    """Recursively build ingredient tree."""
    for ing in recipe_data.get("ingredients", []):
        ing_id = ing.get("id")
        ing_amount = ing.get("amount", 1) * multiplier
        ing_item = items.get(str(ing_id), {})
        ing_name = ing_item.get(lang) or ing_item.get("en", f"Item #{ing_id}")

        # Check if ingredient can be crafted
        sub_recipes = [r for r in recipes if r.get("result") == ing_id]

        if sub_recipes and ing_id not in seen:
            sub_recipe = sub_recipes[0]
            sub_yields = sub_recipe.get("yields", 1)
            sub_crafts = (ing_amount + sub_yields - 1) // sub_yields

            branch = tree.add(f"[yellow]{ing_name}[/yellow] x{ing_amount} (craftable)")
            seen.add(ing_id)
            _build_ingredient_tree(branch, sub_recipe, items, recipes, lang, sub_crafts, loader, seen)
            seen.discard(ing_id)
        else:
            tree.add(f"{ing_name} x{ing_amount}")


def _calculate_totals(recipe_data: dict, recipes: list, count: int, loader, seen: set = None) -> dict[int, int]:
    """Calculate total base materials needed."""
    if seen is None:
        seen = set()

    totals: dict[int, int] = {}
    yields = recipe_data.get("yields", 1)
    crafts_needed = (count + yields - 1) // yields

    for ing in recipe_data.get("ingredients", []):
        ing_id = ing.get("id")
        ing_amount = ing.get("amount", 1) * crafts_needed

        # Check if ingredient can be crafted
        sub_recipes = [r for r in recipes if r.get("result") == ing_id]

        if sub_recipes and ing_id not in seen:
            seen.add(ing_id)
            sub_totals = _calculate_totals(sub_recipes[0], recipes, ing_amount, loader, seen)
            for sub_id, sub_amount in sub_totals.items():
                totals[sub_id] = totals.get(sub_id, 0) + sub_amount
            seen.discard(ing_id)
        else:
            totals[ing_id] = totals.get(ing_id, 0) + ing_amount

    return totals


@click.command("recipe-search")
@click.argument("item_name")
@click.option(
    "-l", "--lang",
    default=None,
    type=click.Choice(["en", "de", "fr", "ja", "ko", "zh"]),
    help="Language for search and output."
)
@click.option(
    "-j", "--job",
    default=None,
    type=click.Choice(["CRP", "BSM", "ARM", "GSM", "LTW", "WVR", "ALC", "CUL"]),
    help="Filter by crafting job."
)
@click.option(
    "--min-level",
    default=None,
    type=int,
    help="Minimum recipe level."
)
@click.option(
    "--max-level",
    default=None,
    type=int,
    help="Maximum recipe level."
)
@click.option(
    "-n", "--limit",
    default=25,
    type=int,
    help="Maximum number of results."
)
def recipe_search(item_name: str, lang: str | None, job: str | None, min_level: int | None, max_level: int | None, limit: int):
    """Search for recipes by result item name.

    Examples:
        tc recipe-search "Iron Ingot"
        tc recipe-search "Exarchic" --job BSM
        tc recipe-search "potion" --min-level 80 --max-level 90
    """
    config = get_config()
    lang = lang or config.language
    loader = get_loader()

    JOB_MAP = {"CRP": 8, "BSM": 9, "ARM": 10, "GSM": 11, "LTW": 12, "WVR": 13, "ALC": 14, "CUL": 15}

    recipes = loader.get_recipes()
    items = loader.get_items()

    query_lower = item_name.lower()
    results = []

    for recipe in recipes:
        # Filter by job
        if job and recipe.get("job") != JOB_MAP.get(job):
            continue

        # Filter by level
        level = recipe.get("lvl", 0)
        if min_level and level < min_level:
            continue
        if max_level and level > max_level:
            continue

        # Search by result item name
        result_id = recipe.get("result")
        item_data = items.get(str(result_id), {})

        for item_lang, name in item_data.items():
            if query_lower in name.lower():
                results.append(recipe)
                break

        if len(results) >= limit:
            break

    if not results:
        print_warning(f"No recipes found matching '{item_name}'")
        return

    from ..utils.display import create_recipe_table
    table = create_recipe_table(results, items, lang)
    console.print(table)
    console.print(f"\n[dim]Found {len(results)} recipe(s)[/dim]")
