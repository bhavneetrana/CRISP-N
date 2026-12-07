"""Dataset loading with explicit provenance.

CRISP-N can run on two sources:

1. ``real``       - the CIMMYT rice NUE survey (place the CSV in ``data/raw/``).
2. ``synthetic``  - the calibrated semi-synthetic benchmark, which is the only
                    source that provides ground-truth effects.

The loader never silently substitutes one for the other: ``LoadResult.source``
records which was used, and every downstream report carries that label.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ..config import CIMMYT_CANDIDATES, DATA_RAW
from . import schema as sch
from .synthetic import SyntheticSpec, generate

log = logging.getLogger(__name__)


@dataclass
class LoadResult:
    frame: pd.DataFrame
    source: str                       # "real" | "synthetic"
    path: Path | None = None
    mapping: dict[str, str] = field(default_factory=dict)
    dropped_columns: list[str] = field(default_factory=list)
    has_oracle: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def confounders(self) -> list[str]:
        return sch.confounders(set(self.frame.columns))

    @property
    def effect_modifiers(self) -> list[str]:
        return sch.effect_modifiers(set(self.frame.columns))

    def describe(self) -> str:
        lines = [
            f"source        : {self.source}",
            f"path          : {self.path or '-'}",
            f"rows x cols   : {self.frame.shape[0]:,}"
            f" x {self.frame.shape[1]}",
            f"regions       : {self.frame[sch.REGION].nunique()}",
            f"confounders   : {len(self.confounders)}",
            f"effect mods   : {len(self.effect_modifiers)}",
            f"ground truth  : {'yes' if self.has_oracle else 'no'}",
        ]
        lines += [f"note          : {n}" for n in self.notes]
        return "\n".join(lines)


def find_raw_file(directory: Path = DATA_RAW) -> Path | None:
    directory = Path(directory)
    if not directory.exists():
        return None
    for name in CIMMYT_CANDIDATES:
        p = directory / name
        if p.exists():
            return p
    csvs = sorted(directory.glob("*.csv"))
    return csvs[0] if csvs else None


def _coerce(df: pd.DataFrame, notes: list[str]) -> pd.DataFrame:
    """Unit fixes and type coercion on canonical columns."""
    if sch.OUTCOME in df:
        y = pd.to_numeric(df[sch.OUTCOME], errors="coerce")
        # Heuristic: a median above 100 means the column is kg/ha, not t/ha.
        if y.median(skipna=True) and y.median(skipna=True) > 100:
            y = y / 1000.0
            notes.append("yield converted from kg/ha to t/ha")
        df[sch.OUTCOME] = y

    if "transplanting_doy" in df:
        col = df["transplanting_doy"]
        if not pd.api.types.is_numeric_dtype(col):
            parsed = pd.to_datetime(col, errors="coerce", dayfirst=True)
            df["transplanting_doy"] = parsed.dt.dayofyear
            notes.append("transplanting date parsed to day-of-year")

    for var in sch.SCHEMA:
        if var.name in df and var.kind == "numeric" and var.name != sch.OUTCOME:
            df[var.name] = pd.to_numeric(df[var.name], errors="coerce")
        elif var.name in df and var.kind == "categorical":
            df[var.name] = df[var.name].astype("string").str.strip()
    return df


def _basic_filters(df: pd.DataFrame, notes: list[str]) -> pd.DataFrame:
    before = len(df)
    df = df.dropna(subset=[sch.OUTCOME, sch.TREATMENT, sch.REGION])
    df = df[(df[sch.OUTCOME] > 0.2) & (df[sch.OUTCOME] < 16.0)]
    df = df[(df[sch.TREATMENT] > 0) & (df[sch.TREATMENT] < 500)]
    if before != len(df):
        notes.append(f"dropped {before - len(df):,} rows failing "
                     "range/missingness filters")
    return df.reset_index(drop=True)


def load_real(path: Path) -> LoadResult:
    raw = pd.read_csv(path, low_memory=False)
    mapping, missing = sch.resolve_columns(raw.columns)
    if missing:
        raise ValueError(
            f"{path.name} is missing required variables {missing}. "
            f"Resolved so far: {sorted(mapping)}. "
            "Add the alias to src/crispn/data/schema.py and rerun."
        )
    inverse = {v: k for k, v in mapping.items()}
    df = raw[list(mapping.values())].rename(columns=inverse).copy()
    notes: list[str] = []
    df = _coerce(df, notes)
    df = _basic_filters(df, notes)
    dropped = [c for c in raw.columns if c not in mapping.values()]
    return LoadResult(df, "real", path, mapping, dropped, False, notes)


def load_synthetic(spec: SyntheticSpec | None = None) -> LoadResult:
    spec = spec or SyntheticSpec()
    df = generate(spec)
    return LoadResult(
        df, "synthetic", None, {}, [], True,
        [f"semi-synthetic benchmark, seed={spec.seed}, "
         f"Mitscherlich response with ground-truth effects"],
    )


def load(prefer: str = "auto", directory: Path = DATA_RAW,
         spec: SyntheticSpec | None = None) -> LoadResult:
    """prefer: 'auto' (real if present) | 'real' | 'synthetic'."""
    if prefer == "synthetic":
        return load_synthetic(spec)
    path = find_raw_file(directory)
    if prefer == "real":
        if path is None:
            raise FileNotFoundError(
                f"No CSV in {directory}. See data/README.md for how to obtain "
                "the CIMMYT rice NUE survey."
            )
        return load_real(path)
    if path is not None:
        try:
            return load_real(path)
        except Exception as exc:          # noqa: BLE001 - fall back, but loudly
            log.warning("Falling back to synthetic data: %s", exc)
            res = load_synthetic(spec)
            res.notes.append(f"real load failed: {exc}")
            return res
    return load_synthetic(spec)
