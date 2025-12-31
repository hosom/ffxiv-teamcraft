"""Crafting list management commands for Teamcraft CLI."""

import json
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from ..api.client import get_teamcraft_client, APIError
from ..config import get_config
from ..data.loader import get_loader
from ..utils.display import print_error, print_warning, print_info, print_success, format_job

console = Console()


def get_lists_dir() -> Path:
    """Get the directory for storing local lists."""
    config = get_config()
    lists_dir = config.data_dir / "lists"
    lists_dir.mkdir(parents=True, exist_ok=True)
    return lists_dir


@click.group()
def lists():
    """Manage crafting lists.

    Lists can be stored locally or fetched from Teamcraft.

    Examples:
        tc lists show
        tc lists create "My List"
        tc lists add mylist 5057 10
    """
    pass


@lists.command("show")
def lists_show():
    """Show all local lists."""
    lists_dir = get_lists_dir()
    list_files = list(lists_dir.glob("*.json"))

    if not list_files:
        print_warning("No local lists found.")
        print_info("Create a list with: tc lists create <name>")
        return

    table = Table(title="Local Crafting Lists", show_header=True, header_style="bold cyan")
    table.add_column("Name", style="white")
    table.add_column("Items", justify="right", width=8)
    table.add_column("Created", style="dim")

    for list_file in sorted(list_files):
        try:
            with open(list_file, "r", encoding="utf-8") as f:
                list_data = json.load(f)
                name = list_data.get("name", list_file.stem)
                items = len(list_data.get("items", []))
                created = list_data.get("created", "Unknown")
                table.add_row(name, str(items), created)
        except (json.JSONDecodeError, OSError):
            table.add_row(list_file.stem, "?", "[red]Error[/red]")

    console.print(table)


@lists.command("create")
@click.argument("name")
def lists_create(name: str):
    """Create a new crafting list.

    Examples:
        tc lists create "Raid Gear"
        tc lists create weekly-crafts
    """
    import datetime

    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    list_file = lists_dir / f"{safe_name}.json"

    if list_file.exists():
        print_error(f"List '{name}' already exists.")
        return

    list_data = {
        "name": name,
        "items": [],
        "created": datetime.datetime.now().isoformat(),
        "modified": datetime.datetime.now().isoformat(),
    }

    with open(list_file, "w", encoding="utf-8") as f:
        json.dump(list_data, f, indent=2)

    print_success(f"Created list '{name}'")
    console.print(f"[dim]File: {list_file}[/dim]")


@lists.command("delete")
@click.argument("name")
@click.confirmation_option(prompt="Are you sure you want to delete this list?")
def lists_delete(name: str):
    """Delete a crafting list.

    Examples:
        tc lists delete "old-list"
    """
    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"List '{name}' not found.")
        return

    list_file.unlink()
    print_success(f"Deleted list '{name}'")


@lists.command("add")
@click.argument("list_name")
@click.argument("item_id", type=int)
@click.argument("quantity", type=int, default=1)
def lists_add(list_name: str, item_id: int, quantity: int):
    """Add an item to a crafting list.

    Examples:
        tc lists add mylist 5057 10
        tc lists add "Raid Gear" 33216 1
    """
    import datetime

    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"List '{list_name}' not found.")
        print_info(f"Create it with: tc lists create \"{list_name}\"")
        return

    # Get item name
    loader = get_loader()
    config = get_config()
    item_data = loader.get_item(item_id)
    item_name = "Unknown Item"
    if item_data:
        item_name = item_data.get(config.language) or item_data.get("en", f"Item #{item_id}")

    with open(list_file, "r", encoding="utf-8") as f:
        list_data = json.load(f)

    # Check if item already exists
    existing = None
    for item in list_data.get("items", []):
        if item.get("id") == item_id:
            existing = item
            break

    if existing:
        existing["quantity"] += quantity
        print_success(f"Updated {item_name}: now {existing['quantity']} total")
    else:
        list_data.setdefault("items", []).append({
            "id": item_id,
            "quantity": quantity,
        })
        print_success(f"Added {item_name} x{quantity} to '{list_name}'")

    list_data["modified"] = datetime.datetime.now().isoformat()

    with open(list_file, "w", encoding="utf-8") as f:
        json.dump(list_data, f, indent=2)


