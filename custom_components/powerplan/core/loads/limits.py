"""Comfort limits as distances from the household's setpoint (D4 §5.17, D-0879).

A floor loop, a panel heater and a heat pump store how far the room may fall
under the comfort target and rise over it, `colder_k` and `warmer_k`. The
temperatures the kind, the store, the target profile and the thermostat's own
limits read are worked out here, from the comfort target as it stands, wherever
that target can move. Presence, the night and a schedule move the target inside
these limits and never the limits (INV-55).

Both words are the room's: with cooling, `warmer_k` is the side the room never
passes and `colder_k` the side it banks towards.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "COLDER_MAX_K",
    "COLDER_MIN_K",
    "DISTANCES",
    "FROST_C",
    "MOVES_LIMITS",
    "RESOLVED",
    "WARMER_MAX_K",
    "Limits",
    "in_range",
    "limits_of",
    "resolved_in",
    "with_limits",
]

#: No limit goes under it, whatever the setpoint: pipes freeze (D4 §5.17).
FROST_C: Final = 5.0

#: The household's own two answers.
DISTANCES: Final = ("colder_k", "warmer_k")
#: The parameters whose change moves the limits.
MOVES_LIMITS: Final = frozenset({"comfort_c", *DISTANCES})
#: What `with_limits` writes: never asked, never edited, never re-derived on their own.
RESOLVED: Final = frozenset(
    {
        "floor_c",
        "max_c",
        "shed_setpoint_c",
        "vacation_c",
        "eco_setpoint_c",
        "floor_min_limit_c",
        "cover_max_c",
    }
)

#: Ranges, K. A thermostat's own swing eats a distance under one kelvin.
COLDER_MIN_K: Final = 1.0
COLDER_MAX_K: Final = 20.0
WARMER_MAX_K: Final = 10.0


@dataclass(frozen=True, slots=True)
class Limits:
    """The two temperatures: the one never crossed, and the one banking stops at."""

    floor_c: float
    bank_c: float


def limits_of(
    comfort_c: float,
    colder_k: float,
    warmer_k: float,
    *,
    cover_max_c: float | None = None,
    band_k: float | None = None,
    cooling: bool = False,
) -> Limits:
    """Return the limits around `comfort_c`.

    A setpoint over what the covering allows counts as the covering's maximum, so
    both limits stay under it. A heat pump banks inside its band only (INV-29).
    """
    base = max(FROST_C, comfort_c if cover_max_c is None else min(comfort_c, cover_max_c))
    bank_k = colder_k if cooling else warmer_k
    if band_k is not None:
        bank_k = min(bank_k, band_k)
    if cooling:
        return Limits(round(base + warmer_k, 2), round(max(FROST_C, base - bank_k), 2))
    top = base + bank_k
    if cover_max_c is not None:
        top = min(top, cover_max_c)
    return Limits(round(max(FROST_C, base - colder_k), 2), round(top, 2))


def in_range(colder_k: float, warmer_k: float) -> tuple[float, float]:
    """Return the two distances inside the ranges their entities take."""
    return min(COLDER_MAX_K, max(COLDER_MIN_K, colder_k)), min(WARMER_MAX_K, max(0.0, warmer_k))


def resolved_in(params: Mapping[str, Any]) -> frozenset[str]:
    """Return the parameters `with_limits` owns in `params`: none where the limits are fixed."""
    return RESOLVED if params.get("colder_k") is not None else frozenset()


def with_limits(params: Mapping[str, Any]) -> dict[str, Any]:
    """Return `params` with every resolved limit as `comfort_c` has it now.

    A load without the distances (a water heater) keeps its fixed limits. Only a
    resolved parameter the type has is written.
    """
    out = dict(params)
    comfort = out.get("comfort_c")
    if comfort is None or any(out.get(key) is None for key in DISTANCES):
        return out
    comfort_c = float(comfort)
    cooling = out.get("direction") == "cool"
    limits = limits_of(
        comfort_c,
        float(out["colder_k"]),
        float(out["warmer_k"]),
        cover_max_c=None if out.get("cover_max_c") is None else float(out["cover_max_c"]),
        band_k=None if out.get("band_k") is None else float(out["band_k"]),
        cooling=cooling,
    )
    resolved = {
        "floor_c": limits.floor_c,
        "max_c": limits.bank_c,
        "shed_setpoint_c": limits.floor_c,
        "floor_min_limit_c": limits.floor_c,
        "vacation_c": limits.floor_c + (-1.0 if cooling else 1.0),
        "eco_setpoint_c": round(
            max(limits.floor_c, min(comfort_c, limits.bank_c) - float(out.get("eco_k", 0.0))), 2
        ),
    }
    out.update({key: value for key, value in resolved.items() if key in out})
    return out
