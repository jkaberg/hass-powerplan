"""The powerplan integration: one config entry per site (HLD §4, §5; D7 §5.5).

`entry.runtime_data` is the site's `Runtime` (D7 §4.3): the engine, its store,
its coordinator, its write gate and every subscription. Services are registered
once in `async_setup` and never per entry (PLAN §7 dec. 8); they arrive with D8
§5.7 in WP1.4.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

from homeassistant.components.http.server import StaticPathConfig
from homeassistant.core import Event, EventStateChangedData, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import restore_state
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from . import entity_refs
from .const import (
    BRAND_ICON_URL,
    CONF_TARIFF,
    DOMAIN,
    LOAD_BINDINGS,
    LOAD_PARAMS,
    LOAD_PROFILE,
    LOAD_TYPE,
    SUBENTRY_LOAD,
)
from .core.tariffs import household
from .dashboard import async_remove_dashboard, async_setup_dashboard
from .entity import async_ensure_site_subentry, async_prepare_site_device, unique_id
from .flow.load import (
    answered_entities,
    binding_from_data,
    binding_to_data,
    extra_bindings,
    sibling_probes,
)
from .runtime import Runtime, build_site
from .services import async_setup_services
from .storage import (
    ENTRY_MINOR_BATTERY_WEAR,
    ENTRY_MINOR_COAST_TAU,
    ENTRY_MINOR_ENTITY_REFS,
    ENTRY_MINOR_FOIL,
    ENTRY_MINOR_HEAT_PAIRS,
    ENTRY_MINOR_HOT_WATER,
    ENTRY_MINOR_PRICE,
    ENTRY_MINOR_RELATIVE_LIMITS,
    ENTRY_MINOR_SITE_SUBENTRY,
    migrate_battery_wear,
    migrate_coast_tau,
    migrate_comfort_limits,
    migrate_foil_floor,
    migrate_heat_strategy,
    migrate_hot_water,
    migrate_tariff,
    with_probes,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

_LOGGER = logging.getLogger(__name__)

# A site is only ever set up from a config entry; powerplan has no YAML surface.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type PowerplanConfigEntry = ConfigEntry[Runtime]

__all__ = [
    "PowerplanConfigEntry",
    "Runtime",
    "async_remove_entry",
    "async_setup",
    "async_setup_entry",
    "async_unload_entry",
]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration once, before any entry.

    Site-wide services (`powerplan.replan`, `powerplan.release`, …) are
    registered here and never per entry (HA rule `action-setup`,
    PLAN §7 dec. 8; D8 §5.7).
    """
    async_setup_services(hass)
    # The brand icon an appliance entity shows as its picture (D8 §5.16,
    # D-0418). `http` is an after-dependency: every frontend loads it, a bare
    # test harness may not.
    if hass.http is not None:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(BRAND_ICON_URL, str(Path(__file__).parent / "brand" / "icon.png"))]
        )
    await async_setup_dashboard(hass)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: PowerplanConfigEntry) -> bool:
    """Bring an older entry to the current schema, offline (D13 §10, INV-73).

    Minor version 2: the tariff becomes the copy by party (`tariff.price`), the
    preset's energy charge leaves the add-ons for it, and an old VAT or levy
    add-on becomes the state stage - dropped where the country module says the
    same, kept (and raised as `tariff_review`) where it differs. Nothing is
    fetched: the files it reads ship with the release.

    Minor version 3: every entity id the site and its subentries store becomes
    its entity-registry id, which a rename leaves alone (#13, D-0726). An entity
    the registry does not know stays an entity id.

    Minor version 4: every heating load gets the coast time constant its type
    derives today, written in once (D-0730, INV-66).

    Minor version 5: a heating load on `heat_capacitor` gets the `bank_k` its
    lever allows, and a radiator's unread `threshold_pct` becomes `min_saving`
    (D-0728, D-0729, D-0738). Every load keeps its strategy.

    Minor version 6: the home device and the site's entities move under the
    `site` subentry, so the integration page has no "devices that don't belong
    to a sub-entry" group (D-0739). Unique ids, entity ids and history stay.

    Minor version 7: a foil floor still on the mat table's rating gets the foil's,
    and one whose coast time constant no foil can hold gets the default back
    (D-0740).

    Minor version 8: a tank's top and bottom probes are found on its probe's own
    device; a standby answer still at the old 60 W default is cleared so the next
    setup measures it; `hot_water`'s reserve is written in. Every tank keeps its
    strategy (D-0741, D-0743).

    Minor version 9: a battery carries its wear cost (D-0769).

    Minor version 10: a floor's, a panel heater's and a heat pump's fixed limits
    become distances from the setpoint, and the two number entities that held the
    fixed ones leave the registry (D-0879).
    """
    if entry.version > 1:
        return False
    if entry.minor_version < ENTRY_MINOR_PRICE:
        data, review = await hass.async_add_executor_job(
            migrate_tariff, dict(entry.data), dt_util.now().date()
        )
        hass.config_entries.async_update_entry(entry, data=data, minor_version=ENTRY_MINOR_PRICE)
        _LOGGER.info(
            "%s: tariff migrated to the copy by party%s",
            entry.title,
            f"; kept for review: {', '.join(review)}" if review else "",
        )
    if entry.minor_version < ENTRY_MINOR_ENTITY_REFS:
        for subentry in entry.subentries.values():
            hass.config_entries.async_update_subentry(
                entry, subentry, data=entity_refs.stored(hass, subentry.data)
            )
        hass.config_entries.async_update_entry(
            entry,
            data=entity_refs.stored(hass, entry.data),
            minor_version=ENTRY_MINOR_ENTITY_REFS,
        )
        _LOGGER.info("%s: entity ids stored as registry ids", entry.title)
    _run_subentry_migrations(hass, entry, _BEFORE_SITE)
    if entry.minor_version < ENTRY_MINOR_SITE_SUBENTRY:
        await async_ensure_site_subentry(hass, entry)
        hass.config_entries.async_update_entry(entry, minor_version=ENTRY_MINOR_SITE_SUBENTRY)
        _LOGGER.info("%s: the home device moved under its own subentry", entry.title)
    _run_subentry_migrations(hass, entry, _AFTER_SITE)
    if entry.minor_version < ENTRY_MINOR_RELATIVE_LIMITS:
        _migrate_relative_limits(hass, entry)
    return True


