"""The site store: its sections, their migrations and the save throttle (D7 §2, §7).

One `Store` per site, `powerplan.<entry_id>`, with a top-level `schema` and one
section per domain. A section is opaque JSON to this module: it carries its own
`schema` integer and its own migrator, and the top-level migrator only routes
(D7 §2). A section this version has never heard of is carried through load and
save untouched, so a downgrade keeps its data.

Saves are coalesced by a **throttle**, never by `Store.async_delay_save`: that
helper cancels and reschedules on every call, so the meter's 1–2 s cadence would
either starve the save or write forty thousand times a day to the SD card most HA
hosts boot from (PLAN §7 dec. 17). A dirty section is written at most - and at
least - once per `save_period_s` (5 s) while it stays dirty; an anchor change and
every lifecycle edge write at once; `homeassistant_stop` and unload flush.

That is INV-14, and it is a safety invariant because of its payload: lose the
window integral mid-window and `used` reads 0 on an almost-full window, which
opens every gate in its last ten minutes and buys a capacity step nobody needed.
Five seconds of a 20 kW window is 30 Wh, ten times under ε; a restart loses
nothing, because stop flushes.
"""

from __future__ import annotations

import logging
import math
import os
from dataclasses import replace
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Final, Literal

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.json import load_json

from .const import DOMAIN
from .core.loads.limits import (
    COLDER_MAX_K,
    COLDER_MIN_K,
    RESOLVED,
    WARMER_MAX_K,
    with_limits,
)
from .core.loads.stores.thermal import ROOM_MASS_KWH_PER_K_PER_M3
from .core.loads.types.battery import WEAR_EUR_PER_KWH, wear_cost_in
from .core.loads.types.floor_heating import (
    COAST_TAU_DEFAULT_H,
    ECO_BELOW_COMFORT_K,
    FLOATING_COVERINGS,
    FOIL_UNDER_FLOATING_W_PER_M2,
    ROOM_DEFAULTS,
    covering_max_c,
)
from .core.loads.types.floor_heating import (
    HEATING_TYPES as FLOOR_HEATING_TYPES,
)
from .core.loads.types.floor_heating import (
    WARMER_K as FLOOR_WARMER_K,
)
from .core.loads.types.heat_pump import default_distances
from .core.loads.types.radiator import BANK_ABOVE_COMFORT_K
from .core.loads.types.water_heater import (
    LEGIONELLA_DEFAULT_C,
    LEGIONELLA_DRIVE_MARGIN_K,
    reserve_kwh,
)
from .core.tariffs import countries
from .core.tariffs.household import (
    ALL_LEVIES,
    EXCL,
    Provenance,
    StateTerms,
    SupplierContract,
    TaxZone,
    from_preset,
    levies_at,
    to_json,
)
from .core.tariffs.rules import loader
from .core.tariffs.sources import slug

#: The "describe it myself" rule file (flow/steps.py's `PRESET_CUSTOM`).
PRESET_CUSTOM: Final = "custom"

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from datetime import date, datetime

    from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant

_LOGGER = logging.getLogger(__name__)

STORE_VERSION: Final = 1
"""The `Store`'s own major version; the config entry's version is separate."""

DOCUMENT_SCHEMA: Final = 1
"""The document's schema. It routes; a shape change lives in a section."""

SAVE_PERIOD_S: Final = 5.0
"""How long a dirty section may wait, and how long it may be made to wait."""


class Section(StrEnum):
    """The store's sections - one per domain (D7 §2)."""

    METER = "meter"
    """D3: the window state, including the per-load slot integrals."""

    TARIFF = "tariff"
    """D2: the peak table for the tariff period."""

    PRICES = "prices"
    """D1: the raw price slots, per fetch."""

    PLANS = "plans"
    """D5: the adopted plans."""

    LOADS = "loads"
    """D4: per-load latches and gate state, keyed by subentry id."""

    ALLOC = "alloc"
    """D6: the PI trim and the reserved set."""

    FORECASTS = "forecasts"
    """D10: the baseline and its fits."""

    ACCOUNTING = "accounting"
    """D11: the ledger and the shadows, per closed slot."""

    EVENTS = "events"
    """D7: the event dedupe state."""

    RUNTIME = "runtime"
    """D7: the last tick and the failure counters."""