@lists.command("remove")
@click.argument("list_name")
@click.argument("item_id", type=int)
def lists_remove(list_name: str, item_id: int):
    """Remove an item from a crafting list.

    Examples:
        tc lists remove mylist 5057
    """
    import datetime

    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"List '{list_name}' not found.")
        return

    with open(list_file, "r", encoding="utf-8") as f:
        list_data = json.load(f)

    original_len = len(list_data.get("items", []))
    list_data["items"] = [i for i in list_data.get("items", []) if i.get("id") != item_id]

    if len(list_data["items"]) == original_len:
        print_warning(f"Item {item_id} was not in the list.")
        return

    list_data["modified"] = datetime.datetime.now().isoformat()

    with open(list_file, "w", encoding="utf-8") as f:
        json.dump(list_data, f, indent=2)

    print_success(f"Removed item {item_id} from '{list_name}'")


@lists.command("view")
@click.argument("list_name")
@click.option(
    "-l", "--lang",
    default=None,
    type=click.Choice(["en", "de", "fr", "ja", "ko", "zh"]),
    help="Language for item names."
)
@click.option(
    "-m", "--materials",
    is_flag=True,
    help="Show materials breakdown."
)
def lists_view(list_name: str, lang: str | None, materials: bool):
    """View a crafting list.

    Examples:
        tc lists view mylist
        tc lists view mylist --materials
    """
    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"List '{list_name}' not found.")
        return

    config = get_config()
    lang = lang or config.language
    loader = get_loader()
    items_data = loader.get_items()

    with open(list_file, "r", encoding="utf-8") as f:
        list_data = json.load(f)

    console.print(Panel(
        f"[dim]Created: {list_data.get('created', 'Unknown')}[/dim]\n"
        f"[dim]Modified: {list_data.get('modified', 'Unknown')}[/dim]",
        title=f"[bold]{list_data.get('name', list_name)}[/bold]",
        border_style="cyan"
    ))

    if not list_data.get("items"):
        print_warning("List is empty.")
        return

    # Show items
    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", style="dim", width=8)
    table.add_column("Item", style="white")
    table.add_column("Qty", justify="right", width=6)

    for item in list_data.get("items", []):
        item_id = item.get("id")
        item_info = items_data.get(str(item_id), {})
        item_name = item_info.get(lang) or item_info.get("en", f"Item #{item_id}")
        table.add_row(str(item_id), item_name, str(item.get("quantity", 1)))

    console.print(table)

    # Show materials breakdown if requested
    if materials:
        _show_materials_breakdown(list_data.get("items", []), lang, loader, items_data)


def _show_materials_breakdown(items: list, lang: str, loader, items_data: dict):
    """Calculate and show total materials needed."""
    console.print("\n[bold cyan]Materials Breakdown[/bold cyan]")

    recipes = loader.get_recipes()
    totals: dict[int, int] = {}

    for item in items:
        item_id = item.get("id")
        quantity = item.get("quantity", 1)

        # Find recipe for this item
        item_recipes = [r for r in recipes if r.get("result") == item_id]

        if item_recipes:
            recipe = item_recipes[0]
            yields = recipe.get("yields", 1)
            crafts_needed = (quantity + yields - 1) // yields

            for ing in recipe.get("ingredients", []):
                ing_id = ing.get("id")
                ing_amount = ing.get("amount", 1) * crafts_needed
                totals[ing_id] = totals.get(ing_id, 0) + ing_amount
        else:
            # Item is not craftable, add it directly
            totals[item_id] = totals.get(item_id, 0) + quantity

    # Display totals
    table = Table(show_header=True, header_style="bold")
    table.add_column("ID", style="dim", width=8)
    table.add_column("Material", style="white")
    table.add_column("Total", justify="right", width=8)

    for mat_id, amount in sorted(totals.items()):
        mat_info = items_data.get(str(mat_id), {})
        mat_name = mat_info.get(lang) or mat_info.get("en", f"Item #{mat_id}")
        table.add_row(str(mat_id), mat_name, str(amount))

    console.print(table)