#: The number entities whose value stood over the subentry, and the parameter each held.
_LIMIT_KNOBS: Final = {"comfort": "comfort_c", "temp_min": "floor_c", "temp_max": "max_c"}


def _migrate_relative_limits(hass: HomeAssistant, entry: PowerplanConfigEntry) -> None:
    """Turn fixed limits into distances, from what the household's own numbers held (D-0879).

    Those numbers live in Home Assistant's restore state only, so they are read before
    the two entities that held a fixed limit are removed.
    """
    registry = er.async_get(hass)
    restored = restore_state.async_get(hass).last_states
    for subentry in list(entry.subentries.values()):
        live: dict[str, float] = {}
        rows: dict[str, str] = {}
        for key, param in _LIMIT_KNOBS.items():
            entity_id = registry.async_get_entity_id(
                "number", DOMAIN, unique_id(entry.entry_id, key, subentry.subentry_id)
            )
            row = None if entity_id is None else registry.async_get(entity_id)
            if row is None:
                continue
            rows[key] = row.entity_id
            last = restored.get(row.entity_id)
            if row.disabled_by is None and last is not None and last.extra_data is not None:
                value = last.extra_data.as_dict().get("native_value")
                if isinstance(value, int | float):
                    live[param] = float(value)
        migrated = migrate_comfort_limits(subentry.data, live)
        if migrated is None:
            continue
        hass.config_entries.async_update_subentry(entry, subentry, data=migrated)
        for key in ("temp_min", "temp_max"):
            if key in rows:
                registry.async_remove(rows[key])
        _LOGGER.info(
            "%s: %s stays within %s K under and %s K over its setpoint",
            entry.title,
            subentry.title,
            migrated["params"]["colder_k"],
            migrated["params"]["warmer_k"],
        )
    hass.config_entries.async_update_entry(entry, minor_version=ENTRY_MINOR_RELATIVE_LIMITS)


#: The migrations that rewrite subentries one at a time: the minor version, the
#: rewrite (`None` leaves a subentry alone) and what the log says was done. Minor
#: 6, the site's own subentry, sits between the two and is not one of them.
_BEFORE_SITE: Final = (
    (ENTRY_MINOR_COAST_TAU, migrate_coast_tau, "heating loads carry their coast time constant"),
    (ENTRY_MINOR_HEAT_PAIRS, migrate_heat_strategy, "heating plans completed"),
)
_AFTER_SITE: Final = (
    (ENTRY_MINOR_FOIL, migrate_foil_floor, "foil floors measured as foils"),
    (ENTRY_MINOR_HOT_WATER, migrate_hot_water, "water heaters ready to be measured"),
    (ENTRY_MINOR_BATTERY_WEAR, migrate_battery_wear, "batteries carry their wear cost"),
)