SECTION_SCHEMA: Final[Mapping[Section, int]] = {
    Section.METER: 1,
    Section.TARIFF: 1,
    Section.PRICES: 1,
    Section.PLANS: 1,
    Section.LOADS: 1,
    Section.ALLOC: 1,
    Section.FORECASTS: 1,
    Section.ACCOUNTING: 1,
    Section.EVENTS: 1,
    Section.RUNTIME: 1,
}
"""The schema each section is written at. A domain bumps its own row."""

_SECTION_KEYS: Final = frozenset(section.value for section in Section)
"""The section names, for telling a known section from a downgrade's."""

type SectionData = dict[str, Any]
type SectionMigrator = Callable[[SectionData, int], SectionData]

_MIGRATORS: dict[Section, SectionMigrator] = {}


def section_migrator(section: Section) -> Callable[[SectionMigrator], SectionMigrator]:
    """Register the one migrator that owns `section` (D7 §2).

    The migrator is given the stored section and the schema it was stored at, and
    returns the section at `SECTION_SCHEMA[section]`. A section with no registered
    migrator is kept as it stands.
    """

    def register(migrator: SectionMigrator) -> SectionMigrator:
        _MIGRATORS[section] = migrator
        return migrator

    return register


@section_migrator(Section.METER)
def _migrate_meter(data: SectionData, from_schema: int) -> SectionData:
    """`meter` 0 → 1: the two sibling lists move inside `window` (D3 §7).

    WP0.2 made `cadence_samples` and `closed_unacked` fields of `WindowState`
    rather than siblings of it, so that one frozen object round-trips atomically
    and a save can never write a new anchor beside an old pending list. Siblings
    this version does not know are dropped (D3 §7).
    """
    if from_schema >= SECTION_SCHEMA[Section.METER]:
        return data
    window = dict(data.get("window") or {})
    if (samples := data.get("cadence_samples")) is not None:
        window.setdefault("cadence_samples", samples)
    if (closed := data.get("closed_unacked")) is not None:
        window.setdefault("pending_closed", closed)
    return {"window": window, "loads": dict(data.get("loads") or {})}


