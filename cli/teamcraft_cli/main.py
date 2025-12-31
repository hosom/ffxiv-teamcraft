"""Main entry point for Teamcraft CLI."""

import click
from rich.console import Console

from . import __version__
from .commands.search import search
from .commands.item import item
from .commands.recipe import recipe, recipe_search
from .commands.market import market, market_compare
from .commands.character import character, character_search, fc, fc_search
from .commands.config_cmd import config
from .commands.lists import lists
from .commands.auth import auth

console = Console()

BANNER = """
╔════════════════════════════════════════════════════════════════╗
║  ████████╗███████╗ █████╗ ███╗   ███╗ ██████╗██████╗  █████╗  ║
║  ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██╔════╝██╔══██╗██╔══██╗ ║
║     ██║   █████╗  ███████║██╔████╔██║██║     ██████╔╝███████║ ║
║     ██║   ██╔══╝  ██╔══██║██║╚██╔╝██║██║     ██╔══██╗██╔══██║ ║
║     ██║   ███████╗██║  ██║██║ ╚═╝ ██║╚██████╗██║  ██║██║  ██║ ║
║     ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝ ║
║                         CLI v{version}                          ║
╚════════════════════════════════════════════════════════════════╝
"""


@click.group(invoke_without_command=True)
@click.option("--version", "-v", is_flag=True, help="Show version and exit.")
@click.pass_context
def cli(ctx, version):
    """FFXIV Teamcraft CLI - Crafting, gathering, and game data tools.

    A command-line interface for accessing FFXIV Teamcraft functionality,
    including item/recipe search, market board data, crafting lists, and more.

    \b
    Quick Start:
        tc search "Iron Ingot"        Search for items
        tc item 5057                  Look up item details
        tc recipe 1234                View recipe information
        tc market 5057                Check market prices
        tc character-search "Name"    Find a character

    \b
    Configuration:
        tc config set language ja     Set display language
        tc config set world Gilgamesh Set your home world
        tc config show                View current settings

    \b
    For more help on a command:
        tc <command> --help
    """
    if version:
        console.print(f"Teamcraft CLI v{__version__}")
        return

    if ctx.invoked_subcommand is None:
        # Show banner and help when no command provided
        console.print(BANNER.format(version=__version__), style="cyan")
        console.print(ctx.get_help())


# Register commands
cli.add_command(search)
cli.add_command(item)
cli.add_command(recipe)
cli.add_command(recipe_search)
cli.add_command(market)
cli.add_command(market_compare)
cli.add_command(character, name="character")
cli.add_command(character_search)
cli.add_command(fc)
cli.add_command(fc_search)
cli.add_command(config)
cli.add_command(lists)
cli.add_command(auth)


# Additional utility commands
@cli.command()
@click.argument("item_id", type=int)
@click.option("-l", "--lang", default=None, help="Language for output.")
def sources(item_id: int, lang: str | None):
    """Show all sources for obtaining an item.

    A shortcut for 'tc item <id> --sources'.

    Examples:
        tc sources 5057
    """
    from .commands.item import item as item_cmd
    ctx = click.Context(item_cmd)
    ctx.invoke(item_cmd, item_id=item_id, lang=lang, sources=True, recipes=False)


@cli.command()
@click.argument("item_id", type=int)
@click.option("-c", "--count", default=1, type=int, help="Number to craft.")
@click.option("-l", "--lang", default=None, help="Language for output.")
def materials(item_id: int, count: int, lang: str | None):
    """Calculate materials needed to craft an item.

    Finds the recipe for an item and calculates total materials.

    Examples:
        tc materials 5057
        tc materials 5057 --count 10
    """
    from .config import get_config
    from .data.loader import get_loader
    from .utils.display import print_error, print_warning

    config = get_config()
    lang = lang or config.language
    loader = get_loader()

    # Find recipe for this item
    recipes = loader.get_recipes_for_item(item_id)
    if not recipes:
        items = loader.get_items()
        item_data = items.get(str(item_id), {})
        item_name = item_data.get(lang) or item_data.get("en", f"Item #{item_id}")
        print_warning(f"No recipe found for '{item_name}'")
        return

    # Use first recipe
    recipe_data = recipes[0]
    recipe_id = recipe_data.get("id")

    from .commands.recipe import recipe as recipe_cmd
    ctx = click.Context(recipe_cmd)
    ctx.invoke(recipe_cmd, recipe_id=recipe_id, lang=lang, show_tree=True, count=count)


@cli.command()
def cache_clear():
    """Clear all cached API data.

    Useful if you're seeing stale data or want to free up disk space.
    """
    from .config import get_config

    config = get_config()
    cache_dir = config.cache_dir

    import shutil
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)

    from .utils.display import print_success
    print_success("Cache cleared")


@cli.command()
def info():
    """Show information about the CLI and data paths."""
    from .config import get_config
    from .data.loader import DATA_DIR

    config = get_config()

    console.print(f"[bold]Teamcraft CLI v{__version__}[/bold]\n")
    console.print(f"[cyan]Data directory:[/cyan] {DATA_DIR}")
    console.print(f"[cyan]Config directory:[/cyan] {config.config_dir}")
    console.print(f"[cyan]Cache directory:[/cyan] {config.cache_dir}")
    console.print(f"\n[dim]Language: {config.language}[/dim]")
    console.print(f"[dim]World: {config.world or 'not set'}[/dim]")
    console.print(f"[dim]Datacenter: {config.datacenter or 'not set'}[/dim]")


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
