"""Data loading module for FFXIV Teamcraft game data."""

import json
from pathlib import Path
from typing import Any

from ..config import get_config

# Path to the data directory relative to the repository root
DATA_DIR = Path(__file__).parent.parent.parent.parent / "libs" / "data" / "src" / "lib" / "json"
EXTRACTS_FILE = Path(__file__).parent.parent.parent.parent / "libs" / "data" / "src" / "lib" / "extracts" / "extracts.json"


class DataLoader:
    """Loads and caches game data from JSON files."""

    def __init__(self, data_dir: Path | None = None):
        self._data_dir = data_dir or DATA_DIR
        self._cache: dict[str, Any] = {}
        self._config = get_config()

    def _load_json(self, filename: str) -> Any:
        """Load a JSON file, using cache if available."""
        if filename in self._cache:
            return self._cache[filename]

        file_path = self._data_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Data file not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            self._cache[filename] = data
            return data

    def clear_cache(self) -> None:
        """Clear the data cache."""
        self._cache.clear()

    @property
    def language(self) -> str:
        """Get the current language setting."""
        return self._config.language

    def get_items(self) -> dict[str, dict]:
        """Load items data (ID -> localized names)."""
        return self._load_json("items.json")

    def get_item(self, item_id: int | str) -> dict | None:
        """Get a single item by ID."""
        items = self.get_items()
        return items.get(str(item_id))

    def get_item_name(self, item_id: int | str, lang: str | None = None) -> str | None:
        """Get item name in specified language."""
        item = self.get_item(item_id)
        if not item:
            return None
        lang = lang or self.language
        return item.get(lang) or item.get("en")

    def get_recipes(self) -> list[dict]:
        """Load all recipes data."""
        return self._load_json("recipes.json")

    def get_recipe(self, recipe_id: int) -> dict | None:
        """Get a single recipe by ID."""
        recipes = self.get_recipes()
        for recipe in recipes:
            if recipe.get("id") == recipe_id:
                return recipe
        return None

    def get_recipes_for_item(self, item_id: int) -> list[dict]:
        """Get all recipes that produce a given item."""
        recipes = self.get_recipes()
        return [r for r in recipes if r.get("result") == item_id]

    def get_actions(self) -> dict[str, dict]:
        """Load actions data."""
        return self._load_json("actions.json")

    def get_craft_actions(self) -> dict[str, dict]:
        """Load crafting actions data."""
        return self._load_json("craft-actions.json")

    def get_job_names(self) -> dict[str, dict]:
        """Load job names."""
        return self._load_json("job-name.json")

    def get_job_abbrs(self) -> dict[str, dict]:
        """Load job abbreviations."""
        return self._load_json("job-abbr.json")

    def get_item_icons(self) -> dict[str, int]:
        """Load item icon IDs."""
        return self._load_json("item-icons.json")

    def get_item_levels(self) -> dict[str, int]:
        """Load item levels."""
        return self._load_json("ilvls.json")

    def get_gathering_items(self) -> dict[str, dict]:
        """Load gathering items data."""
        return self._load_json("gathering-items.json")

    def get_gathering_types(self) -> dict[str, dict]:
        """Load gathering types."""
        return self._load_json("gathering-types.json")

    def get_fishing_spots(self) -> dict[str, dict]:
        """Load fishing spots data."""
        return self._load_json("fishing-spots.json")

    def get_fishes(self) -> dict[str, dict]:
        """Load fish data."""
        return self._load_json("fishes.json")

    def get_baits(self) -> dict[str, dict]:
        """Load bait data."""
        return self._load_json("baits.json")

    def get_maps(self) -> dict[str, dict]:
        """Load map data."""
        return self._load_json("maps.json")

    def get_places(self) -> dict[str, dict]:
        """Load place names."""
        return self._load_json("places.json")

    def get_aetherytes(self) -> dict[str, dict]:
        """Load aetheryte data."""
        return self._load_json("aetherytes.json")

    def get_instances(self) -> dict[str, dict]:
        """Load instance/dungeon data."""
        return self._load_json("instances.json")

    def get_npcs(self) -> dict[str, dict]:
        """Load NPC data."""
        return self._load_json("npcs.json")

    def get_mobs(self) -> dict[str, dict]:
        """Load mob data."""
        return self._load_json("mobs.json")

    def get_quests(self) -> dict[str, dict]:
        """Load quest data."""
        return self._load_json("quests.json")

    def get_leves(self) -> dict[str, dict]:
        """Load leve data."""
        return self._load_json("leves.json")

    def get_fates(self) -> dict[str, dict]:
        """Load FATE data."""
        return self._load_json("fates.json")

    def get_achievements(self) -> dict[str, dict]:
        """Load achievements data."""
        return self._load_json("achievements.json")

    def get_statuses(self) -> dict[str, dict]:
        """Load status effect data."""
        return self._load_json("statuses.json")

    def get_traits(self) -> dict[str, dict]:
        """Load trait data."""
        return self._load_json("traits.json")

    def get_foods(self) -> dict[str, dict]:
        """Load food buff data."""
        return self._load_json("foods.json")

    def get_equipment(self) -> dict[str, dict]:
        """Load equipment data."""
        return self._load_json("equipment.json")

    def get_item_stats(self) -> dict[str, dict]:
        """Load item stats."""
        return self._load_json("item-stats.json")

    def get_materias(self) -> dict[str, dict]:
        """Load materia data."""
        return self._load_json("materias.json")

    def get_ventures(self) -> dict[str, dict]:
        """Load retainer venture data."""
        return self._load_json("ventures.json")

    def get_submarine_parts(self) -> dict[str, dict]:
        """Load submarine parts data."""
        return self._load_json("submarine-parts.json")

    def get_submarine_voyages(self) -> dict[str, dict]:
        """Load submarine voyage data."""
        return self._load_json("submarine-voyages.json")

    def get_airship_parts(self) -> dict[str, dict]:
        """Load airship parts data."""
        return self._load_json("airship-parts.json")

    def get_airship_voyages(self) -> dict[str, dict]:
        """Load airship voyage data."""
        return self._load_json("airship-voyages.json")

    def get_extracts(self) -> dict:
        """Load item extracts (comprehensive item source data)."""
        if "extracts" in self._cache:
            return self._cache["extracts"]

        if not EXTRACTS_FILE.exists():
            raise FileNotFoundError(f"Extracts file not found: {EXTRACTS_FILE}")

        with open(EXTRACTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            self._cache["extracts"] = data
            return data

    def get_item_extract(self, item_id: int | str) -> dict | None:
        """Get comprehensive source data for a single item."""
        extracts = self.get_extracts()
        return extracts.get(str(item_id))


# Global data loader instance
_loader: DataLoader | None = None


def get_loader() -> DataLoader:
    """Get the global data loader instance."""
    global _loader
    if _loader is None:
        _loader = DataLoader()
    return _loader
