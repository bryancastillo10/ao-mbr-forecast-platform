"""Load administrator-controlled mapping revisions without source credentials."""

from pathlib import Path

from pydantic import TypeAdapter

from src.features.extractions.models import MappingProfile

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]


def repository_path(path: Path) -> Path:
    return path if path.is_absolute() else REPOSITORY_ROOT / path


def load_mappings(path: Path | None) -> tuple[MappingProfile, ...]:
    if path is None:
        return ()
    try:
        raw = repository_path(path).read_bytes()
        if len(raw) > 1_000_000:
            raise ValueError
        mappings = TypeAdapter(tuple[MappingProfile, ...]).validate_json(raw)
        keys = [(m.mapping_id, m.revision) for m in mappings]
        if len(keys) != len(set(keys)):
            raise ValueError
        return mappings
    except OSError, ValueError:
        raise ValueError("Invalid extraction mapping configuration") from None
