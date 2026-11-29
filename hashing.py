import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

REGISTRY_PATH = Path("index_registry.json")


def file_hash(path):
    """Generate SHA-256 hash for a file."""
    sha256 = hashlib.sha256()

    with open(path, "rb") as file:
        for block in iter(lambda: file.read(4096), b""):
            sha256.update(block)

    return sha256.hexdigest()


def load_registry():
    """Load existing index registry."""
    if REGISTRY_PATH.exists():
        with open(REGISTRY_PATH, "r", encoding="utf-8") as file:
            return json.load(file)

    return {}


def save_registry(registry):
    """Save registry into JSON."""
    with open(REGISTRY_PATH, "w", encoding="utf-8") as file:
        json.dump(registry, file, indent=4)


def needs_reindex(path):
    """Return True for new or modified files."""
    path = Path(path)
    registry = load_registry()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    old_record = registry.get(path.name)

    if old_record is None:
        return True

    return old_record["hash"] != file_hash(path)


def update_registry(path, pages, chunk_count):
    """Update file metadata after successful indexing."""
    path = Path(path)
    registry = load_registry()
    now = datetime.now(timezone.utc).isoformat()

    old_record = registry.get(path.name, {})

    registry[path.name] = {
        "hash": file_hash(path),
        "file_name": path.name,
        "pages": pages,
        "created_date": old_record.get("created_date", now),
        "last_synced_at": now,
        "chunks": chunk_count
    }

    save_registry(registry)
