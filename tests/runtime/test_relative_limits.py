"""D4 §9 73 - the cabin's Away, through the runtime: the limits move with the dial (D-0879, #42)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from custom_components.powerplan.core.loads.limits import with_limits
from custom_components.powerplan.core.loads.targets import profile_from_params
from custom_components.powerplan.runtime import Runtime, build_site
from tests.core.loads.conftest import FLOOR_PARAMS, floor_load
from tests.runtime.conftest import FakeFloor, FakeMeter, advance, site_entry
from tests.runtime.test_writes_on_record import LOAD_ID, meter

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.core import HomeAssistant

__all__ = ["meter"]


async def _start(hass: HomeAssistant, floor: FakeFloor, target_kw: float) -> Runtime:
    """Start a site with the bathroom loop at 24 °C, 2 K either way."""
    entry = site_entry(hass, target_kw=target_kw)
    build = build_site(hass, entry)
    params = with_limits({**FLOOR_PARAMS, "comfort_c": 24.0, "colder_k": 2.0, "warmer_k": 2.0})
    build.loads = (
        floor_load(strategy="always", params=params, target=profile_from_params(params)),
    )
    build.devices = {LOAD_ID: floor}
    runtime = Runtime(hass, entry, build)
    entry.runtime_data = runtime
    await runtime.start()
    await hass.async_block_till_done()
    return runtime


@pytest.mark.inv("INV-27")
@pytest.mark.parametrize("target_kw", [20.0, 0.5])
async def test_73_away_is_followed_and_the_old_minimum_is_never_written_back(
    hass: HomeAssistant, meter: FakeMeter, freezer: FrozenDateTimeFactory, target_kw: float
) -> None:
    """24 → 12 °C: every write after it is inside 10–14 °C, with room in the hour and without."""
    floor = FakeFloor(hass, setpoint_c=24.0)
    floor.register()
    runtime = await _start(hass, floor, target_kw)
    await runtime.run_tick("test")
    await hass.async_block_till_done()
    before = len(floor.seen)

    floor.turn_dial(12.0, user_id="heating-mode")
    await runtime.run_tick("test")
    await hass.async_block_till_done()

    assert runtime.load_params[LOAD_ID]["comfort_c"] == 12.0
    assert runtime.engine is not None
    (load,) = runtime.engine.loads
    assert load.config.target is not None
    assert (load.config.target.floor, load.config.target.ceiling) == (10.0, 14.0)
    for _ in range(4):
        await advance(hass, freezer, 600.0)
        await runtime.run_tick("test")
        await hass.async_block_till_done()
    assert all(10.0 <= value <= 14.0 for _entity, value in floor.seen[before:]), floor.seen
    assert 10.0 <= floor.setpoint_c <= 14.0