def migrate_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Route each section through its own migrator and return the sections (D7 §2).

    The document's own `schema` is not a shape: it is dropped here and written
    fresh. A section that is not an object at all is started empty - one broken
    section costs that section, not the file.
    """
    sections: dict[str, Any] = {}
    for key, value in document.items():
        if key == "schema":
            continue
        if key not in _SECTION_KEYS:
            # A section this version has never heard of: a downgrade's data,
            # carried through load and save untouched (D7 §2).
            sections[key] = value
            continue
        section = Section(key)
        if not isinstance(value, dict):
            _LOGGER.warning("Store section %s is not an object; starting it empty", key)
            continue
        target = SECTION_SCHEMA[section]
        stored = value.get("schema")
        from_schema = stored if isinstance(stored, int) else 0
        migrator = _MIGRATORS.get(section)
        if from_schema == target or migrator is None:
            sections[key] = value
            continue
        _LOGGER.info("Migrating store section %s from schema %s to %s", key, from_schema, target)
        sections[key] = migrator(dict(value), from_schema)
    return sections


class SiteStore:
    """One site's store file: its sections, and when they are written (D7 §2, §7).

    The in-memory copy is authoritative. `get` and `set` are the section's owner's
    view of it; `mark_dirty` says a section has changed and lets the throttle pick
    the moment; `flush` is the lifecycle edge that cannot wait.
    """

    def __init__(
        self, hass: HomeAssistant, entry_id: str, *, save_period_s: float = SAVE_PERIOD_S
    ) -> None:
        """Build the store for one site; nothing is read until `load`."""
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, STORE_VERSION, f"{DOMAIN}.{entry_id}")
        self._save_period_s = save_period_s
        self._sections: dict[str, Any] = {}
        self._dirty: set[str] = set()
        self._cancel_timer: CALLBACK_TYPE | None = None
        self._cancel_stop: CALLBACK_TYPE | None = None
        self.corrupt_path: str | None = None
        """Where an unreadable file was moved, for the `store_reset` repair (D7 §8)."""

    async def load(self) -> Mapping[str, Any]:
        """Read the file, migrate its sections, and return them (D7 §5.5 step 1).

        A file that cannot be read is quarantined and the site starts empty: a
        store parsed into nonsense is worse than no store, because the window it
        restores would be believed.
        """
        document = await self._read_document()
        self._sections = migrate_document(document) if document is not None else {}
        if document is not None and self._sections != {
            key: value for key, value in document.items() if key != "schema"
        }:
            # A migration is a lifecycle edge: write it before the first tick can
            # add to it, so the next start reads the shape this version wrote.
            await self._write()
        if self._cancel_stop is None:
            self._cancel_stop = self._hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._on_stop)
        return self._sections

    @callback
    def get(self, section: Section) -> dict[str, Any]:
        """Return the in-memory copy of `section`; `{}` before anything wrote it."""
        value = self._sections.get(section.value)
        return value if isinstance(value, dict) else {}

    @callback
    def set(self, section: Section, data: Mapping[str, Any], *, at_once: bool = False) -> None:
        """Replace `section` and mark it dirty; the memory copy stays authoritative."""
        self._sections[section.value] = dict(data)
        self.mark_dirty(section, at_once=at_once)

    @callback
    def mark_dirty(self, section: Section, *, at_once: bool = False) -> None:
        """Say `section` has changed (INV-14).

        Without `at_once` the section is written when the period comes round -
        at most, and at least, once per `save_period_s` while it stays dirty. With
        it the write starts now: an anchor change is what makes a restart exact,
        and a lifecycle edge has no next period.
        """
        self._dirty.add(section.value)
        if at_once:
            self._hass.async_create_task(self._write(), f"powerplan save {self._store.key}")
            return
        if self._cancel_timer is None:
            self._cancel_timer = async_call_later(self._hass, self._save_period_s, self._on_period)

    async def flush(self) -> None:
        """Write whatever is dirty now - unload and `homeassistant_stop` (D7 §5.5)."""
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
        if not self._dirty:
            return
        await self._write()

    async def close(self) -> None:
        """Flush and let go of the bus: the store's half of `async_unload_entry`."""
        if self._cancel_stop is not None:
            self._cancel_stop()
            self._cancel_stop = None
        await self.flush()

    async def _on_period(self, _now: datetime) -> None:
        """Write whatever is dirty now that the period is up, and let it lapse.

        The next `mark_dirty` arms the next period, which is what makes the two
        halves of INV-14 hold with one timer: a fresh period always takes
        `save_period_s`, so two writes are never closer than that, and a mark is
        never written later than that because the period it arms is running from
        the moment it arrives.
        """
        self._cancel_timer = None
        if not self._dirty:
            return
        await self._write()

    async def _on_stop(self, _event: Event) -> None:
        """Home Assistant is going down: a restart must lose nothing (INV-14)."""
        await self.flush()

    async def _write(self) -> None:
        """Hand the whole document to `Store`; the file is one file (D7 §7).

        `_dirty` is cleared only once the save has returned, so a write that fails
        leaves the sections dirty and the next mark re-arms the cadence. The
        in-memory copy is authoritative either way (D7 §8).
        """
        await self._store.async_save(self._document())
        self._dirty.clear()

    def _document(self) -> dict[str, Any]:
        """Build the document as it goes to disk, each known section stamped (D7 §2)."""
        document: dict[str, Any] = {"schema": DOCUMENT_SCHEMA}
        for key, value in self._sections.items():
            if key in _SECTION_KEYS and isinstance(value, dict):
                document[key] = {**value, "schema": SECTION_SCHEMA[Section(key)]}
            else:
                document[key] = value
        return document

    async def _read_document(self) -> dict[str, Any] | None:
        """Return the envelope's sections, or `None` for a first start or a quarantine.

        The read is ours rather than `Store.async_load`'s because HA's helper
        renames a corrupt file as `.corrupt.<iso>`, logs it at ERROR and raises a
        repair issue in the `homeassistant` domain - D7 §8 owes the user
        `.corrupt-<ts>`, a WARNING, and a `store_reset` against this integration.
        """
        path = str(self._store.path)
        try:
            envelope = await self._hass.async_add_executor_job(load_json, path)
        except HomeAssistantError as err:
            await self._quarantine(path, err)
            return None
        if envelope == {}:
            return None  # No file: the first start of this site.
        data = envelope.get("data") if isinstance(envelope, dict) else None
        if not isinstance(data, dict):
            await self._quarantine(path, "the file carries no store envelope")
            return None
        version = envelope.get("version") if isinstance(envelope, dict) else None
        if isinstance(version, int) and version > STORE_VERSION:
            _LOGGER.warning(
                "Store %s was written by version %s, newer than %s; its sections are kept as they are",
                path,
                version,
                STORE_VERSION,
            )
        sections: dict[str, Any] = data
        return sections

    async def _quarantine(self, path: str, reason: object) -> None:
        """Move an unreadable file aside and start empty (D7 §8).

        The file is kept: it is the only copy of the window the site was in, and a
        `store_reset` repair (D8) points the user at it.
        """
        target = f"{path}.corrupt-{dt_util.utcnow().isoformat()}"
        try:
            await self._hass.async_add_executor_job(os.rename, path, target)
        except OSError as err:
            _LOGGER.warning(
                "Store %s is unreadable (%s) and cannot be moved: %s", path, reason, err
            )
            return
        self.corrupt_path = target
        _LOGGER.warning(
            "Store %s is unreadable (%s); moved it to %s and starting empty", path, reason, target
        )


