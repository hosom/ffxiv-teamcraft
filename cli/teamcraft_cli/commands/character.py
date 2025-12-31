"""Character and Free Company lookup commands for Teamcraft CLI."""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from ..api.client import get_lodestone_client, APIError
from ..utils.display import print_error, print_warning, print_info, create_character_panel

console = Console()


@click.command()
@click.argument("name")
@click.option(
    "-s", "--server",
    default=None,
    help="Server to search on (optional)."
)
def character_search(name: str, server: str | None):
    """Search for a character on the Lodestone.

    Examples:
        tc character-search "Firstname Lastname"
        tc character-search "Firstname Lastname" --server Gilgamesh
    """
    client = get_lodestone_client()

    try:
        results = client.search_character(name, server)

        if not results:
            print_warning(f"No characters found matching '{name}'")
            if not server:
                print_info("Try specifying a server with --server")
            return

        table = Table(title="Character Search Results", show_header=True, header_style="bold cyan")
        table.add_column("ID", style="dim", width=10)
        table.add_column("Name", style="white")
        table.add_column("Server", style="cyan")

        for char in results[:20]:
            table.add_row(
                str(char.get("ID", "")),
                char.get("Name", "Unknown"),
                char.get("Server", "Unknown"),
            )

        console.print(table)
        console.print(f"\n[dim]Found {len(results)} character(s)[/dim]")
        console.print("[dim]Use 'tc character <ID>' to view details[/dim]")

    except APIError as e:
        print_error(f"Failed to search characters: {e}")


@click.command()
@click.argument("character_id", type=int)
@click.option(
    "--achievements/--no-achievements",
    default=False,
    help="Include achievement data."
)
@click.option(
    "--jobs/--no-jobs",
    default=True,
    help="Include class/job levels."
)
def character(character_id: int, achievements: bool, jobs: bool):
    """Look up detailed character information.

    Examples:
        tc character 12345678
        tc character 12345678 --achievements
    """
    client = get_lodestone_client()

    try:
        data = client.get_character(character_id, achievements, jobs)

        if not data:
            print_error(f"Character with ID {character_id} not found.")
            return

        char = data.get("Character", {})

        # Basic info panel
        panel = create_character_panel(data)
        console.print(panel)

        # Class/Job levels
        if jobs and "ClassJobs" in char:
            _show_class_jobs(char.get("ClassJobs", []))

        # Achievements summary
        if achievements and "Achievements" in data:
            _show_achievements(data.get("Achievements", {}))

    except APIError as e:
        print_error(f"Failed to fetch character: {e}")


def _show_class_jobs(class_jobs: list):
    """Display class/job levels."""
    console.print("\n[bold cyan]Class/Job Levels[/bold cyan]")

    # Group by role
    tanks = []
    healers = []
    melee = []
    ranged = []
    casters = []
    crafters = []
    gatherers = []

    ROLE_MAP = {
        "Paladin": tanks, "Warrior": tanks, "Dark Knight": tanks, "Gunbreaker": tanks,
        "White Mage": healers, "Scholar": healers, "Astrologian": healers, "Sage": healers,
        "Monk": melee, "Dragoon": melee, "Ninja": melee, "Samurai": melee, "Reaper": melee, "Viper": melee,
        "Bard": ranged, "Machinist": ranged, "Dancer": ranged,
        "Black Mage": casters, "Summoner": casters, "Red Mage": casters, "Blue Mage": casters, "Pictomancer": casters,
        "Carpenter": crafters, "Blacksmith": crafters, "Armorer": crafters, "Goldsmith": crafters,
        "Leatherworker": crafters, "Weaver": crafters, "Alchemist": crafters, "Culinarian": crafters,
        "Miner": gatherers, "Botanist": gatherers, "Fisher": gatherers,
    }

    for cj in class_jobs:
        job = cj.get("Job", {}) or cj.get("Class", {})
        job_name = job.get("Name", "")
        level = cj.get("Level", 0)

        if level > 0:
            role_list = ROLE_MAP.get(job_name, [])
            role_list.append((job_name, level))

    def print_role(name: str, jobs: list, color: str):
        if jobs:
            sorted_jobs = sorted(jobs, key=lambda x: -x[1])
            job_str = " | ".join(f"{j[0]}: {j[1]}" for j in sorted_jobs)
            console.print(f"[{color}]{name}:[/{color}] {job_str}")

    print_role("Tanks", tanks, "blue")
    print_role("Healers", healers, "green")
    print_role("Melee DPS", melee, "red")
    print_role("Ranged DPS", ranged, "yellow")
    print_role("Casters", casters, "magenta")
    print_role("Crafters", crafters, "cyan")
    print_role("Gatherers", gatherers, "green")


