"""Input validation for flock/cycle records; raw observations should be append-only."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math


@dataclass(frozen=True)
class FlockSnapshot:
    farm_id: str
    house_id: str
    flock_id: str
    cycle_id: str
    strain_product_id: str
    sex_basis: str
    placement_date: date
    observation_date: date
    birds_open: int
    placements: int
    mortality: int
    culls: int
    transfers_out: int
    transfers_in: int
    birds_close: int
    feed_delivered_kg: float | None = None
    feed_returned_kg: float | None = None
    feed_residual_kg: float | None = None
    measured_waste_kg: float | None = None
    sample_weights_g: tuple[float, ...] = ()


def validate_flock_snapshot(s: FlockSnapshot) -> tuple[str, ...]:
    errors = []
    for key in ("farm_id", "house_id", "flock_id", "cycle_id", "strain_product_id", "sex_basis"):
        if not isinstance(getattr(s, key), str) or not getattr(s, key).strip():
            errors.append(f"missing/invalid {key}")
    if not isinstance(s.placement_date, date) or not isinstance(s.observation_date, date):
        errors.append("placement_date and observation_date must be date objects")
    elif s.observation_date < s.placement_date:
        errors.append("observation date precedes placement")

    counts = [
        s.birds_open, s.placements, s.mortality, s.culls,
        s.transfers_out, s.transfers_in, s.birds_close,
    ]
    if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in counts):
        errors.append("bird counts must be non-negative integers (booleans are not counts)")
    else:
        expected = s.birds_open + s.placements - s.mortality - s.culls - s.transfers_out + s.transfers_in
        if expected != s.birds_close:
            errors.append(f"bird reconciliation mismatch: expected {expected}, got {s.birds_close}")

    feed_fields = ("feed_delivered_kg", "feed_returned_kg", "feed_residual_kg", "measured_waste_kg")
    for key in feed_fields:
        value = getattr(s, key)
        if value is not None and (
            isinstance(value, bool) or not math.isfinite(value) or value < 0
        ):
            errors.append(f"{key} must be finite and >=0")
    if s.feed_delivered_kg is not None:
        for key in ("feed_returned_kg", "feed_residual_kg", "measured_waste_kg"):
            value = getattr(s, key)
            if value is not None and value > s.feed_delivered_kg:
                errors.append(f"{key} cannot exceed feed_delivered_kg")
    if s.sample_weights_g is not None and any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0 for x in s.sample_weights_g):
        errors.append("individual weights must be finite and >0")
    return tuple(errors)
