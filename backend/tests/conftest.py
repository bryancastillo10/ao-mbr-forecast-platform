from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_extraction_storage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AO_MBR_EXTRACTION_ROOT", str(tmp_path / "extractions"))
    monkeypatch.delenv("AO_MBR_EXTRACTION_MAPPINGS_FILE", raising=False)