def _show_achievements(achievements: dict):
    """Display achievements summary."""
    console.print("\n[bold cyan]Achievements[/bold cyan]")

    points = achievements.get("Points", 0)
    console.print(f"Total Points: [yellow]{points:,}[/yellow]")

    achievement_list = achievements.get("List", [])
    if achievement_list:
        console.print(f"Total Achievements: {len(achievement_list)}")

        # Show most recent
        recent = sorted(achievement_list, key=lambda x: x.get("Date", 0), reverse=True)[:5]
        if recent:
            console.print("\n[dim]Recent Achievements:[/dim]")
            for ach in recent:
                name = ach.get("Name", "Unknown")
                console.print(f"  - {name}")


@click.command("fc-search")
@click.argument("name")
@click.option(
    "-s", "--server",
    default=None,
    help="Server to search on (optional)."
)
def fc_search(name: str, server: str | None):
    """Search for a Free Company on the Lodestone.

    Examples:
        tc fc-search "Company Name"
        tc fc-search "Company Name" --server Gilgamesh
    """
    client = get_lodestone_client()

    try:
        results = client.search_free_company(name, server)

        if not results:
            print_warning(f"No Free Companies found matching '{name}'")
            return

        table = Table(title="Free Company Search Results", show_header=True, header_style="bold cyan")
        table.add_column("ID", style="dim", width=20)
        table.add_column("Name", style="white")
        table.add_column("Server", style="cyan")
        table.add_column("Members", justify="right", width=8)

        for fc in results[:20]:
            table.add_row(
                str(fc.get("ID", "")),
                fc.get("Name", "Unknown"),
                fc.get("Server", "Unknown"),
                str(fc.get("ActiveMembers", "?")),
            )

        console.print(table)
        console.print(f"\n[dim]Found {len(results)} Free Company(s)[/dim]")

    except APIError as e:
        print_error(f"Failed to search Free Companies: {e}")


@click.command("fc")
@click.argument("fc_id")
def fc(fc_id: str):
    """Look up detailed Free Company information.

    Examples:
        tc fc 9234567890123456789
    """
    client = get_lodestone_client()

    try:
        data = client.get_free_company(int(fc_id))

        if not data:
            print_error(f"Free Company with ID {fc_id} not found.")
            return

        fc_data = data.get("FreeCompany", {})

        # Build info panel
        content = Text()
        content.append(fc_data.get("Name", "Unknown"), style="bold white")
        content.append(f" «{fc_data.get('Tag', '')}»\n", style="dim")
        content.append(f"Server: {fc_data.get('Server', 'Unknown')}\n", style="cyan")
        content.append(f"Formed: {fc_data.get('Formed', 'Unknown')}\n", style="dim")
        content.append(f"\nMembers: {fc_data.get('ActiveMembers', '?')}\n", style="yellow")
        content.append(f"Rank: {fc_data.get('Rank', '?')}\n")

        # Estate
        estate = fc_data.get("Estate", {})
        if estate:
            content.append(f"\nEstate: {estate.get('Name', 'None')}\n", style="green")
            if estate.get("Plot"):
                content.append(f"  {estate.get('Plot', '')}\n", style="dim")

        # Slogan
        slogan = fc_data.get("Slogan", "")
        if slogan:
            content.append(f"\nSlogan: {slogan}\n", style="dim italic")

        panel = Panel(content, title="Free Company", border_style="cyan")
        console.print(panel)

        # Focus and seeking info
        focus = fc_data.get("Focus", [])
        if focus:
            focus_str = ", ".join(f.get("Name", "") for f in focus if f.get("Status"))
            if focus_str:
                console.print(f"\n[dim]Focus: {focus_str}[/dim]")

        seeking = fc_data.get("Seeking", [])
        if seeking:
            seeking_str = ", ".join(s.get("Name", "") for s in seeking if s.get("Status"))
            if seeking_str:
                console.print(f"[dim]Seeking: {seeking_str}[/dim]")

    except APIError as e:
        print_error(f"Failed to fetch Free Company: {e}")
    except ValueError:
        print_error("Invalid Free Company ID. FC IDs are long numbers.")