def _run_subentry_migrations(
    hass: HomeAssistant,
    entry: PowerplanConfigEntry,
    steps: tuple[tuple[int, Callable[[Mapping[str, Any]], dict[str, Any] | None], str], ...],
) -> None:
    """Run each step the entry has not had yet, in order."""
    for minor, step, done in steps:
        migrate = step
        if entry.minor_version < minor:
            if minor == ENTRY_MINOR_HOT_WATER:
                # A tank's other probes, where its probe's device names them (D-0741):
                # the one step that needs the registry, so it runs here and not offline.
                _migrate_subentries(hass, entry, _tank_probes(hass), None, "tank probes found")
            if minor == ENTRY_MINOR_BATTERY_WEAR:
                # The wear cost is written in the site's currency (D-0769).
                migrate = _battery_wear(_site_currency(hass, entry))
            _migrate_subentries(hass, entry, migrate, minor, done)


def _site_currency(hass: HomeAssistant, entry: PowerplanConfigEntry) -> str:
    """Return the site's currency: its stored price's, else Home Assistant's."""
    raw = (entry.data.get(CONF_TARIFF) or {}).get("price")
    try:
        found = household.from_json(raw).grid.currency if raw else None
    except KeyError, ValueError, TypeError:
        found = None
    return found or hass.config.currency


def _battery_wear(
    currency: str,
) -> Callable[[Mapping[str, Any]], dict[str, Any] | None]:
    """Return the rewrite that gives a battery its wear cost in `currency` (D-0769)."""

    def rewrite(data: Mapping[str, Any]) -> dict[str, Any] | None:
        return migrate_battery_wear(data, currency)

    return rewrite


def _tank_probes(hass: HomeAssistant) -> Callable[[Mapping[str, Any]], dict[str, Any] | None]:
    """Return the rewrite that adds a tank's probes from its own device (D-0741)."""

    def rewrite(data: Mapping[str, Any]) -> dict[str, Any] | None:
        if data.get("type") != "water_heater":
            return None
        found = sibling_probes(hass, "water_heater", data.get("answers") or {})
        migrated = with_probes(data, found)
        return None if migrated is None else entity_refs.stored(hass, migrated)

    return rewrite


def _migrate_subentries(
    hass: HomeAssistant,
    entry: PowerplanConfigEntry,
    migrate: Callable[[Mapping[str, Any]], dict[str, Any] | None],
    minor: int | None,
    done: str,
) -> None:
    """Rewrite each subentry `migrate` changes, then move the entry to `minor` where given."""
    changed = []
    for subentry in entry.subentries.values():
        migrated = migrate(subentry.data)
        if migrated is not None:
            hass.config_entries.async_update_subentry(entry, subentry, data=migrated)
            changed.append(subentry.title)
    if minor is not None:
        hass.config_entries.async_update_entry(entry, minor_version=minor)
    _LOGGER.info("%s: %s%s", entry.title, done, f": {', '.join(changed)}" if changed else "")


async def async_setup_entry(hass: HomeAssistant, entry: PowerplanConfigEntry) -> bool:
    """Set up one site: D7 §5.5's order, from the store to the triggers (INV-48)."""
    # build_site() reads two preset JSON files and, for a non-default country,
    # imports and runs the holidays library's own table builder - all blocking,
    # so it runs off the event loop (HA's rule: no blocking
    # call in the loop). Nothing inside it needs the loop: every state and
    # config read it makes is a fast, in-memory one HA allows from either
    # thread.
    pending = _bind_answered_roles(hass, entry)
    # Before the update listener exists, so recreating a deleted one reloads nothing.
    site_subentry_id = await async_ensure_site_subentry(hass, entry)
    site = await hass.async_add_executor_job(build_site, hass, entry)
    runtime = Runtime(hass, entry, site)
    runtime.site_subentry_id = site_subentry_id
    entry.runtime_data = runtime
    await async_prepare_site_device(hass, runtime)
    await runtime.start()
    # A load or circuit subentry added, changed or removed patches the site in
    # place (D7 §2); the site's own `entry.data` still reloads it, which
    # releases every load on the way out (INV-26) and restores on the way back
    # in (INV-48) - `Runtime.async_handle_subentry_update` tells them apart.
    entry.async_on_unload(entry.add_update_listener(_async_handle_update))
    if pending:
        _watch_unbound(hass, entry, pending)
    _LOGGER.debug("Site %s set up (entry %s): %s", entry.title, entry.entry_id, runtime.startup)
    return True


