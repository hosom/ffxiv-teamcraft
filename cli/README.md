# Teamcraft CLI

A command-line interface for FFXIV Teamcraft - crafting, gathering, and game data tools.

## Features

- **Item Search** - Search for items, recipes, actions, and more
- **Recipe Lookup** - View recipe details, ingredients, and material trees
- **Market Board** - Check current prices and sale history via Universalis
- **Character Lookup** - Search Lodestone for characters and Free Companies
- **Crafting Lists** - Create and manage local crafting lists
- **Cloud Sync** - Sync lists with your Teamcraft account
- **Authentication** - Login with your Teamcraft account
- **Multi-language** - Support for EN, DE, FR, JA, KO, ZH

## Installation

### From Source

```bash
cd cli
pip install -e .
```

### With pip

```bash
pip install teamcraft-cli
```

## Quick Start

```bash
# Search for items
tc search "Iron Ingot"

# Look up item details
tc item 5057

# View a recipe with ingredient tree
tc recipe 1234 --tree

# Check market prices
tc market 5057 --world Gilgamesh

# Search for a character
tc character-search "Firstname Lastname"

# Configure your world/datacenter
tc config set world Gilgamesh
tc config set datacenter Aether
```

## Commands

### Search

```bash
# Search items (default)
tc search "Exarchic"

# Search recipes
tc search "Iron Ingot" --type Recipe

# Search in a specific language
tc search "アイアンインゴット" --lang ja
```

### Item Lookup

```bash
# View item details
tc item 5057

# Show item sources (crafting, vendors, drops)
tc item 5057 --sources

# Show recipes that use this item
tc item 5057 --recipes
```

### Recipe Lookup

```bash
# View recipe details
tc recipe 1234

# Show full ingredient tree
tc recipe 1234 --tree

# Calculate materials for multiple crafts
tc recipe 1234 --count 10 --tree

# Search recipes by result name
tc recipe-search "Exarchic" --job BSM --min-level 80
```

### Market Board

```bash
# Check current listings
tc market 5057

# Filter by world/datacenter
tc market 5057 --world Gilgamesh

# Show only HQ listings
tc market 5057 --hq

# View sale history
tc market 5057 --history

# Compare prices across a datacenter
tc market-compare 5057 --datacenter Aether
```

### Character & FC Lookup

```bash
# Search for a character
tc character-search "Firstname Lastname"
tc character-search "Firstname Lastname" --server Gilgamesh

# View character details
tc character 12345678
tc character 12345678 --achievements

# Search for Free Companies
tc fc-search "Company Name"

# View FC details
tc fc 9234567890123456789
```

### Authentication

```bash
# Login to your Teamcraft account
tc auth login

# Check authentication status
tc auth status

# Logout
tc auth logout

# Register a new account
tc auth register

# Request password reset
tc auth reset-password
```

### Crafting Lists

```bash
# View all local lists
tc lists show

# Create a new list
tc lists create "Weekly Crafts"

# Add items to a list
tc lists add "Weekly Crafts" 5057 10

# View a list with materials breakdown
tc lists view "Weekly Crafts" --materials

# Export a list
tc lists export "Weekly Crafts" --format csv

# Import from Teamcraft (public lists)
tc lists import https://ffxivteamcraft.com/list/abc123
```

### Cloud Sync (requires login)

```bash
# View lists in your Teamcraft account
tc lists cloud

# Upload a local list to Teamcraft
tc lists push "My List"
tc lists push "My List" --public

# Download a list from your account
tc lists pull abc123def456
tc lists pull abc123def456 --name "Local Name"

# Sync a list with the cloud
tc lists sync "My List"
tc lists sync "My List" --direction push
```

### Configuration

```bash
# Show current settings
tc config show

# Set your language
tc config set language ja

# Set your world/datacenter
tc config set world Gilgamesh
tc config set datacenter Aether

# View config paths
tc config path
```

### Utility Commands

```bash
# Quick materials calculation
tc materials 5057 --count 10

# View item sources
tc sources 5057

# Clear API cache
tc cache-clear

# Show CLI info
tc info
```

## Configuration

Configuration is stored in your user config directory:
- Linux: `~/.config/teamcraft-cli/config.yaml`
- macOS: `~/Library/Application Support/teamcraft-cli/config.yaml`
- Windows: `%APPDATA%\teamcraft-cli\config.yaml`

### Options

| Setting | Description | Default |
|---------|-------------|---------|
| `language` | Display language (en, de, fr, ja, ko, zh) | `en` |
| `datacenter` | Your datacenter for market lookups | `None` |
| `world` | Your home world | `None` |
| `cache.enabled` | Enable API response caching | `true` |
| `cache.ttl_seconds` | Cache lifetime in seconds | `3600` |
| `display.max_results` | Default max search results | `25` |

## Data Sources

- **Local Game Data**: Uses the bundled FFXIV game data from Teamcraft
- **Market Board**: [Universalis](https://universalis.app/) API
- **Character Data**: [FFXIV Lodestone](https://na.finalfantasyxiv.com/lodestone/) via Teamcraft's API
- **Search**: Teamcraft's search API for advanced queries
- **Cloud Storage**: Firebase/Firestore (same backend as Teamcraft web app)

## Security

Authentication tokens are stored securely:
- **Linux/macOS**: System keychain via `keyring` library
- **Windows**: Windows Credential Manager
- **Fallback**: Encrypted file in config directory with restricted permissions

Your password is never stored locally - only OAuth tokens that can be revoked.

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black teamcraft_cli
ruff check teamcraft_cli
```

## License

MIT License - See the main Teamcraft repository for details.

## Links

- [FFXIV Teamcraft](https://ffxivteamcraft.com/)
- [Teamcraft Wiki](https://wiki.ffxivteamcraft.com/)
- [GitHub Repository](https://github.com/ffxiv-teamcraft/ffxiv-teamcraft)
- [Discord](https://discord.gg/r6qxt6P)
