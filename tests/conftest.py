"""Fixtures partagées."""

from pathlib import Path

import pytest

from tests.donnees_synthetiques import creer_jeu


@pytest.fixture
def jeu(tmp_path: Path) -> tuple[Path, Path]:
    return creer_jeu(tmp_path)
