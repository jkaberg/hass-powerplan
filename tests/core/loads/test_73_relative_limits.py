"""D4 §9 73 - limits as distances from the household's setpoint (§5.17, D-0879, issue #42).

The cabin's thermostat goes from 23 to 12 °C on Away; fixed limits stayed at 21 and 27
and steered it back. The limits are now worked out from the setpoint, on the tick it moves.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest

from custom_components.powerplan.core.engine import Knobs
from custom_components.powerplan.core.loads.limits import RESOLVED, limits_of, with_limits
from custom_components.powerplan.core.loads.questionnaire import QCtx
from custom_components.powerplan.core.loads.targets import PresenceMode, profile_from_params
from custom_components.powerplan.core.loads.types import base as device_types
from custom_components.powerplan.core.strategies.heat_capacitor import pause_floor_c
from tests.core.engine.conftest import engine_for as engine_of
from tests.core.loads.conftest import load_from


def _params(type_key: str, **answers: Any) -> dict[str, Any]:
    device_type, ctx = device_types.get(type_key), QCtx()
    return dict(device_type.derive(device_type.questionnaire.validate(answers, ctx), ctx).params)


@pytest.mark.parametrize(
    ("setpoint", "floor_c", "max_c"), [(25.0, 23.0, 27.0), (20.0, 18.0, 22.0), (12.0, 10.0, 14.0)]
)
def test_73_two_and_two_follow_the_setpoint(setpoint: float, floor_c: float, max_c: float) -> None:
    """The issue's own table."""
    limits = limits_of(setpoint, 2.0, 2.0)
    assert (limits.floor_c, limits.bank_c) == (floor_c, max_c)


def test_73_frost_and_the_covering_stay_absolute() -> None:
    """Never under 5 °C, never over the covering; a setpoint over it counts as the covering's."""
    assert limits_of(6.0, 3.0, 2.0).floor_c == 5.0
    assert limits_of(3.0, 3.0, 2.0).floor_c == 5.0
    over = limits_of(30.0, 2.0, 2.0, cover_max_c=27.0)
    assert (over.floor_c, over.bank_c) == (25.0, 27.0)


def test_73_cooling_turns_the_sides_and_the_band_caps_only_the_bank() -> None:
    """The side never passed is the warm one, whatever the band; the bank stays inside it."""
    heat = limits_of(21.0, 4.0, 3.0, band_k=1.0)
    cool = limits_of(24.0, 3.0, 4.0, band_k=1.0, cooling=True)
    assert (heat.floor_c, heat.bank_c) == (17.0, 22.0)
    assert (cool.floor_c, cool.bank_c) == (28.0, 23.0)


@pytest.mark.parametrize("type_key", ["floor_heating", "radiator", "heat_pump"])
def test_73_every_resolved_number_follows_the_comfort_target(type_key: str) -> None:
    """Shed, vacation, energy-saving and the thermostat's own minimum come along to Away."""
    params = _params(type_key, comfort_c=23.0)
    away = with_limits({**params, "comfort_c": 12.0})
    for key in (RESOLVED & params.keys()) - {"cover_max_c"}:
        assert away[key] == pytest.approx(params[key] - 11.0), key
    assert with_limits(away) == away
    assert with_limits({**away, "comfort_c": 23.0}) == params


def test_73_the_tiled_bathroom_and_the_radiators_own_cap() -> None:
    """30 °C is the bathroom tile's; a panel heater is asked for at most 2 K."""
    tile = _params("floor_heating", room="bathroom", covering="tile", comfort_c=29.0, warmer_k=5.0)
    assert tile["max_c"] == 30.0
    question = device_types.get("radiator").questionnaire.get("warmer_k")
    assert question.max == 2.0


def test_73_a_water_heater_keeps_its_fixed_limits() -> None:
    """No distances, nothing resolved."""
    params = _params("water_heater")
    assert "colder_k" not in params
    assert with_limits({**params, "comfort_c": 12.0}) == {**params, "comfort_c": 12.0}


@pytest.mark.inv("INV-55")
@pytest.mark.parametrize("presence", list(PresenceMode))
def test_73_presence_and_the_night_move_the_target_and_never_the_limits(
    presence: PresenceMode,
) -> None:
    """The limits hang on the configured setpoint, not on what the hour or an empty house makes of it."""
    params = _params("floor_heating", comfort_c=22.0, follow_presence=True, night_setback=True)
    profile = profile_from_params(params)
    assert profile is not None
    for hour in (3, 12, 23):
        target = profile.target(datetime(2026, 1, 13, hour, tzinfo=UTC), presence)
        assert profile.floor <= target <= 22.0
    assert profile.floor == params["floor_c"]


def test_73_the_kind_the_store_and_the_gate_on_the_tick_the_setpoint_moves() -> None:
    """The old minimum is gone from every part of the load, so it is never written back."""
    load = load_from("floor_heating", {"room": "living", "comfort_c": 23.0, "colder_k": 2.0})
    load = replace(load, gate=replace(load.gate, min_interval_s=1234.0))
    engine = engine_of((load,))
    engine._apply_load_knobs(Knobs(load_params={load.load_id: {"comfort_c": 12.0}}))

    (moved,) = engine.loads
    assert (moved.kind.cfg.device_min, moved.kind.cfg.device_max) == (10.0, 14.0)
    assert moved.store.max_level() == 14.0
    assert (moved.config.target.floor, moved.config.target.ceiling) == (10.0, 14.0)
    assert pause_floor_c(moved.config) <= 12.0
    assert moved.gate.min_interval_s == 1234.0, "the profile's stricter gate survives the rebuild"
