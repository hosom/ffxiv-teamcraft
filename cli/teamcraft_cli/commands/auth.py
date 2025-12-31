"""Authentication commands for Teamcraft CLI."""

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ..auth import get_auth, AuthError
from ..firestore import get_firestore, FirestoreError
from ..utils.display import print_success, print_error, print_warning, print_info

console = Console()


@click.group()
def auth():
    """Manage Teamcraft account authentication.

    Login to sync your lists and access your Teamcraft data.

    Examples:
        tc auth login
        tc auth status
        tc auth logout
    """
    pass


@auth.command()
@click.option("--email", "-e", prompt=True, help="Your Teamcraft account email.")
@click.option(
    "--password",
    "-p",
    prompt=True,
    hide_input=True,
    help="Your Teamcraft account password.",
)
def login(email: str, password: str):
    """Login to your Teamcraft account.

    Your credentials are used to authenticate with Firebase (Teamcraft's auth provider).
    Tokens are stored securely in your system keychain.

    Examples:
        tc auth login
        tc auth login --email user@example.com
    """
    auth_client = get_auth()

    try:
        console.print("[dim]Authenticating...[/dim]")
        tokens = auth_client.login(email, password)
        print_success(f"Logged in as {tokens.email}")

        # Try to fetch user profile
        try:
            firestore = get_firestore()
            profile = firestore.get_user_profile()
            if profile and profile.get("defaultLodestoneId"):
                console.print(f"[dim]Character linked: {profile.get('defaultLodestoneId')}[/dim]")
        except FirestoreError:
            pass  # Profile fetch is optional

    except AuthError as e:
        error_messages = {
            "EMAIL_NOT_FOUND": "No account found with this email address.",
            "INVALID_PASSWORD": "Incorrect password.",
            "INVALID_EMAIL": "Invalid email address format.",
            "USER_DISABLED": "This account has been disabled.",
            "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many failed attempts. Please try again later.",
        }
        message = error_messages.get(str(e), str(e))
        print_error(f"Login failed: {message}")


@auth.command()
def logout():
    """Logout from your Teamcraft account.

    This clears stored authentication tokens from your system.
    """
    auth_client = get_auth()

    if not auth_client.is_logged_in:
        print_warning("You are not logged in.")
        return

    email = auth_client.current_user.get("email", "Unknown") if auth_client.current_user else "Unknown"
    auth_client.logout()
    print_success(f"Logged out from {email}")


@auth.command()
def status():
    """Check your current authentication status.

    Shows whether you're logged in and displays account information.
    """
    auth_client = get_auth()

    if not auth_client.is_logged_in:
        console.print(Panel(
            "[yellow]Not logged in[/yellow]\n\n"
            "Login with: [cyan]tc auth login[/cyan]",
            title="Authentication Status",
            border_style="yellow",
        ))
        return

    user = auth_client.current_user
    console.print(Panel(
        f"[green]✓ Logged in[/green]\n\n"
        f"Email: [cyan]{user.get('email', 'Unknown')}[/cyan]\n"
        f"User ID: [dim]{user.get('user_id', 'Unknown')}[/dim]",
        title="Authentication Status",
        border_style="green",
    ))

    # Try to show additional profile info
    try:
        firestore = get_firestore()
        profile = firestore.get_user_profile()
        if profile:
            console.print("\n[bold]Teamcraft Profile[/bold]")
            if profile.get("defaultLodestoneId"):
                console.print(f"  Linked Character: {profile.get('defaultLodestoneId')}")
            if profile.get("contacts"):
                console.print(f"  Contacts: {len(profile.get('contacts', []))}")
    except FirestoreError as e:
        console.print(f"\n[dim]Could not fetch profile: {e}[/dim]")


@auth.command()
@click.option("--email", "-e", prompt=True, help="Email for the new account.")
@click.option(
    "--password",
    "-p",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Password for the new account.",
)
def register(email: str, password: str):
    """Register a new Teamcraft account.

    Creates a new account with email and password authentication.
    Note: You may also need to complete registration on ffxivteamcraft.com.

    Examples:
        tc auth register
        tc auth register --email user@example.com
    """
    auth_client = get_auth()

    if len(password) < 6:
        print_error("Password must be at least 6 characters long.")
        return

    try:
        console.print("[dim]Creating account...[/dim]")
        tokens = auth_client.register(email, password)
        print_success(f"Account created and logged in as {tokens.email}")
        print_info("Visit ffxivteamcraft.com to complete your profile setup.")

    except AuthError as e:
        error_messages = {
            "EMAIL_EXISTS": "An account with this email already exists.",
            "INVALID_EMAIL": "Invalid email address format.",
            "WEAK_PASSWORD": "Password is too weak. Use at least 6 characters.",
            "OPERATION_NOT_ALLOWED": "Account creation is currently disabled.",
        }
        message = error_messages.get(str(e), str(e))
        print_error(f"Registration failed: {message}")


@auth.command("reset-password")
@click.option("--email", "-e", prompt=True, help="Email address for password reset.")
def reset_password(email: str):
    """Request a password reset email.

    Sends a password reset link to your email address.

    Examples:
        tc auth reset-password
        tc auth reset-password --email user@example.com
    """
    auth_client = get_auth()

    try:
        console.print("[dim]Sending reset email...[/dim]")
        auth_client.send_password_reset(email)
        print_success(f"Password reset email sent to {email}")
        print_info("Check your inbox and follow the link to reset your password.")

    except AuthError as e:
        error_messages = {
            "EMAIL_NOT_FOUND": "No account found with this email address.",
            "INVALID_EMAIL": "Invalid email address format.",
        }
        message = error_messages.get(str(e), str(e))
        print_error(f"Failed to send reset email: {message}")


@auth.command("whoami")
def whoami():
    """Show current user info (shortcut for 'auth status')."""
    auth_client = get_auth()

    if not auth_client.is_logged_in:
        console.print("[yellow]Not logged in[/yellow]")
        return

    user = auth_client.current_user
    console.print(f"[green]{user.get('email', 'Unknown')}[/green]")