# --------------------------------------------------------------------------- #
# The tariff copy by party (D13 §10) - config entry minor version 2
# --------------------------------------------------------------------------- #

#: The config entry's minor version from which `tariff.price` holds the copy (D13 §3).
ENTRY_MINOR_PRICE: Final = 2
#: Config entry minor version 3: every stored entity id is its registry id (#13, D-0726).
ENTRY_MINOR_ENTITY_REFS: Final = 3
#: Config entry minor version 4: every heating load carries its coast time constant (D-0730).
ENTRY_MINOR_COAST_TAU: Final = 4
#: Config entry minor version 5: `bank_k` written in, the radiator's threshold read (D-0728, D-0738).
ENTRY_MINOR_HEAT_PAIRS: Final = 5
#: Config entry minor version 6: the site device and entities sit under the `site` subentry (D-0739).
ENTRY_MINOR_SITE_SUBENTRY: Final = 6
#: Config entry minor version 7: a foil floor's table rating and coast corrected (D-0740).
ENTRY_MINOR_FOIL: Final = 7
#: Config entry minor version 8: a tank's probes bound and its standby measured (D-0741).
ENTRY_MINOR_HOT_WATER: Final = 8
#: Config entry minor version 9: a battery carries `wear_cost`, which replaces `threshold` (D-0769).
ENTRY_MINOR_BATTERY_WEAR: Final = 9
#: Config entry minor version 10: a room's limits are distances from its setpoint (D-0879).
ENTRY_MINOR_RELATIVE_LIMITS: Final = 10
#: The minor version a new entry is created at, and every migration ends on.
ENTRY_MINOR: Final = ENTRY_MINOR_RELATIVE_LIMITS

#: A price-only site's grid party: no capacity component at all (D13 §10).
#: TS.6 (D13 §10, §12.1): a company's file that left the repository, and where its copy
#: is fetched instead - source, the company's key there, the product, its name. An entry
#: still on one migrates to a copy without a capacity rule that the renewal fetches an
#: hour after start (INV-73; D-0600).
FETCHED_FILES: Final[dict[str, tuple[str, str, str | None, str]]] = {
    "no/tensio": ("fri_nettleie", "tensio-ts", None, "Tensio TS"),
    "no/tensio-ts": ("fri_nettleie", "tensio-ts", None, "Tensio TS"),
    "no/tensio-tn": ("fri_nettleie", "tensio-tn", None, "Tensio TN"),
    "no/elvia": ("fri_nettleie", "elvia", None, "Elvia"),
    **{
        f"be/fluvius-{area}": ("vreg_xlsx", code, "digital", f"Fluvius {title}")
        for area, code, title in (
            ("antwerpen", "fa", "Antwerpen"),
            ("halle-vilvoorde", "fhv", "Halle-Vilvoorde"),
            ("imewo", "fi", "Imewo"),
            ("kempen", "fk", "Kempen"),
            ("limburg", "fl", "Limburg"),
            ("midden-vlaanderen", "fmv", "Midden-Vlaanderen"),
            ("west", "fw", "West"),
            ("zenne-dijle", "fzd", "Zenne-Dijle"),
        )
    },
}
#: A company's file whose company bills no capacity (Ellevio): no peak.
NO_CAPACITY_FILES: Final = frozenset({"se/ellevio"})

NO_PEAK_COPY: Final[dict[str, Any]] = {
    "id": "no_peak",
    "name": "No capacity component",
    "verified": None,
    "assumed": "a price-only site: no capacity component",
    "versions": [{"valid_from": "1970-01-01", "no_peak": True}],
}


