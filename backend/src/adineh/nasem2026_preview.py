from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any


ENGINE_VERSION = "1.1"
PREVIEW_STATUS = "DRAFT_SOURCE_PREVIEW"
PREVIEW_NOTICE = (
    "This is a source-specific research extract. It is not a commercial feeding target, "
    "is not used by the optimizer, and requires source/profile/licensing review."
)


def _default_data_dir() -> Path:
    backend_root = Path(__file__).resolve().parents[2]
    return backend_root / "vendor" / "engine-v1.1-review" / "data" / "nasem2026"


def _engine(data_dir: str | Path | None = None):
    try:
        from adineh_engine_v1_1.requirements import NASEM2026Requirements
    except ImportError as exc:
        raise RuntimeError("Versioned v1.1 research engine is not installed in this runtime") from exc
    selected_data_dir = Path(data_dir) if data_dir is not None else _default_data_dir()
    try:
        return NASEM2026Requirements(selected_data_dir)
    except OSError as exc:
        raise RuntimeError("NASEM 2026 research extracts are unavailable in this runtime") from exc


def _envelope(table: str, record: Any) -> dict[str, Any]:
    source_record = asdict(record) if is_dataclass(record) else record
    return {
        "status": PREVIEW_STATUS,
        "preview_only": True,
        "operational_use_allowed": False,
        "approval_status": "draft",
        "license_status": "unknown",
        "engine_version": ENGINE_VERSION,
        "table": table,
        "source_record": source_record,
        "notice": PREVIEW_NOTICE,
    }


def preview_table14_1(age_day: int, sex: str, *, data_dir: str | Path | None = None) -> dict[str, Any]:
    return _envelope("NASEM 2026 Table 14-1", _engine(data_dir).cobb500_daily(age_day, sex))


def preview_table14_2(amino_acid: str, *, data_dir: str | Path | None = None) -> dict[str, Any]:
    return _envelope("NASEM 2026 Table 14-2", _engine(data_dir).sid_aa_ratio(amino_acid))


def preview_table14_3(
    amino_acid: str,
    body_weight_g: float,
    sex: str = "male",
    *,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    return _envelope(
        "NASEM 2026 Table 14-3",
        _engine(data_dir).sid_aa_by_bw(amino_acid, body_weight_g, sex),
    )


def preview_table14_5(
    nutrient: str,
    body_weight_g: int,
    *,
    data_dir: str | Path | None = None,
) -> dict[str, Any]:
    return _envelope(
        "NASEM 2026 Table 14-5",
        _engine(data_dir).vitamin_mineral_per_kg_feed(nutrient, body_weight_g, allow_guidance=False),
    )