@lists.command("export")
@click.argument("list_name")
@click.option(
    "-f", "--format",
    "output_format",
    default="json",
    type=click.Choice(["json", "csv", "text"]),
    help="Export format."
)
@click.option(
    "-o", "--output",
    default=None,
    help="Output file path."
)
def lists_export(list_name: str, output_format: str, output: str | None):
    """Export a crafting list.

    Examples:
        tc lists export mylist
        tc lists export mylist --format csv -o mylist.csv
    """
    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"List '{list_name}' not found.")
        return

    config = get_config()
    loader = get_loader()
    items_data = loader.get_items()

    with open(list_file, "r", encoding="utf-8") as f:
        list_data = json.load(f)

    if output_format == "json":
        content = json.dumps(list_data, indent=2)
        extension = ".json"
    elif output_format == "csv":
        lines = ["id,name,quantity"]
        for item in list_data.get("items", []):
            item_id = item.get("id")
            item_info = items_data.get(str(item_id), {})
            item_name = item_info.get(config.language) or item_info.get("en", f"Item #{item_id}")
            lines.append(f'{item_id},"{item_name}",{item.get("quantity", 1)}')
        content = "\n".join(lines)
        extension = ".csv"
    else:  # text
        lines = [f"# {list_data.get('name', list_name)}", ""]
        for item in list_data.get("items", []):
            item_id = item.get("id")
            item_info = items_data.get(str(item_id), {})
            item_name = item_info.get(config.language) or item_info.get("en", f"Item #{item_id}")
            lines.append(f"- {item_name} x{item.get('quantity', 1)}")
        content = "\n".join(lines)
        extension = ".txt"

    if output:
        output_path = Path(output)
    else:
        output_path = Path(f"{safe_name}{extension}")

    output_path.write_text(content, encoding="utf-8")
    print_success(f"Exported to {output_path}")


@lists.command("import")
@click.argument("url_or_id")
def lists_import(url_or_id: str):
    """Import a list from Teamcraft by URL or ID.

    Examples:
        tc lists import abc123
        tc lists import https://ffxivteamcraft.com/list/abc123
    """
    # Extract list ID from URL if needed
    if "ffxivteamcraft.com" in url_or_id:
        parts = url_or_id.rstrip("/").split("/")
        list_id = parts[-1]
    else:
        list_id = url_or_id

    client = get_teamcraft_client()

    try:
        data = client.get_list(list_id)
        if not data:
            print_error(f"List '{list_id}' not found on Teamcraft.")
            return

        # Convert to local format
        import datetime
        list_data = {
            "name": data.get("name", f"Imported-{list_id[:8]}"),
            "items": [],
            "created": datetime.datetime.now().isoformat(),
            "modified": datetime.datetime.now().isoformat(),
            "source": f"teamcraft:{list_id}",
        }

        # Extract items from the list
        for item in data.get("items", []):
            list_data["items"].append({
                "id": item.get("id"),
                "quantity": item.get("amount", 1),
            })

        # Save locally
        lists_dir = get_lists_dir()
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_data["name"])
        list_file = lists_dir / f"{safe_name}.json"

        with open(list_file, "w", encoding="utf-8") as f:
            json.dump(list_data, f, indent=2)

        print_success(f"Imported list '{list_data['name']}' with {len(list_data['items'])} items")

    except APIError as e:
        print_error(f"Failed to import list: {e}")


# ============================================================================
# Cloud Sync Commands (require authentication)
# ============================================================================


