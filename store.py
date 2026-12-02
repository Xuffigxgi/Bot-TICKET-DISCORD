"""Tiny JSON store for language preferences (server + user)."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
PREFS_FILE = DATA_DIR / "preferences.json"

DEFAULT_DATA = {"guilds": {}, "users": {}}


class Prefs:
    def __init__(self, path: Path = PREFS_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = json.loads(json.dumps(DEFAULT_DATA))
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                for key in ("guilds", "users"):
                    self.data[key].update(loaded.get(key, {}))
            except (json.JSONDecodeError, OSError):
                pass

    def _save(self) -> None:
        self.path.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def guild_lang(self, guild_id: int) -> str | None:
        return self.data["guilds"].get(str(guild_id))

    def set_guild_lang(self, guild_id: int, lang: str) -> None:
        self.data["guilds"][str(guild_id)] = lang
        self._save()

    def user_lang(self, user_id: int) -> str | None:
        return self.data["users"].get(str(user_id))

    def set_user_lang(self, user_id: int, lang: str) -> None:
        self.data["users"][str(user_id)] = lang
        self._save()