def state_addons(
    rows: list[dict[str, Any]], state: StateTerms, day: date
) -> tuple[list[dict[str, Any]], dict[str, Decimal], list[str]]:
    """Take the state's add-ons out of the household's list (D13 §10, O4).

    The zone's VAT and levies are the state stage's now. A `vat` or `levy` add-on
    equal to the country module's value on `day` is dropped - the module applies
    it, and a kept copy would hide its next change; one that differs is kept as an
    override, and where the module has a value of its own it is also returned for
    `tariff_review`. Returns the rows left, the overrides and the keys to review.
    """
    module = countries.get(state.zone.country)
    kept: list[dict[str, Any]] = []
    overrides: dict[str, Decimal] = {}
    review: list[str] = []
    for row in rows:
        options = row.get("options") or {}
        if row.get("key") == "vat":
            value = Decimal(str(options.get("rate", "0")))
            known = None if module is None else module.vat_at(day, state.zone.key)
            if known is None or value != known:
                overrides["vat"] = value
                review += [] if known is None else ["vat"]
        elif row.get("key") == "levy":
            value = Decimal(str(options.get("amount", "0")))
            known_levies = levies_at(state, day)
            plain = not options.get("months") and options.get("applies_above_mtd_kwh") is None
            if not known_levies or not plain or value != sum(known_levies.values(), Decimal(0)):
                overrides[ALL_LEVIES] = value
                review += ["levy"] if known_levies else []
        else:
            kept.append(row)
    return kept, overrides, review


def migrate_tariff(data: Mapping[str, Any], today: date) -> tuple[dict[str, Any], list[str]]:
    """Return `entry.data` with its tariff as the copy by party (D13 §10), offline.

    A WP4.6 copy (`tariff.spec`) becomes the grid party with its basis; an entry
    on a file without a copy takes the file (or a retired file's successor) as it
    reads now; a price-only site gets a copy with no capacity. The preset's energy
    charge leaves `prices.modifiers` for the copy, and the old `vat`/`levy` add-ons
    become the state stage (`state_addons`). Returns the data and the override
    keys that need the household's review.
    """
    migrated = dict(data)
    tariff = data.get("tariff")
    prices = data.get("prices")
    if not tariff or tariff.get("price") or prices is None:
        return migrated, []
    country = str((data.get("electrical") or {}).get("country") or "")
    currency = str(data.get("currency") or tariff.get("currency") or "")
    zone = TaxZone(country=country)
    preset = str(tariff.get("preset_file") or "")
    raw: dict[str, Any]
    fetched = None if tariff.get("spec") else FETCHED_FILES.get(preset)
    if tariff.get("spec"):
        raw = dict(tariff["spec"])
    elif fetched is not None or preset in NO_CAPACITY_FILES:
        # The file is gone: no capacity until the renewal fetches the copy.
        raw = {
            **NO_PEAK_COPY,
            "id": slug(preset, "retired") if fetched is None else slug(fetched[0], fetched[1]),
            "currency": currency,
            "assumed": "the company's file left the repository: fetched at the next renewal",
        }
        if fetched is not None:
            raw["operator"] = fetched[3]
    elif preset:
        name = loader.successor(preset) or preset
        raw = loader.load_raw(name)
        if raw.get("template"):
            raw = loader.fill_template(raw, limits=list(tariff.get("contracted_kw") or ()))
    else:
        raw = {
            **NO_PEAK_COPY,
            "id": str(tariff.get("preset_id") or "no_peak"),
            "currency": currency,
        }
    raw.setdefault("currency", currency)
    typed = preset == PRESET_CUSTOM or bool(raw.get("assumed")) or not preset
    source = (
        "none"
        if not preset
        else "custom"
        if preset == PRESET_CUSTOM
        else ("template" if raw.get("assumed") else "shipped")
    )
    rows = [
        dict(row) for row in prices.get("modifiers") or () if row.get("source", "user") == "user"
    ]
    sources = prices.get("sources") or ()
    kind: Literal["spot", "fixed", "state_fixed", "total_entity"] = "spot"
    if any(row.get("key") == "fixed_price" for row in rows):
        kind = "state_fixed"
    elif sources and sources[0].get("key") == "fixed":
        kind = "fixed"
    price = from_preset(
        raw, source=source, zone=zone, supplier=SupplierContract(kind=kind), typed=typed
    )
    if fetched is not None:
        source_key, operator, product, _ = fetched
        price = replace(
            price,
            grid=replace(
                price.grid,
                provenance=Provenance(source=source_key),
                basis=EXCL,
                operator_key=operator,
                product_key=product,
                renew_at=today,
            ),
        )
    kept, overrides, review = state_addons(rows, price.state, today)
    price = replace(price, state=replace(price.state, overrides=overrides))
    migrated["tariff"] = {
        **{key: value for key, value in tariff.items() if key != "spec"},
        "price": to_json(price),
        "review": review,
    }
    migrated["prices"] = {**prices, "modifiers": kept}
    return migrated, review