@lists.command("cloud")
def lists_cloud():
    """Show lists from your Teamcraft account.

    Requires authentication. Login with: tc auth login

    Examples:
        tc lists cloud
    """
    from ..auth import get_auth
    from ..firestore import get_firestore, FirestoreError

    auth = get_auth()
    if not auth.is_logged_in:
        print_error("Not logged in. Use 'tc auth login' first.")
        return

    try:
        firestore = get_firestore()
        cloud_lists = firestore.get_user_lists()

        if not cloud_lists:
            print_warning("No lists found in your Teamcraft account.")
            print_info("Create lists on ffxivteamcraft.com or push local lists with 'tc lists push'")
            return

        table = Table(title="Teamcraft Cloud Lists", show_header=True, header_style="bold cyan")
        table.add_column("ID", style="dim", width=24)
        table.add_column("Name", style="white")
        table.add_column("Items", justify="right", width=8)
        table.add_column("Public", width=6)

        for lst in cloud_lists:
            list_id = lst.get("$key", "?")
            name = lst.get("name", "Unnamed")
            items_count = len(lst.get("items", [])) + len(lst.get("finalItems", []))
            public = "[green]✓[/green]" if lst.get("public") else ""

            table.add_row(list_id, name, str(items_count), public)

        console.print(table)
        console.print(f"\n[dim]Found {len(cloud_lists)} list(s) in your account[/dim]")
        console.print("[dim]Use 'tc lists pull <id>' to download a list[/dim]")

    except FirestoreError as e:
        print_error(f"Failed to fetch cloud lists: {e}")


@lists.command("push")
@click.argument("list_name")
@click.option("--public/--private", default=False, help="Make the list public.")
def lists_push(list_name: str, public: bool):
    """Upload a local list to your Teamcraft account.

    Requires authentication. Login with: tc auth login

    Examples:
        tc lists push mylist
        tc lists push mylist --public
    """
    from ..auth import get_auth
    from ..firestore import get_firestore, FirestoreError

    auth = get_auth()
    if not auth.is_logged_in:
        print_error("Not logged in. Use 'tc auth login' first.")
        return

    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"Local list '{list_name}' not found.")
        return

    with open(list_file, "r", encoding="utf-8") as f:
        local_data = json.load(f)

    # Convert to Teamcraft list format
    cloud_data = {
        "name": local_data.get("name", list_name),
        "public": public,
        "items": [],
        "finalItems": [],
    }

    # Convert items to Teamcraft format
    for item in local_data.get("items", []):
        cloud_data["finalItems"].append({
            "id": item.get("id"),
            "amount": item.get("quantity", 1),
            "done": 0,
            "used": 0,
            "yield": 1,
        })

    try:
        console.print("[dim]Uploading list...[/dim]")
        firestore = get_firestore()
        doc_id = firestore.create_list(cloud_data)

        # Update local file with cloud ID
        local_data["cloud_id"] = doc_id
        with open(list_file, "w", encoding="utf-8") as f:
            json.dump(local_data, f, indent=2)

        print_success(f"Uploaded list '{list_name}' to Teamcraft")
        console.print(f"[dim]Cloud ID: {doc_id}[/dim]")
        console.print(f"[cyan]https://ffxivteamcraft.com/list/{doc_id}[/cyan]")

    except FirestoreError as e:
        print_error(f"Failed to upload list: {e}")


