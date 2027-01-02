"""D4 §9 74 - config entry minor version 10: fixed limits become distances (D-0879, #42)."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    mock_restore_cache_with_extra_data,
)

from custom_components.powerplan import async_migrate_entry
from custom_components.powerplan.const import DOMAIN, SUBENTRY_LOAD
from custom_components.powerplan.entity import unique_id
from custom_components.powerplan.storage import (
    ENTRY_MINOR,
    ENTRY_MINOR_RELATIVE_LIMITS,
    migrate_comfort_limits,
)


def _floor(**params: Any) -> dict[str, Any]:
    return {
        "type": "floor_heating",
        "answers": {"room": "living", "covering": "wood", "min_c": None, "max_c": None},
        "params": {
            "room": "living",
            "covering": "wood",
            "comfort_c": 23.0,
            "floor_c": 21.0,
            "max_c": 27.0,
            "shed_setpoint_c": 21.0,
            "floor_min_limit_c": 21.0,
            "eco_setpoint_c": 20.0,
            **params,
        },
        "manual_overrides": ["comfort_c", "floor_c"],
        "derivation_version": 6,
    }


def _pump(**params: Any) -> dict[str, Any]:
    base = {"comfort_c": 21.0, "floor_c": 17.0, "max_c": 22.0, "band_k": 1.0, "vacation_c": 18.0}
    return {"type": "heat_pump", "params": {**base, "direction": "heat", **params}}


def _migrated(data: dict[str, Any], live: dict[str, float] | None = None) -> dict[str, Any]:
    out = migrate_comfort_limits(data, live)
    assert out is not None
    return out


def test_74_the_limits_now_become_the_distances_they_have() -> None:
    """21/27 round 23 is 2 under and 4 over: nothing moves until the setpoint does."""
    out = _migrated(_floor())
    params = out["params"]
    assert (params["colder_k"], params["warmer_k"], params["cover_max_c"]) == (2.0, 4.0, 27.0)
    assert (params["floor_c"], params["max_c"]) == (21.0, 27.0)
    assert out["manual_overrides"] == ["colder_k", "comfort_c"]
    assert not {"min_c", "max_c"} & out["answers"].keys()


def test_74_a_thermostat_on_away_says_nothing_about_its_limits() -> None:
    """12 °C is outside 21–27: the living room's 3 K and the default 2 K."""
    params = _migrated(_floor(comfort_c=12.0))["params"]
    assert (params["colder_k"], params["warmer_k"]) == (3.0, 2.0)
    assert (params["floor_c"], params["max_c"], params["eco_setpoint_c"]) == (9.0, 14.0, 10.0)


def test_74_what_was_a_distance_stays_one() -> None:
    """A pump whose dial moved from 21 to 18 keeps 4 K and its band, unless a number said otherwise."""
    params = _migrated(_pump(comfort_c=18.0))["params"]
    assert (params["colder_k"], params["warmer_k"], params["floor_c"]) == (4.0, 1.0, 14.0)
    params = _migrated(_pump(), {"floor_c": 19.5})["params"]
    assert (params["colder_k"], params["floor_c"]) == (1.5, 19.5)
    cool = _migrated(_pump(comfort_c=24.0, floor_c=28.0, max_c=23.0, direction="cool"))["params"]
    assert (cool["colder_k"], cool["warmer_k"], cool["floor_c"]) == (1.0, 4.0, 28.0)


def test_74_a_panel_heater_keeps_its_two_kelvin_cap() -> None:
    """Its minimum was the household's temperature, its maximum always comfort + 2."""
    data = {
        "type": "radiator",
        "params": {"room": "bedroom", "comfort_c": 20.0, "floor_c": 18.0, "max_c": 21.0},
    }
    params = _migrated(data)["params"]
    assert (params["colder_k"], params["warmer_k"]) == (2.0, 2.0)
    assert _migrated(data, {"max_c": 25.0})["params"]["warmer_k"] == 2.0


def test_74_an_energy_saving_edit_keeps_its_distance_and_a_second_run_does_nothing() -> None:
    """An edited eco setpoint of 21.5 is 1.5 under; tanks and migrated loads are left."""
    data = _floor(eco_setpoint_c=21.5)
    data["manual_overrides"] = ["eco_setpoint_c"]
    out = _migrated(data)
    assert out["params"]["eco_k"] == 1.5
    assert out["manual_overrides"] == ["eco_k"]
    assert migrate_comfort_limits(out) is None
    assert migrate_comfort_limits({"type": "water_heater", "params": {"comfort_c": 65.0}}) is None


@pytest.mark.parametrize("disabled", [False, True])
async def test_74_the_numbers_own_values_count_and_the_two_entities_go(
    hass: HomeAssistant, disabled: bool
) -> None:
    """The value of `temp_min` lived in the restore state only; a disabled one's never applied."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={},
        version=1,
        minor_version=ENTRY_MINOR_RELATIVE_LIMITS - 1,
        subentries_data=[
            ConfigSubentryData(
                data=_floor(), subentry_type=SUBENTRY_LOAD, title="Floor", unique_id=None
            )
        ],
    )
    entry.add_to_hass(hass)
    (sub,) = entry.subentries.values()
    registry = er.async_get(hass)
    ids = {
        key: registry.async_get_or_create(
            "number",
            DOMAIN,
            unique_id(entry.entry_id, key, sub.subentry_id),
            config_entry=entry,
            config_subentry_id=sub.subentry_id,
            disabled_by=er.RegistryEntryDisabler.USER if disabled else None,
        ).entity_id
        for key in ("temp_min", "temp_max")
    }
    mock_restore_cache_with_extra_data(
        hass, [(State(ids["temp_min"], "18.0"), {"native_value": 18.0})]
    )

    assert await async_migrate_entry(hass, entry)

    assert entry.minor_version == ENTRY_MINOR
    (sub,) = entry.subentries.values()
    assert sub.data["params"]["colder_k"] == (2.0 if disabled else 5.0)
    assert not any(registry.async_get(entity_id) for entity_id in ids.values())