# --------------------------------------------------------------------------- #
# The coast time constant (D-0730) - config entry minor version 4
# --------------------------------------------------------------------------- #


def migrate_coast_tau(data: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return a heating load's subentry data with `coast_tau_h`, or `None` to leave it (D-0730).

    The default its type derives today, written in once, so nothing derives it
    again behind the household's back (INV-66): a floor by its store kind, a heat
    pump's room by its mass over its loss, a panel heater nothing until the
    house shows one. The daily fit then replaces it where it passes its gate
    (INV-63).
    """
    params = dict(data.get("params") or {})
    if "coast_tau_h" in params:
        return None
    type_key = data.get("type")
    if type_key == "floor_heating":
        params["coast_tau_h"] = COAST_TAU_DEFAULT_H.get(str(params.get("store", "slab")), 60.0)
    elif type_key == "heat_pump":
        loss = params.get("heat_loss_w_per_k")
        volume = params.get("volume_m3")
        params["coast_tau_h"] = (
            None
            if not loss or not volume
            else round(ROOM_MASS_KWH_PER_K_PER_M3 * float(volume) * 1000.0 / float(loss), 1)
        )
    elif type_key == "radiator":
        params["coast_tau_h"] = None
    else:
        return None
    return {**data, "params": params}


# --------------------------------------------------------------------------- #
# One strategy for heating (D-0728, D-0729) - config entry minor version 5
# --------------------------------------------------------------------------- #

#: The heating types (D4 §6.1, §6.3–6.5).
HEATING_TYPES: Final = frozenset({"floor_heating", "heat_pump", "radiator", "water_heater"})


def migrate_heat_strategy(data: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return a heating load's subentry completed for HM.3, or `None` to leave it (D-0728, D-0738).

    The strategy the household has stays - `best_save` is still offered for
    heating (D-0738). A load on `heat_capacitor` gets the `bank_k` its lever
    allows written in once (INV-66): 0 where it cannot hold the store above
    comfort (a `mode` thermostat, a radiator on a plug), its band for a heat
    pump, else v1's 1 K. A radiator's `threshold_pct`, which nothing read,
    becomes the `min_saving` it meant (D-0729).
    """
    if data.get("type") not in HEATING_TYPES:
        return None
    params = dict(data.get("params") or {})
    strategy_params = dict(data.get("strategy_params") or {})
    strategy = str(data.get("strategy") or "")
    before = (strategy, dict(strategy_params))
    if "threshold_pct" in strategy_params:
        strategy_params["min_saving"] = float(strategy_params.pop("threshold_pct")) / 100.0
    if strategy == "heat_capacitor" and "bank_k" not in strategy_params:
        if data.get("type") == "heat_pump":
            band = float(strategy_params.get("band_k") or params.get("band_k") or 1.0)
            strategy_params["bank_k"] = band
            strategy_params["coast_k"] = band
        elif params.get("kind") in {"mode", "switch"}:
            strategy_params["bank_k"] = 0.0
        elif data.get("type") != "water_heater":
            strategy_params["bank_k"] = 1.0
    if (strategy, strategy_params) == before:
        return None
    return {**data, "strategy": strategy, "strategy_params": strategy_params}


# --------------------------------------------------------------------------- #
# A foil floor measured as a foil (D-0740) - config entry minor version 7
# --------------------------------------------------------------------------- #


#: What D-0740 held a foil's coast to, hours. Migration 7 is that moment's: D-0778
#: bounds a foil by its sensor instead, and a tau it already corrected stays.
FOIL_TAU_BOUNDS_V7_H: Final = (2.0, 48.0)


def migrate_foil_floor(data: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return a foil floor's subentry corrected, or `None` to leave it (D-0740).

    Two values the flow materialised that were never the house's (INV-66 keeps
    them until something says otherwise, and this is that): a rating that is still
    the mat table's W/m² × area under a floating floor becomes the foil's, and a
    coast time constant outside what a foil can hold - the room's, fitted while the
    house's other heaters held it - goes back to the default. A value the household
    typed is theirs and stays.
    """
    if data.get("type") != "floor_heating":
        return None
    params = dict(data.get("params") or {})
    if params.get("heating_type") != "foil_or_mat":
        return None
    manual = set(data.get("manual_overrides") or ())
    area = float(params.get("area_m2") or 0.0)
    table_w = FLOOR_HEATING_TYPES["foil_or_mat"].w_per_m2
    before = dict(params)
    if (
        params.get("covering") in FLOATING_COVERINGS
        and table_w is not None
        and area > 0.0
        and abs(float(params.get("nameplate_w") or 0.0) - table_w * area) < 1.0
    ):
        params["w_per_m2"] = FOIL_UNDER_FLOATING_W_PER_M2
        params["nameplate_w"] = FOIL_UNDER_FLOATING_W_PER_M2 * area
    tau = params.get("coast_tau_h")
    low, high = FOIL_TAU_BOUNDS_V7_H
    if "coast_tau_h" not in manual and tau is not None and not low <= float(tau) <= high:
        params["coast_tau_h"] = COAST_TAU_DEFAULT_H["room"]
    if params == before:
        return None
    return {**data, "params": params}


# --------------------------------------------------------------------------- #
# A tank planned for its draws (D-0741, D-0743) - config entry minor version 8
# --------------------------------------------------------------------------- #

#: D4 §6.3's standby default before D-0741 made it a derived default.
OLD_STANDBY_DEFAULT_W: Final = 60.0
#: …and the legionella default before D-0744 raised it to the guidance's 70 °C.
OLD_LEGIONELLA_DEFAULT_C: Final = 65.0


def migrate_hot_water(data: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return a tank's subentry ready to be measured, or `None` to leave it (D-0741, D-0743).

    A standby answer still at the old 60 W default is cleared, so the next
    **Change setup** measures it; one the household typed stays. The reserve
    `hot_water` would keep is written in beside `deadline_fill`'s parameters, so
    choosing that plan on the appliance keeps what the tank's size gives. Every
    tank keeps its strategy. A legionella temperature still at the old 65 °C
    default becomes the guidance's 70 °C, its drive with it; one typed stays.
    """
    if data.get("type") != "water_heater":
        return None
    answers = dict(data.get("answers") or {})
    params = dict(data.get("params") or {})
    strategy_params = dict(data.get("strategy_params") or {})
    manual = set(data.get("manual_overrides") or ())
    before = (dict(strategy_params), dict(answers))
    strategy_params.setdefault(
        "reserve_kwh", reserve_kwh(float(params.get("shiftable_kwh") or 0.0))
    )
    if answers.get("standby_loss_w") == OLD_STANDBY_DEFAULT_W and "standby_loss_w" not in manual:
        answers["standby_loss_w"] = None
    params_before = dict(params)
    if (
        float(params.get("legionella_temp_c") or 0.0) == OLD_LEGIONELLA_DEFAULT_C
        and "legionella_temp_c" not in manual
    ):
        # The guidance's 70 °C, and the drive above it the cycle needs (D-0203, D-0744).
        answers["legionella_temp_c"] = LEGIONELLA_DEFAULT_C
        params["legionella_temp_c"] = LEGIONELLA_DEFAULT_C
        params["legionella_drive_c"] = min(
            float(params.get("max_c", 80.0)),
            max(
                float(params.get("ready_temp_c", 75.0)),
                LEGIONELLA_DEFAULT_C + LEGIONELLA_DRIVE_MARGIN_K,
            ),
        )
    if (strategy_params, answers) == before and params == params_before:
        return None
    return {**data, "strategy_params": strategy_params, "answers": answers, "params": params}


#: `threshold`'s default before D-0769: a battery still on it is on no choice of the household's.
OLD_THRESHOLD_DEFAULT: Final = 0.05


def migrate_battery_wear(
    data: Mapping[str, Any], currency: str | None = None
) -> dict[str, Any] | None:
    """Return a battery's subentry with `wear_cost` in place of `threshold`, or `None` (D-0769).

    A `threshold` still at the old default of 0.05 is replaced by the chemistry's wear cost in the
    site's `currency`; one the household typed is kept, as `wear_cost`. A battery that has the new
    key already is left alone.
    """
    if data.get("type") != "battery":
        return None
    strategy_params = dict(data.get("strategy_params") or {})
    if "wear_cost" in strategy_params:
        return None
    typed = strategy_params.pop("threshold", None)
    if typed is not None and not math.isclose(float(typed), OLD_THRESHOLD_DEFAULT):
        wear = float(typed)
    else:
        params = data.get("params") or {}
        chemistry = str(params.get("chemistry") or (data.get("answers") or {}).get("chemistry"))
        wear = wear_cost_in(chemistry if chemistry in WEAR_EUR_PER_KWH else "lfp", currency)
    return {**data, "strategy_params": {**strategy_params, "wear_cost": wear}}


# --------------------------------------------------------------------------- #
# Limits as distances from the setpoint (D-0879) - config entry minor version 10
# --------------------------------------------------------------------------- #


def _room_distances(kind: str, params: Mapping[str, Any]) -> tuple[float, float]:
    """Return the distances a new appliance like this one starts with."""
    if kind == "heat_pump":
        return default_distances(
            float(params.get("band_k") or 1.0), cooling=params.get("direction") == "cool"
        )
    room = ROOM_DEFAULTS.get(str(params.get("room")), ROOM_DEFAULTS["other"])
    return room.colder_k, FLOOR_WARMER_K if kind == "floor_heating" else BANK_ABOVE_COMFORT_K


def migrate_comfort_limits(
    data: Mapping[str, Any], live: Mapping[str, float] | None = None
) -> dict[str, Any] | None:
    """Return a room's subentry with distances for its fixed limits, or `None` (D-0879).

    `live` is what the appliance's own number entities held, which stands over the
    subentry. A limit becomes the distance it has from the comfort target now. Two do
    not: a limit that already was a distance (a panel heater's maximum, both of a heat
    pump's) keeps it unless the household set another, and a comfort target outside its
    own limits, a thermostat on Away, says nothing about them, so the defaults stand.
    """
    kind = str(data.get("type"))
    if kind not in {"floor_heating", "radiator", "heat_pump"}:
        return None
    params = dict(data.get("params") or {})
    if params.get("colder_k") is not None or params.get("comfort_c") is None:
        return None
    now = {**params, **(live or {})}
    manual = {*(data.get("manual_overrides") or ()), *(live or {})}
    comfort = float(now["comfort_c"])
    colder, warmer = _room_distances(kind, params)
    fixed = {"floor_heating": {"floor_c", "max_c"}, "radiator": {"floor_c"}}.get(kind, set())
    owned = {key for key in ("floor_c", "max_c") if key in fixed | manual and now.get(key)}
    low, high = ("max_c", "floor_c") if params.get("direction") == "cool" else ("floor_c", "max_c")
    below = comfort - float(now[low]) if low in owned else None
    above = float(now[high]) - comfort if high in owned else None
    renamed: dict[str, str] = {}
    if (below is None or below >= 0.0) and (above is None or above >= 0.0):
        if below is not None:
            colder = min(COLDER_MAX_K, max(COLDER_MIN_K, round(below, 1)))
            renamed[low] = "colder_k"
        if above is not None:
            most = BANK_ABOVE_COMFORT_K if kind == "radiator" else WARMER_MAX_K
            warmer = min(most, round(above, 1))
            renamed[high] = "warmer_k"
    params.update(colder_k=colder, warmer_k=warmer)
    if kind == "floor_heating":
        params["cover_max_c"] = covering_max_c(
            str(params.get("room")), str(params.get("covering") or "wood")
        )
        eco_k = comfort - float(params.get("eco_setpoint_c") or comfort)
        own_eco = "eco_setpoint_c" in manual and eco_k > 0.0
        params["eco_k"] = round(eco_k, 1) if own_eco else ECO_BELOW_COMFORT_K
        if own_eco:
            renamed["eco_setpoint_c"] = "eco_k"
    answers = dict(data.get("answers") or {})
    for old, key, value in (("min_c", "colder_k", colder), ("max_c", "warmer_k", warmer)):
        if answers.pop(old, None) is not None and key in renamed.values():
            answers[key] = value
    source = dict(data.get("params_source") or {})
    source.update({key: source.get(old, "typical") for old, key in renamed.items()})
    kept = {key for key in data.get("manual_overrides") or () if key not in RESOLVED}
    return {
        **data,
        "answers": answers,
        "params": with_limits(params),
        "params_source": source,
        "manual_overrides": sorted(kept | {key for old, key in renamed.items() if old in manual}),
    }


def with_probes(data: Mapping[str, Any], probes: Mapping[str, str]) -> dict[str, Any] | None:
    """Return a tank's subentry with the probe answers `probes` found, or `None` (D-0741)."""
    if not probes:
        return None
    return {
        **data,
        "answers": {**(data.get("answers") or {}), **probes},
        "params": {**(data.get("params") or {}), **probes},
    }