@lists.command("pull")
@click.argument("list_id")
@click.option("--name", "-n", default=None, help="Local name for the list.")
def lists_pull(list_id: str, name: str | None):
    """Download a list from your Teamcraft account.

    Requires authentication. Login with: tc auth login

    Examples:
        tc lists pull abc123def456
        tc lists pull abc123def456 --name "My Raid Gear"
    """
    import datetime
    from ..auth import get_auth
    from ..firestore import get_firestore, FirestoreError

    auth = get_auth()
    if not auth.is_logged_in:
        print_error("Not logged in. Use 'tc auth login' first.")
        return

    try:
        console.print("[dim]Downloading list...[/dim]")
        firestore = get_firestore()
        cloud_list = firestore.get_document("lists", list_id)

        if not cloud_list:
            print_error(f"List '{list_id}' not found.")
            return

        # Convert to local format
        list_name = name or cloud_list.get("name", f"cloud-{list_id[:8]}")
        local_data = {
            "name": list_name,
            "items": [],
            "created": datetime.datetime.now().isoformat(),
            "modified": datetime.datetime.now().isoformat(),
            "cloud_id": list_id,
        }

        # Extract items from both items and finalItems
        for item in cloud_list.get("items", []):
            if isinstance(item, dict) and item.get("id"):
                local_data["items"].append({
                    "id": item.get("id"),
                    "quantity": item.get("amount", 1),
                })

        for item in cloud_list.get("finalItems", []):
            if isinstance(item, dict) and item.get("id"):
                local_data["items"].append({
                    "id": item.get("id"),
                    "quantity": item.get("amount", 1),
                })

        # Save locally
        lists_dir = get_lists_dir()
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
        list_file = lists_dir / f"{safe_name}.json"

        with open(list_file, "w", encoding="utf-8") as f:
            json.dump(local_data, f, indent=2)

        print_success(f"Downloaded list '{list_name}' with {len(local_data['items'])} items")
        console.print(f"[dim]Saved to: {list_file}[/dim]")

    except FirestoreError as e:
        print_error(f"Failed to download list: {e}")


@lists.command("sync")
@click.argument("list_name")
@click.option(
    "--direction",
    "-d",
    type=click.Choice(["push", "pull", "both"]),
    default="both",
    help="Sync direction."
)
def lists_sync(list_name: str, direction: str):
    """Sync a local list with Teamcraft cloud.

    Requires the list to have been previously pushed or pulled.

    Examples:
        tc lists sync mylist
        tc lists sync mylist --direction push
    """
    import datetime
    from ..auth import get_auth
    from ..firestore import get_firestore, FirestoreError

    auth = get_auth()
    if not auth.is_logged_in:
        print_error("Not logged in. Use 'tc auth login' first.")
        return

    lists_dir = get_lists_dir()
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in list_name)
    list_file = lists_dir / f"{safe_name}.json"

    if not list_file.exists():
        print_error(f"Local list '{list_name}' not found.")
        return

    with open(list_file, "r", encoding="utf-8") as f:
        local_data = json.load(f)

    cloud_id = local_data.get("cloud_id")
    if not cloud_id:
        print_error("This list has no cloud ID. Push it first with 'tc lists push'")
        return

    try:
        firestore = get_firestore()

        if direction in ("pull", "both"):
            # Pull from cloud
            console.print("[dim]Pulling from cloud...[/dim]")
            cloud_list = firestore.get_document("lists", cloud_id)

            if cloud_list:
                # Update local items from cloud
                local_data["items"] = []
                for item in cloud_list.get("items", []):
                    if isinstance(item, dict) and item.get("id"):
                        local_data["items"].append({
                            "id": item.get("id"),
                            "quantity": item.get("amount", 1),
                        })
                for item in cloud_list.get("finalItems", []):
                    if isinstance(item, dict) and item.get("id"):
                        local_data["items"].append({
                            "id": item.get("id"),
                            "quantity": item.get("amount", 1),
                        })
                local_data["modified"] = datetime.datetime.now().isoformat()
                print_info(f"Pulled {len(local_data['items'])} items from cloud")

        if direction in ("push", "both"):
            # Push to cloud
            console.print("[dim]Pushing to cloud...[/dim]")
            cloud_data = {
                "name": local_data.get("name", list_name),
                "items": [],
                "finalItems": [],
            }
            for item in local_data.get("items", []):
                cloud_data["finalItems"].append({
                    "id": item.get("id"),
                    "amount": item.get("quantity", 1),
                    "done": 0,
                    "used": 0,
                    "yield": 1,
                })
            firestore.update_list(cloud_id, cloud_data)
            print_info(f"Pushed {len(local_data['items'])} items to cloud")

        # Save local file
        with open(list_file, "w", encoding="utf-8") as f:
            json.dump(local_data, f, indent=2)

        print_success(f"Synced list '{list_name}'")

    except FirestoreError as e:
        print_error(f"Failed to sync list: {e}")