def _bind_answered_roles(hass: HomeAssistant, entry: PowerplanConfigEntry) -> set[str]:
    """Bind an answered off-device sensor a subentry saved before the flow bound it (D-0485).

    Before `e9ba672` the car's `soc_entity` answer stayed a parameter: `Role.SOC`
    read `None` and the EV was never planned. Only a role the subentry lacks is
    added, so a match-step binding stands; an entity with no state yet binds on
    a later start - or sooner: the entity ids still waiting come back, and
    `_watch_unbound` binds them when their state arrives (D-0693). At setup it
    runs before the update listener exists, so it reloads nothing.
    """
    pending: set[str] = set()
    for subentry in entry.subentries.values():
        if subentry.subentry_type != SUBENTRY_LOAD:
            continue
        data = entity_refs.live(hass, subentry.data)
        rows = list(data.get(LOAD_BINDINGS) or ())
        bound = {binding_from_data(row).role for row in rows}
        missing = [
            binding
            for binding in extra_bindings(
                hass,
                str(data.get(LOAD_TYPE)),
                data.get(LOAD_PARAMS) or {},
                profile=str(data.get(LOAD_PROFILE) or ""),
                skip=bound,
            )
            if binding.role not in bound
        ]
        found = {binding.role for binding in missing}
        pending.update(
            entity_id
            for role, entity_id in answered_entities(
                str(data.get(LOAD_TYPE)), data.get(LOAD_PARAMS) or {}
            ).items()
            if role not in bound and role not in found
        )
        if not missing:
            continue
        _LOGGER.info(
            "%s: binding %s from its answers",
            subentry.title,
            ", ".join(binding.role.value for binding in missing),
        )
        hass.config_entries.async_update_subentry(
            entry,
            subentry,
            data=entity_refs.stored(
                hass, {**data, LOAD_BINDINGS: [*rows, *(binding_to_data(b) for b in missing)]}
            ),
        )
    return pending


def _watch_unbound(hass: HomeAssistant, entry: PowerplanConfigEntry, entity_ids: set[str]) -> None:
    """Bind an answered role when its entity reports a unit, not at the next start (D-0693).

    An integration that loads after powerplan (the car's cloud, a heat pump's
    ESPHome) leaves its sensor without a unit at setup, and the role stays unbound.
    The subentry update the bind makes is the same hot path as any other.
    """
    _LOGGER.warning(
        "%s: waiting for %s to report a unit before binding it",
        entry.title,
        ", ".join(sorted(entity_ids)),
    )
    unsub: Callable[[], None] | None = None

    @callback
    def _retry(event: Event[EventStateChangedData]) -> None:
        nonlocal unsub
        del event
        if not _bind_answered_roles(hass, entry) and unsub is not None:
            unsub()
            unsub = None

    unsub = async_track_state_change_event(hass, sorted(entity_ids), _retry)

    @callback
    def _stop() -> None:
        if unsub is not None:
            unsub()

    entry.async_on_unload(_stop)


async def _async_handle_update(hass: HomeAssistant, entry: PowerplanConfigEntry) -> None:
    """Apply a subentry hot path, or reload the site when its own data changed (D7 §2)."""
    del hass
    await entry.runtime_data.async_handle_subentry_update()


async def async_unload_entry(hass: HomeAssistant, entry: PowerplanConfigEntry) -> bool:
    """Unload one site: stop, release every load (INV-26), flush the store."""
    await entry.runtime_data.stop("unload")
    _LOGGER.debug("Site %s unloaded (entry %s)", entry.title, entry.entry_id)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: PowerplanConfigEntry) -> None:
    """Remove one site; with the last one, the dashboard's Lovelace resource too (D12 §5.16 R4)."""
    if not any(
        other.entry_id != entry.entry_id for other in hass.config_entries.async_entries(DOMAIN)
    ):
        await async_remove_dashboard(hass)
