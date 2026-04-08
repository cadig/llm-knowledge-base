"""Manifest tracking for compiled files."""

import json
import hashlib
from datetime import datetime
from pathlib import Path
from src.config import config


def compute_file_hash(filepath: Path) -> str:
    """Compute hash of file content (for comparison)."""
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Manifest:
    """Tracks which raw files have been compiled and their content hashes."""

    def __init__(self):
        """Initialize manifest."""
        self.filepath = config.WIKI_DIR / "_manifest.json"
        self.data = {"files": {}, "last_full_compile": None}
        self.load()

    def load(self) -> None:
        """Load _manifest.json from wiki dir. Create empty manifest if missing."""
        if self.filepath.exists():
            try:
                with open(self.filepath, "r") as f:
                    self.data = json.load(f)
            except Exception:
                self.data = {"files": {}, "last_full_compile": None}
        else:
            self.data = {"files": {}, "last_full_compile": None}

    def save(self) -> None:
        """Write _manifest.json to wiki dir."""
        config.WIKI_DIR.mkdir(parents=True, exist_ok=True)
        with open(self.filepath, "w") as f:
            json.dump(self.data, f, indent=2)

    def get_changed_files(self) -> list[str]:
        """Compare current raw/ file hashes against manifest. Return paths of new/changed files."""
        changed = []

        # Walk all raw files
        if config.RAW_DIR.exists():
            for filepath in config.RAW_DIR.rglob("*.md"):
                # Skip images directory
                if "images" in filepath.parts:
                    continue

                rel_path = str(filepath.relative_to(config.KB_ROOT))

                # Compute current hash
                current_hash = compute_file_hash(filepath)

                # Check if in manifest and has same hash
                if rel_path not in self.data["files"]:
                    changed.append(rel_path)
                elif self.data["files"][rel_path].get("hash") != current_hash:
                    changed.append(rel_path)

        return changed

    def get_deleted_files(self) -> list[str]:
        """Return paths in manifest that no longer exist in raw/."""
        deleted = []
        for filepath in self.data["files"].keys():
            full_path = config.KB_ROOT / filepath
            if not full_path.exists():
                deleted.append(filepath)
        return deleted

    def mark_compiled(
        self, filepath: str, content_hash: str, wiki_articles: list[str]
    ) -> None:
        """Record that a raw file has been compiled, and which wiki articles it contributed to."""
        self.data["files"][filepath] = {
            "hash": content_hash,
            "compiled_at": datetime.now().isoformat(),
            "wiki_articles": wiki_articles,
        }

    def set_last_full_compile(self) -> None:
        """Record timestamp of last full compilation."""
        self.data["last_full_compile"] = datetime.now().isoformat()
