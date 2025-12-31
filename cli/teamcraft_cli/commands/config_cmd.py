"""Configuration management commands for Teamcraft CLI."""

import click
from rich.console import Console
from rich.table import Table

from ..config import get_config, SUPPORTED_LANGUAGES

console = Console()


@click.group()
def config():
    """Manage CLI configuration settings.

    Examples:
        tc config show
        tc config set language ja
        tc config set world Gilgamesh
    """
    pass


@config.command("show")
def config_show():
    """Show current configuration."""
    cfg = get_config()

    table = Table(title="Configuration", show_header=True, header_style="bold cyan")
    table.add_column("Setting", style="white")
    table.add_column("Value", style="green")

    table.add_row("Language", cfg.language)
    table.add_row("Datacenter", cfg.datacenter or "[dim]not set[/dim]")
    table.add_row("World", cfg.world or "[dim]not set[/dim]")
    table.add_row("Default Format", cfg.get("default_format", "table"))
    table.add_row("Cache Enabled", str(cfg.get("cache.enabled", True)))
    table.add_row("Cache TTL", f"{cfg.get('cache.ttl_seconds', 3600)}s")
    table.add_row("Max Results", str(cfg.get("display.max_results", 25)))

    console.print(table)
    console.print(f"\n[dim]Config file: {cfg._config_file}[/dim]")


@config.command("set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str):
    """Set a configuration value.

    Common settings:
        language    - Display language (en, de, fr, ja, ko, zh)
        datacenter  - Your datacenter (Aether, Primal, Crystal, etc.)
        world       - Your home world (Gilgamesh, Balmung, etc.)

    Examples:
        tc config set language ja
        tc config set datacenter Aether
        tc config set world Gilgamesh
    """
    cfg = get_config()

    # Handle special cases
    if key == "language":
        if value not in SUPPORTED_LANGUAGES:
            console.print(f"[red]Invalid language: {value}[/red]")
            console.print(f"[dim]Supported: {', '.join(SUPPORTED_LANGUAGES)}[/dim]")
            return
        cfg.language = value
    elif key == "datacenter":
        cfg.datacenter = value
    elif key == "world":
        cfg.world = value
    elif key.startswith("cache."):
        if key == "cache.enabled":
            cfg.set(key, value.lower() in ("true", "1", "yes"))
        elif key == "cache.ttl_seconds":
            cfg.set(key, int(value))
        else:
            cfg.set(key, value)
    elif key.startswith("display."):
        if key == "display.max_results":
            cfg.set(key, int(value))
        else:
            cfg.set(key, value)
    else:
        cfg.set(key, value)

    cfg.save()
    console.print(f"[green]✓[/green] Set {key} = {value}")


@config.command("get")
@click.argument("key")
def config_get(key: str):
    """Get a configuration value.

    Examples:
        tc config get language
        tc config get cache.enabled
    """
    cfg = get_config()
    value = cfg.get(key)

    if value is None:
        console.print(f"[dim]{key}: not set[/dim]")
    else:
        console.print(f"{key}: [green]{value}[/green]")


@config.command("reset")
@click.confirmation_option(prompt="Are you sure you want to reset configuration?")
def config_reset():
    """Reset configuration to defaults."""
    cfg = get_config()

    # Delete config file if it exists
    if cfg._config_file.exists():
        cfg._config_file.unlink()

    # Reload default config
    cfg._load()
    console.print("[green]✓[/green] Configuration reset to defaults")


@config.command("path")
def config_path():
    """Show configuration and data paths."""
    cfg = get_config()

    console.print(f"[cyan]Config directory:[/cyan] {cfg.config_dir}")
    console.print(f"[cyan]Data directory:[/cyan] {cfg.data_dir}")
    console.print(f"[cyan]Cache directory:[/cyan] {cfg.cache_dir}")
    console.print(f"[cyan]Config file:[/cyan] {cfg._config_file}")
