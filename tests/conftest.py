import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from crispn.data.loader import load_synthetic      # noqa: E402
from crispn.data.synthetic import SyntheticSpec    # noqa: E402


@pytest.fixture(scope="session")
def small():
    """A small synthetic survey - big enough for real contrasts, fast enough for CI."""
    return load_synthetic(SyntheticSpec(n_fields=6000, seed=11))


@pytest.fixture(scope="session")
def medium():
    return load_synthetic(SyntheticSpec(n_fields=14000, seed=12))
