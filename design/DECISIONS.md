# powerplan - decision log

Choices the code forced that the HLD and the LLDs didn't make (PLAN §7 dec. 6). One entry per decision: what, why, which sections it affects, and the rejected alternative in a line. Newest last.

Numbering is stable; an entry is superseded, never edited away.

---

### D-0001 · HA floor is 2026.3.0

`hacs.json` declares `homeassistant: "2026.3.0"`, the first release that requires Python 3.14 (its `pyproject.toml` says `>=3.14.2`, 2026.2.0 still allowed 3.13.2). CI runs the floor and the latest stable. Affects HLD §4, D8 §5.12.
**Rejected:** 2026.2.0 to catch a few more laggards - it doesn't require 3.14, so we'd be back to supporting two Pythons.

### D-0002 · `requires-python = ">=3.14.2"`

`uv sync` can't resolve `>=3.14` since `homeassistant` pins `>=3.14.2`, so the number is HA's and not ours.
**Rejected:** keeping `>=3.14` and constraining the resolver with `tool.uv.environments` - it hides a real floor behind a resolver setting.

### D-0003 · `holidays>=0.84` is a range, not a pin

D8 §5.12 wanted `holidays==` whatever core pins for `workday`, however that version moves between the floor and latest. hassfest only enforces `==` for core integrations, and whatever the running core installed satisfies `>=0.84`.
**Rejected:** `==0.84` - pip would downgrade `holidays` under a newer core and break `workday` for the user.

### D-0004 · INV traceability is a shrinking allowlist

`test_inv_traceability` runs over the safety set from HLD §7.5 and fails both ways: an INV without a `@pytest.mark.inv` test that isn't listed in `tests/core/invariants/traceability_pending.txt`, and an INV that has a test but is still listed. The list starts with all 45 safety invariants. The only way to keep CI green is to delete the line in the same PR as the test, so the list can only shrink (D9 §5.6, §9 1).
**Rejected:** a plain failing test until phase 0 is done - honest, but a suite that's red by design teaches everyone to ignore red. `xfail` hides the day an INV gets a test.

### D-0005 · `hacs.json` lives at the repo root

HACS reads it from the root, next to `manifest.json` it's simply not found (D8 §5.12).
**Rejected:** keeping every packaging file under the integration dir - tidier, and wrong.

### D-0006 · `CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)`

An integration with `async_setup` needs a `CONFIG_SCHEMA` or hassfest warns. powerplan is config entries only, and `async_setup` exists only to register actions once (PLAN §7 dec. 8).
**Rejected:** registering actions in `async_setup_entry` - re-registers per entry, which HA's `action-setup` rule forbids.

### D-0007 · `core/model.py` leaves out fields whose types don't exist yet

The ten types HLD §5 names are there. `Demand.urgency`, `Demand.comfort`, `PlanSlot.desired_state` and the per-domain `Snapshot` sections come with the WP that writes their types. `Direction` sits in `model.py` since `PriceCurve` does. Collections are `tuple`, a frozen dataclass crossing a layer has to be immutable all the way down.
**Rejected:** the whole `Snapshot` with `Any` sections now - `Any` in a strict core is a lie that survives until someone removes it.

### D-0008 · mypy needs an explicit package base

`mypy_path = "."`, `namespace_packages` and `explicit_package_bases`, and the strict override is keyed on `custom_components.powerplan.core.*`. `custom_components/` has no `__init__.py`, so without it mypy names the modules `powerplan.core.*`, the override never matches, and `core/` runs at standard strictness while reporting success.
**Rejected:** strict everywhere with opt-outs for the HA modules - inverts the point, `core/` is what's held to the higher bar.

### D-0009 · ruff doesn't format Markdown, confusables allowed

`[tool.ruff.format] exclude = ["*.md"]`, and `allowed-confusables` lists the typographic characters the docs use (`–  −  ·  ×  ≥  ≤  ε  σ  Σ  Δ  °`). ruff reformats fenced Python in Markdown and the LLD sketches aren't valid Python on purpose.
**Rejected:** rewriting the sketches as formatted Python - checkable, but harder to read than the code they specify.

### D-0010 · `capture_fixture.py` matches by name over `GET /api/states`

`--url`/`--token` default to `$POWERPLAN_HA_URL`/`$POWERPLAN_HA_TOKEN`, `--device` is a case-insensitive substring of `entity_id` or `friendly_name`, and location and tokens are redacted. The REST API has states but no device registry, and a fixture is about an entity's attribute shape anyway (D9 §3, §6).
**Rejected:** the WebSocket API with real device ids - exact, however an async client and auth handshake for a throwaway tool.

### D-0011 · Coverage floors configured, not gated yet

`[tool.coverage.*]` is in `pyproject.toml` with the floors in a comment, CI runs `--cov` for the report only. The scaffold would fail the 85 % floor on its placeholders alone; the gate comes once the core has code to cover (D9 §5.8).
**Rejected:** gate from day one - means writing tests for code that's meant to be thrown away.

### D-0012 · The CI floor leg installs on top of the lock

Both legs run `uv sync --locked`, the floor leg then installs its `pytest-homeassistant-custom-component` version over it. `uv.lock` holds one `homeassistant` and the fixture package pins its whole HA stack, so this is deterministic (D9 §5.8).
**Rejected:** two conflicting dependency groups in `tool.uv.conflicts` - splits `dev` into three groups for one CI axis.

### D-0013 · `codeowners` and URLs point at `jkaberg/hass-powerplan`

`manifest.json`, `pyproject.toml` (`project.urls`) and D8 §5.12 name `@jkaberg` and `github.com/jkaberg/hass-powerplan`.

### D-0020 · Where D3 §3's unplaced names live

`MeterSample` in `readings.py`, `ControlledView` in `decompose.py`, `MeterSnapshot`, `PendingClose` and `reconstruct_windows` in `window.py`, `AnchorKind` in `health.py` (re-exported by `window.py`). `stats.py` has `trapezoid_kwh`, the `Trapezoid` accumulator lives in `loads.py`. The import graph has to stay acyclic, and `MeterHealth` carries an `AnchorKind`, so the enum can't live in `window.py`. Every §4 type crosses a layer, so the package exports them (D3 §3).
**Rejected:** one `types.py` for every shared dataclass - no cycles, but it splits each algorithm from the type it owns to solve a cycle with one edge.

### D-0021 · `WindowState` is frozen, and the store section is one object

`WindowState` is `frozen=True, slots=True`, `schema` moves last, `pending_closed` is a tuple, `cadence_samples` and `closed_unacked` become fields, and the wait in §5.5 is a frozen `PendingClose` in `closing`. One frozen object round-trips atomically, so a save can never write a new anchor next to a stale pending list (D3 §4, §7).
**Rejected:** mutable, with `sample()` assigning in place - fewer allocations, however the persisted state is exactly what must not be half-updated when a tick raises.

### D-0022 · `used` is the integral snapped onto register evidence; a latched register only anchors

`used = e_integral` since the boundary, snapped to the register whenever a reading's effective time falls inside the window. Effective time is receipt time for `interpolated` and `meter_window`, and the window start for `latched` - so a latched meter never snaps, the report anchors the window and closes the previous one. Taken literally, D3 §5.4 step 6 reads `used = 0` for the whole window on a latched AMS meter, which is the staircase that pinned the old controller to stage 4 all night (D3 §5.4, §5.5, §5.7).
**Rejected:** the register drives `used` in every mode - only holds for a register reporting many times per window.

### D-0023 · σ is time-weighted with a Bessel correction

`RollingStd` weights each sample by the interval it held and multiplies by `n/(n−1)`, so σ doesn't depend on how often the meter reports, and it reduces exactly to effektstyring's `_stdev` on uniform intervals (D3 §5.9).
**Rejected:** unweighted σ - a meter reporting on change bursts when the house is busy, which is exactly when σ matters.

### D-0024 · `latched` until a cadence is known, and "overdue" is cadence + grace

`detect_register_mode(None, …)` returns `latched`, and a register has stopped when its age exceeds `cadence + register_grace_s`. Waiting for the report is INV-13's behaviour, and guessing wrong costs one cadence that cancels across windows (D3 §5.3, §5.4).
**Rejected:** "unknown" and close nothing for five intervals - leaves a five-hour hole in D2's peak table after every install.

### D-0025 · A latched report is this window's boundary value within half a window

In `latched` mode a reading arriving while the window has no observed anchor is its boundary value, unless one already landed in this window or it's more than half a window late. The property test found the narrower ±25 % rule this replaced over-counting a day by 10.6 % (D3 §5.5).
**Rejected:** deciding from the integral (compare the register delta with the last window's integral) - uses evidence, however it needs one more sample of state and the timing rule is exact for every meter in HLD §8.

### D-0026 · `WindowMeter.ack_closed(upto_utc)`

Drops the closed windows before `upto_utc` from `pending_closed`. D3 §7 only clears them when D2 has recorded them - a day lost across a restart was invisible in the old setup - and §3 had no way to say so. `LoadMeter.ack()` already does the same (D3 §3).
**Rejected:** D7 rebuilds `WindowState` with the list trimmed - puts metering arithmetic in the engine.

### D-0027 · Folded into D-0031

### D-0028 · Register cadence is the median over an *even* number of intervals

The oldest interval is dropped when the count is odd. A once-per-window register with receipt jitter `j` gives intervals alternating `window ± j`, and the middle of an odd sample is one of the extremes - at five and seven intervals a 233,5 s jitter read as a 1 133,5 s cadence, the mode flipped to `interpolated` and the window billed its first 233 s twice. With an even count the jitter cancels (D3 §5.3).
**Rejected:** mean over the observed span - unbiased for any jitter, however two dropped reports in eight push it past the ±25 % test where a median absorbs both. Hysteresis on the mode would have hidden the bug, not fixed it.

### D-0030 · Curve statistics are methods on `PriceCurve`

`price_at`, `slots_between`, `spread`, `mean`, `is_flat`, `coverage_h` and `resample` live on `PriceCurve` in `core/model.py`. `spread`, `mean` and `is_flat` take the local `tzinfo` (a day is a local day) and return `Decimal` (D1 §3).
**Rejected:** functions in `core/pricing/curve.py` like effektstyring had - splits one concept over two files, and every consumer imports D1 to ask a curve about itself.

### D-0031 · Parent-relative imports allowed inside `core/`

ruff's `TID252` is off for `custom_components/powerplan/core/**`, so `core/pricing/model.py` says `from ..model import Slot`. `core/` is meant to be liftable as `powerplan-core` (HLD §5, PLAN §7 dec. 3), a relative tree moves as a directory. Everywhere else the HA convention holds.
**Rejected:** absolute imports - no per-file ignore, but it turns the eventual split from a move into a rewrite.

### D-0032 · `never_on_the_hour` snaps to the boundary + 90 s

D1 §5.1 said "shift +90 s", however `HH:59:00` + 90 s is `HH+1:00:30`, still inside the ±60 s band. Snapping is idempotent and outside the band from either edge (D1 §5.1).
**Rejected:** loop "+90 s" until outside - the result depends on where in the band it started.

### D-0033 · The fetch schedule is pure, every fire time filtered

`next_fetch_at`, `backoff`, `next_retry_at` and `next_hole_check_at` take a `random.Random` the caller owns and all return times through `never_on_the_hour`. INV-6 covers every computed fetch time, so it belongs in `core/` where a test can hit it 10 000 times (D1 §3, §5.1).
**Rejected:** module-level `random` with jitter in the runtime - the invariant would live where it can't be tested.

### D-0034 · A hole in the horizon raises `CoverageError`

`build_curve` raises when the forecaster chain leaves any of `[now, now + horizon]` uncovered. A chain without a terminal forecaster is a config error and should be loud (D1 §5.3, INV-5).
**Rejected:** return the short curve - an misconfigured chain stays invisible as long as real prices happen to reach the horizon.

### D-0035 · Staleness is marked in `compose`, `carry_known` is the identity

`build_curve` decides `KNOWN`/`STALE` from each `RawSlot.fetched_at`, since `Slot` has no `fetched_at` and only `compose` still has the raw rows. `forecasters.base.chain(*parts)` runs D1 §5.5's chain.
**Rejected:** `fetched_at` on every `Slot` - provenance on every slot of every curve for one boolean known once.

### D-0036 · `tou_schedule` borrows D2's `TimeFilter` until D2 exists

D1 §5.4's `tou_schedule` is built on D2's grammar, which lands later. The copy is structurally identical and is replaced by an import (D-0050).
**Rejected:** writing `core/tariffs/grammar.py` ahead of its WP - lands nine more types that would be missing or invented.

### D-0037 · D1 defines its own registry `Schema` for now

`Field`, `FieldKind` and `Schema = tuple[Field, ...]` in `core/pricing/model.py`. Every LLD writes `schema: ClassVar[Schema]` and none defines it. The shared one belongs to the WP that first needs two of them (D1 §4).
**Rejected:** shared in `core/model.py` right away - a schema designed against one domain is a guess at the other five.

### D-0038 · The synthesised floor's energy constant is total minus the grid charge

`Synthesised` uses the duration-weighted mean of `total − grid_energy` over recent known slots (`energy_default` when nothing is known) and adds the grid charge itself. Raw spot alone prices the tail ex levy and VAT, 10–15 øre/kWh under the known head, and a cheap forecast pulls every flexible load into it (D1 §5.5).
**Rejected:** running the modifier chain over the synthesised slots - applies `tou_schedule` and VAT twice.

### D-0040 · Simulators before the engine that uses them

The device simulators in `tests/sim/` come before the scenario runner. Every load, strategy and allocator change is tested against device behaviour, and without the simulators each would write a mock only to delete it later (PLAN §9, D9 §3, §4).
**Rejected:** engine first so the simulators copy D4's command shapes - the stronger argument. Contained by giving `tests/sim` its own four frozen shapes (D-0041), so one adapter absorbs D4 when it lands.

### D-0041 · `tests/sim` owns `Env`, `Command` and `Reads` and never imports `custom_components`

`tests/sim/base.py` defines `Env`, `Command`, `Reads`, `SimLoad` and `SimSource[T]`, the runner adapts to `core.model` and D4. A simulator also needs things no core type has (ground and mains water temperature) and shouldn't need a config subentry to exist (D9 §3, §4).
**Rejected:** use the core's types directly - makes the simulators depend on the layer they test.

### D-0042 · A generator is a pure function of `t`

`weather.py`, `prices.py`, `uncontrolled.py` and `household.py` expose `at(t)` (and `slots(day)`, `events(day)`, `day(d)`), randomness from `derive_rng(seed, *key)` keyed on the day or slot. The planner looks ahead, and a stepped generator with a running RNG answers differently depending on how many look-aheads came first, which breaks D9 §9 8's byte-identical runs.
**Rejected:** one `step()` protocol for everything - a price curve isn't a reading.

### D-0043 · RNG keys are hashed with blake2b, not `hash()`

`hash()` is salted per process for `str`, and every generator key has one. `tests/sim/test_base.py` pins one derived value so a change is visible.
**Rejected:** `PYTHONHASHSEED=0` in CI - determinism would be a property of the environment, not the code.

### D-0044 · The heat pump's COP is a mechanism anchored on D4's table

`cop_at(outdoor_c) = η(T_out) × Carnot(T_out, 35 °C)`, η linear and fitted through D4 §6.4's +7 °C (3.8) and −15 °C (1.8), capped at 5.5 (Toshiba's published SCOP). Interpolating D4's table would make the simulator and the planner agree by construction. The anchors are effektstyring's measured curve, a weaker source than D9 §2 asks for, marked in the file.
**Rejected:** interpolate D4's table - exactly what the product assumes, which is the reason not to.

### D-0045 · Defrost has a dip and a spike

~20 s of valve swing at standby power, then the compressor at rated power while outlet air runs 5 K under the room, then 2 min recovery. D4 §5.14 detects "power up while outlet falls" and a naive watcher sees the dip first. All timings `assumed`.
**Rejected:** one flat "rated power, no heat" phase - gives neither signature.

### D-0046 · The tank is two fixed layers that merge on buoyancy

Hot upper half, cold lower half, 15 W/K between them, element and thermostat sensor in the bottom, full mixing whenever the bottom would exceed the top. Fixed volumes keep the energy balance exact. `TOP_FRACTION` and `MIX_UA_W_PER_K` are `assumed` until a two-sensor capture from the reference house.
**Rejected:** a moving thermocline - closer to reality, however conservation becomes an approximation.

### D-0047 · A dropped EV session reports `awaiting_start`, never `completed`

D4 §5.11 latches "session done" on `completed`, so a charger that said `completed` after a drop the controller caused would make it park the car for the night on its own mistake.
**Rejected:** `completed` since the session did end - it mixes up "the car is full" with "we broke the pilot".

### D-0048 · `Reads.power_w` stays truthful while the link is down

`BleChargerSim` returns `available=False` and `status="offline"` during a link drop but keeps the real `power_w` and `amps`. The provider has to see it unavailable (INV-15), however the car still draws 16 A and the meter must see that.
**Rejected:** `power_w = 0.0` while offline - hides a 3.7 kW load from the meter, blindness injected in the wrong place.

### D-0049 · Every numeric constant in `tests/sim` has a `SOURCES` entry

`SOURCES` maps each UPPER_CASE number to a URL, a document section or `assumed: <what would replace it>`, and `tests/sim/test_sources.py` fails on a missing, stale or incomplete entry. 123 of 223 are sourced (D9 §2, PLAN §6 R2).
**Rejected:** a `Param(value, unit, source)` wrapper - every formula would read `RHO.value * CP.value`.

### D-0050 · `TimeFilter` lives in D2's grammar, D2 has its own `HolidayCalendar`

`TimeFilter`, `HolidayMode` and `_within` move to `core/tariffs/grammar.py`, re-exported from `tou_schedule` (closes D-0036). `grammar.py` declares an one-method `HolidayCalendar` protocol so D2 doesn't import D1. `months`/`weekdays` stay tuples (D2 §4, D1 §3).
**Rejected:** `HolidayCalendar` in `core/model.py` - HLD §5 lists what goes there.

### D-0051 · A step boundary is inclusive upward

`StepTable.index_for` takes the first step whose `upper_kw` the metric is strictly below, so 10,00 kW is in 10–15. Verified in effektstyring's `month.py` against the DSO's figures and a year of bills. No rounding first, `round(9.996, 2)` promotes a whole step (D2 §5.3).
**Rejected:** `≤` as D2 §5.3 first said - mis-bills every boundary in the household's favour, which is how you quietly lose money.

### D-0052 · The mean-top-n closed form needs a divisor and an infeasible case

`d × T − Σ(top d−1 others)` with `d = min(n, other_days + 1)`, 0 when the metric already exceeds the target, and `slack = max(feasible(T), feasible(metric_now))`. The original sketch disagreed with the bisection with fewer than `n` days, a month already over, and a day outside the top `n` (D2 §5.4, §5.6).
**Rejected:** always bisect - 20 metric evaluations on the hot path, and the closed form is what a household can check by hand.

### D-0053 · `schema.json` is enforced by a small stdlib validator

`presets/loader.py` interprets the keywords the schema uses (about a hundred lines) and adds the rules a schema can't express. `core/` has no third-party deps and `jsonschema` isn't in HA's set (D2 §2).
**Rejected:** `jsonschema` in CI only - a community preset from HACS would be unvalidated at load, which is the moment that matters.

### D-0054 · `verified: null` requires `assumed`

A preset version without a `verified` date is refused unless it says what's assumed. `no/tensio`'s next-year version (the current steps × 1,06, nothing published yet), `no/elvia`'s open step above 20 kW and `no/generic-top3`'s fees ship marked (D2 §6).
**Rejected:** ship next year only once real numbers exist - the benchmark year crosses new year and INV-52 would go untested until it matters.

### D-0055 · `auto` holds last period's step while the metric is `partial`

With fewer than `n` days `auto` defends the step containing `max(metric, last period's metric)`. Otherwise one 0,4 kW hour on the 1st makes `auto` defend the 0–2 kW step until the month's first real peak (D2 §5.5).
**Rejected:** `max(current, previous)` always, like `Linear` - the ratchet INV-11 exists to avoid.

### D-0056 · `marginal_cost` is measured from the metric-neutral point

It prices the fee difference with this window at `neutral + kw_over × weight`, `neutral` being the largest value that can't move the metric, so `marginal_cost(0)` is 0. A `ContractedPower(trip)` site prices at 0 here, the trip limit is precedence item 1 and D6 sees it via `limit_now_w` (D2 §5.7).
**Rejected:** add the projection to the signature - D5, D7 and D11 use the protocol too, and a curve that moves with an projection is harder to publish.

### D-0057 · Types D2 §4 named but didn't define

`Period(start, end, key)` and `Evaluator.period(now)`, `TariffVersion` and `TariffSpec` in `grammar.py`, `Ceiling.slack_kwh` in kWh as its name says, the free ride aims ε under `today_max` (effektstyring's `budget.py`), and `MonthRec` stores metric and version id but not the fee (D2 §3, §4).
**Rejected:** `bill` takes two bounds - D11 passes the same period to two bills and the key files them.

### D-0058 · A window that weighs nothing makes no day entry

A window weighing 0 is stored as `WindowRec` but creates no `DayRec`, and a day is rebuilt from its windows on every recording. Under `mean_top_n` a 0 kW entry would count in the divisor, and the rebuild makes late windows, duplicates and re-seeds idempotent (D2 §5.1).
**Rejected:** record zeros and ignore them in the metric - a real 0 kW day would look like an ineligible one.

### D-0059 · A period spanning two versions is billed pro rata

`bill` splits the period at each `valid_from`, prices the metric under each version's own table and weights the fees by each segment's share of the period. The level is classified on the version in force at the period's end, so a December bill computed in January isn't priced on January's table. Norwegian versions start on 1 January, so this only bites when a DSO changes mid-month. Affects D2 §5.10.
**Rejected:** pricing the whole period on the version in force at its end - simpler, but a mid-month change would bill a full month at the new price, which neither version says.

### D-0060 · `Mode`, `Urgency` and `ComfortState` live in `core/model.py`

D4 §3 puts them in `core/loads/base.py`, but `base.py` imports the gate and the gate needs the mode for rows 1-2 of D4 §5.10, which is a cycle. D6, D7 and D11 read them too. They sit next to `Demand` and `core/loads/base.py` re-exports them. `Urgency` is an `IntEnum` because the order is the point.
**Rejected:** keeping them in `base.py` and passing the gate the mode as a `str` - literal to D4 §3, but a `str` mode is the row-1 bug `StrEnum` exists to prevent.

### D-0061 · The per-load read/write vocabulary sits in `kinds/base.py`

`Role`, `Reads`, `Value`, `Write`, `Command`, `Hold`, `KindCtx` and friends are declared in `core/loads/kinds/base.py`, the gate's types in `core/loads/gate.py`, and `core/loads/base.py` re-exports both. The kinds and the gate both need the vocabulary and both sit below the `Load`, so it's declared at the bottom. `providers/profiles/` imports `Role` from here too. Affects D4 §3, §4.1, §4.5.
**Rejected:** a new `core/loads/vocabulary.py` - an obvious home, but a module D4 §3 doesn't draw.

### D-0062 · A store model holds no reads

`StoreModel` drops D4 §4.3's `level(reads)`: the device type reads the level and passes it to `required_kwh(level_now, …)` and `coast_hours(level_now, …)`. Which sensor a level comes from is the type's answer (floor, air or both), so a store that read it would make pure physics depend on the binding layer.
**Rejected:** keeping `level(reads)` and giving every store the sensor mode - copies one answer into four models, and D11's shadows would implement a method they can't answer.

### D-0063 · The tick contract threads the state, and `TypeLogic` is its half of `DeviceType`

`observe`, `apply`, `release` and `restore` take a `LoadState` and return a new one with their result. `Load` is frozen and the core is pure (INV-2), so the latches D4 §5.11 sets during a read have nowhere to go but a returned state. `TypeLogic` (`demand`, `latch`, `kind_ctx`) is the tick half of `DeviceType`, which breaks the import cycle between the `Load` and its type. Affects D4 §4.6, §5.1.
**Rejected:** a `Load` with mutable state, as the pyscript drivers had - the engine would no longer be a function of `(state, inputs)` and the backtest couldn't replay.

### D-0064 · `ApplyResult.action` gains `held_suppressed`

An eleventh action for a write the kind's own deadband swallowed (D4 §5.3: `|Δ| ≥ 2 A` or 60 s stale). It isn't `same`: the device holds 16 A and we decided 17, and the log line that explains why a grant didn't reach the charger has to say so. Affects D4 §4.1.
**Rejected:** reusing `same` with a different reason string - D8 and D9 switch on the action, and "already there" would be a false claim about the device.

### D-0065 · One settle window per kind, the longer of the two numbers

`GateState.verify_due` is both the read-back deadline (D4 §5.10 row 9) and the settle window row 5 holds an upward write inside. For `MODULATE` it's `max(settle_s, 30 s)`, 60 s in the reference house. A deficit measured inside our own write is our own write, so the longer window is the safe one. It costs one poll of latency on a deviation.
**Rejected:** a separate `settling_until` - two clocks to persist and keep in step, for a read-back 30 s earlier.

### D-0066 · The three gaps in D4 §6.1's tables

Room `other` takes the hall's pair (21 / 19 °C, priority 30), the covering defaults to `wood` (cap 27 °C) and the area to 10 m². INV-65 needs a default for every question. Wood is the conservative cap: a tiled floor held to 27 °C loses a degree, a wooden floor allowed 30 °C gets damaged.
**Rejected:** defaulting to `tile`, the first option - the wrong-on-wood default damages a floor, the wrong-on-tile one costs a degree.

### D-0067 · `ev` priority 10

D4 §6.2 gives the EV no priority. It goes below the floor loops' 30: a deferred kWh costs patience, not a cold room, so it's the first load the ladder trims and the only one a plan may stop outright.
**Rejected:** above the thermal loads because a departure is real - deadlines are D5's job (`deadline_fill`), and priority is only the tie-break among satisfiable loads (INV-1).

### D-0068 · A blunt reason buys past rows 6 and 7 as well

In `gate.decide()`, `command.blunt` passes the command interval and the dwell clocks like `urgent` does; row 3 still binds. Read literally, D4 §5.10 would let a 600 s politeness clock hold a main-fuse shed. A blunt reason is physical or contractual by definition (INV-36).
**Rejected:** relying on every kind to set `urgent` on a blunt command - makes the guarantee a property of four kinds instead of one gate.

### D-0070 · The holiday calendar lives in `core/pricing/holidays.py`

`CountryCalendar` wraps the `holidays` package inside `core/`, with the site's country and subdivision, the household's extra and removed days, a per-year cache and `NO_HOLIDAYS` as D1 §8's degradation. INV-2 forbids `homeassistant` under `core/`, not a pure third-party library, and its consumers (`TimeFilter.matches`, `day_type`) are deep in the composition. `holidays>=0.84` goes into `pyproject.toml` as well. Affects D1 §2, §3.
**Rejected:** a `providers/holidays.py` so `core/` imports only the standard library - an HA-facing adapter with no HA in it, injected through two layers.

### D-0071 · `same_weekday_profile` shifts the level, it doesn't scale it

The profile takes the median slot of each weekday and time-of-day bucket and adds one amount to every slot's energy component so the day's mean matches the last known day. A shift hits the mean exactly in `Decimal`, can't flip a negative hour's sign and keeps the day's absolute spread, which INV-8's hysteresis is measured in. Affects D1 §5.5.
**Rejected:** multiplying by `target / profile_mean` - keeps price ratios, but inverts a day with a negative mean and stretches spikes with the baseline.

### D-0072 · `cumulative_tier` adds a `tier` component, and may read the year

The selected step's price is an additive `tier` component, and `basis` picks month-to-date (default) or year-to-date. A modifier writes one component (INV-4), and Denmark's reduced electricity tax has a yearly threshold, which is why `PriceContext` carries `ytd_kwh_at` at all. The boundary belongs to the step above. Affects D1 §5.4.
**Rejected:** month-to-date only - leaves `ytd_kwh_at` unused and the LLD's own Danish example unexpressible.

### D-0073 · `day_type`'s fallback names a configured type

`DayType.fallback` is the key of one of the site's own day types (Tempo's `tempo_blue`), not a price. An unannounced day, or one with no configured rate, takes that type's rate. One rate per colour means the blue rate can't disagree with its own fallback. Affects D1 §5.4.
**Rejected:** a separate `fallback` rate - a second sub-form for a number already on screen.

### D-0080 · INV-3 admits one read-only response action

Nord Pool's core integration publishes no forecast attributes, only `get_prices_for_date`, registered `SupportsResponse.ONLY`. So `providers/prices/nordpool_action.py` may call it, and `test_single_writer.py` checks with an AST walk that every call there passes `return_response=True`. INV-3 exists for the write gate's rate limits and idempotency, which a price read can't bypass. Affects HLD §5, D9 §5.7.
**Rejected:** an own `pynordpool` client in a coordinator - keeps INV-3 literal, but holds a second client for prices the household's integration already has in memory, doubles the load on an endpoint congested on the hour, and adds a version pin that breaks against core's.

### D-0081 · Hand-written format fixtures live in `tests/fixtures/formats/` and name their source

Payloads written from upstream documentation (the HACS Nord Pool attributes, DST days, the response action's shape) go in `tests/fixtures/formats/`, each with a `source` key a test requires. `captured/` stays real dumps only. A DST day can't be captured on demand, and the reference house runs the core Nord Pool integration, so hand-written fixtures are unavoidable; they just mustn't pass as captured.
**Rejected:** installing the HACS integration in the reference house to capture it - a second price integration in a live install for a test file, and still no DST day.

### D-0082 · `MeterSource` is one `async sample(now) → MeterSample`

The protocol is `sample(now)` plus `entity_ids()`, not HLD §6.3's seven per-role getters. Seven getters could hand out readings from seven instants, which the window integral can't survive. `async` stays for the push sources to come, and `entity_ids()` is there because the runtime, not the source, subscribes (INV-3). Affects D3 §3, §4.
**Rejected:** seven getters assembled by the runtime - moves "one instant" out of the type system into every caller.

### D-0083 · The meter's own window start comes from `last_reset`, rounded to the second

`meter_window_start` is the meter-window entity's `last_reset`, rounded to the nearest second. The window meter compares it for equality, and HA's scheduling jitter (a few ms) would otherwise demote the anchor from `METER_WINDOW` forever. A window start sits on a 15- or 60-minute boundary, so rounding can't move it to another window. Affects D3 §4, §6.
**Rejected:** returning the runtime's own window start - always equal, which is the bug when the meter runs an hourly clock under a 15-minute window.

### D-0084 · `fetch_missing` and `RawStore` live in `providers/prices/base.py`

`fetch_missing` takes `PriceSource`s so it can't live in `core/` (INV-2), and it takes the site's `tz` explicitly since a provider mustn't read site settings behind the runtime's back. `RawStore` is a two-method protocol the D7 store satisfies. Scheduling (jitter, backoff) stays in `core/pricing/schedule.py`. Affects D1 §3.
**Rejected:** implementing the raw store here too - its schema, migrations and save policy are D7's.

### D-0085 · A provider scales from the unit the entity declares, on every read

`EntityReader` reads `unit_of_measurement` on every sample and scales by it (W/kW, kWh/Wh). An unknown unit is `UNAVAILABLE` with one WARNING. An integration update that moves W to kW is then simply correct on the next sample, instead of 1000× wrong until plausibility trips. Affects D3 §8.
**Rejected:** storing the unit at setup - breaks a working install until someone notices, and INV-17 says blindness freezes while a wrong number doesn't.

### D-0086 · `native_unit()` returns StrEnums; `carrier` and `direction` are instance attributes

`native_unit()` returns `EnergyUnit` and `Magnitude`, the StrEnums `to_major_per_kwh` already takes, not D1 §4's `Literal`s. `carrier` and `direction` vary per instance, since one `EntitySource` class serves both an electricity and a gas curve. Affects D1 §4.
**Rejected:** keeping the `Literal`s and converting at the boundary - two spellings of one closed vocabulary.

### D-0087 · An entity id is `FieldKind.TEXT`; no `MeterSource` registry yet

Schema fields naming an entity or a config entry are `FieldKind.TEXT` until the flow adds `FieldKind.ENTITY`. Meters get no registry: D3 §6's meter step is a fixed list of seven roles, not an open set, so there's nothing for a registry to render.
**Rejected:** adding `FieldKind.ENTITY` in `core/` now - one line, but only the flow consumes it.

### D-0088 · An `EntityFormat` is one `parse(state) → ParsedPrices`

An adapter returns intervals plus the currency, unit and magnitude it read, and `EntitySource` calls `normalise` once for every row. Several formats carry the unit in an attribute the user can change (HACS Nord Pool's `price_type`), so it's a property of the reading. `end` is optional: some rows publish only starts, and a slot's length is then the next start (INV-7). A `None` value is a hole, not a zero price. Affects D1 §2, §3.
**Rejected:** each adapter returning `RawSlot`s - thirteen copies of the currency check, unit factor, UTC conversion and dedup.

### D-0089 · `EventSource` gains `entity_ids()`; a silent entity announces nothing

The runtime can't subscribe to what it can't name, same as `MeterSource` (D-0082). `EntityEventSource` reads the state as the announcement and the attributes as its window (default: the local day, shifted by `day_offset`). An `off`/`unknown` state yields `[]`, not a revocation. Affects D1 §4, §5.6.
**Rejected:** treating `off` as revoking the last event - makes a stateless poll stateful, and `valid_until` already expires it.

### D-0090 · `storage.py` ships before the runtime

The store's sections, migrations and save throttle land on their own, with the runtime, triggers and lifecycle after. The store needs no engine, so D7 §9 10 and 11 test it against `hass` alone, and INV-14 is easy to get quietly wrong.
**Rejected:** building it with the runtime - one big diff where the throttle is a detail nobody reviews.

### D-0091 · `SiteStore` reads its own file; `Store` only writes it

`load()` reads `.storage/powerplan.<entry_id>` itself and validates the envelope. Unreadable JSON, or JSON with no envelope, is renamed to `.corrupt-<ts>`, the site starts empty with a WARNING, and the repair D7 §8 promises can be raised. `Store.async_load` would log at ERROR, raise a critical issue under `homeassistant` that names no integration, and return `None`, which looks like a first start. Affects D7 §2, §8.
**Rejected:** accepting HA's handling - powerplan would never learn its window was reset.

### D-0092 · Section migrators are registered in `storage.py`, and the store stamps `schema`

`@section_migrator(Section.X)` registers one function per section, and the store stamps each section's current schema integer as it writes, so no section reaches disk without it. The domains owning the sections are pure `core/` and can't import a store (INV-2). Affects D7 §2.
**Rejected:** one document-level migration per version - every domain's shape change would edit one shared function.

### D-0093 · The throttle is one period, armed by the first mark

A `mark_dirty` on a clean store arms one `async_call_later(save_period_s)`; it writes everything dirty and lapses, and the next mark arms the next period. So writes are never closer than the period and nothing waits longer than it (INV-14). `at_once` writes immediately; `flush()` cancels and writes. Affects D7 §2, §7.
**Rejected:** a cadence that keeps running while dirty - same writes in every test, plus a timer armed after the store goes clean.

### D-0094 · HA-side tests that aren't flows live in `tests/runtime/`

The store, and later the runtime's triggers and lifecycle, are neither flows nor pure core. Putting them in `tests/flows/` would make the directory's name a lie. Affects D9 §3.
**Rejected:** `tests/flows/` - no new directory, but it'd come to mean "anything that starts `hass`".

### D-0100 · No timezone literal in the integration

The site's zone is `hass.config.time_zone`. A market's clock (Nord Pool clears around 13:00 CET wherever the house is) is data: `providers/prices/markets.py` maps each bidding area to its clock and is the only module allowed an IANA zone name, which `test_no_timezone_literals.py` greps for. Every source with a publication time shows it under Advanced, defaulting to the area's. Affects D1 §2, §3, §4, §6.
**Rejected:** `MARKET_TZ = "Europe/Oslo"` in `nordpool_action.py` - one line and right for every Nord Pool area, but it doesn't say whose zone it is, and the next reader who needs the site's zone finds it one import away.

### D-0101 · Two format kinds in one registry; `action.py` owns the one action call

The Tibber and EnergyZero integrations publish only a response action, no entity to parse. `formats/base.py` gets `FormatKind` (`ATTRIBUTES`, `ACTION`) and an `ActionFormat` protocol, so the prices step still detects and pre-selects them from the registry. `providers/prices/action.py` holds the single `async_call`, keeping INV-3's allowlist short and `normalise` called in one place. Affects D1 §2, §3.
**Rejected:** plain `PriceSource`s outside the registry like `nordpool_action.py` - the flow would get a second, hand-written list of sources to switch on.

### D-0102 · A state-priced row prices the slot of `last_reported`, snapped to a configured grid

`nordpool_core` and `comed` publish only the current price as the state. `state_interval` makes one interval starting at `last_reported`, floored to `slot_minutes` (Advanced: 5/15/30/60, default 15 for Nord Pool, 60 for ComEd). A single reading says nothing about its own length, so configuration is the only honest source. `last_reported`, not `last_changed`, because two slots in a row can have the same price. Affects D1 §2.
**Rejected:** leaving the end unset for `normalise` to imply - a single interval has no next start, so it falls back to a hidden one-hour guess, which INV-7 forbids.

### D-0103 · A row that publishes only starts can't report a hole, and none is invented

For start-only rows (`energidataservice`, `entsoe`, `tge`, `pvpc`, `hourly_attributes`, `easyenergy_action`), a missing price widens the slot before it, since D1 §5.2 takes a slot's length from consecutive starts. Rows that publish bounds report real holes. Either way no price is invented and nothing becomes a zero. Affects D1 §2.
**Rejected:** inferring the slot length from the series' modal spacing - D1 §5.8 allows mixed 60- and 15-minute slots, and any single inferred resolution mislabels one of them.

### D-0104 · Hour-key rows take the local date from `dt_util.now()`

`pvpc` and `hourly_attributes` publish `<prefix>{HH}h` attributes with no date. The date is HA's local today (or tomorrow for the tomorrow prefix), and the intervals are naive local times that `normalise` localises (D1 §5.2). The 25-hour day's `_d` suffix gets `fold=1`. Affects D1 §2.
**Rejected:** a `timezone` field in each row's schema - a zone name in saved config goes stale when HA's zone changes.

### D-0105 · Amber's NEM second is snapped off the interval start

The NEM labels intervals by their end and opens them a second late (`04:00:01`-`04:30:00`). Taken literally, every slot is 29:59 long and a full day has 47 one-second holes. `formats/amber.py` zeroes the seconds. Affects D1 §2.
**Rejected:** computing the start from Amber's `duration` field - it's not documented to always be there, and snapping needs only the two timestamps every row has.

### D-0106 · `manual` publishes one slot per local day

`ManualSource` returns one slot spanning the whole local day (23, 24 or 25 h) at a flat price, unless `daily` overrides that date. Magnitude is configurable so a price can be typed in øre. D1 §2 says gas slots are daily, and `price_at`, `is_flat` and `spread` read a one-slot day correctly. Affects D1 §3.
**Rejected:** 96 identical quarter-hour slots - asserts a resolution the source doesn't have, for 96× the storage.

### D-0107 · The registry test reads D1 §2's table out of the LLD

`test_registry_table.py` parses the format table from `design/lld/D1-pricing.md` and asserts, per row, a registered adapter with that key and platform and a fixture, and that nothing is registered that §2 doesn't list. The failure that actually happens is a row added to the design and never built. D1 §2's key and platform columns must stay backticked.
**Rejected:** a literal roster in the test - a third copy of the table, and the one updated with the code, so the LLD is the one that drifts.

### D-0110 · The presets ship before the benchmark houses

"Presets + benchmark houses" is split: the ten remaining preset files with a golden each first, the `ContractedPower` wiring and the six D9 §5.9 houses after. The presets depend on D2 alone. The houses need `nl_pv`, `fi_linear` and `es_contracted` to have a tariff to run on.
**Rejected:** shipping them together - proving each preset against a simulated year is a stronger claim than a golden, but it sequences the data after the thing that consumes it.

### D-0111 · A preset declares its market's zone as `tz`

`schema.json` gets an optional preset-level IANA `tz`, validated on load, and every shipped preset with a country carries it. Ellevio's 22:00-06:00 or 2.0TD's P1 are the market's clock, not the site's; a Spanish flat managed from Oslo has a Norwegian HA and a Spanish tariff. Affects D2 §6.
**Rejected:** deriving the zone from `country` - the US and Australia span several zones. Putting `tz` on each version - a DSO doesn't change continent between price lists.

### D-0112 · The ES preset's two potencias differ

`es/2_0td` ships 4.6 kW in P1 and 5.75 kW in P2, and D2 §6's default row says so (and gains NL's 17.25 kW). D2 §9 12 asserts `limit_now_w` flips at 08:00 on the shipped file; with the same number on both sides there's nothing to flip. A higher valle power is the usual 2.0TD setup.
**Rejected:** keeping 4.6/4.6 and testing the flip on an inline spec - the test exists to catch transcription errors in the shipped file.

### D-0113 · A shipped preset's numbers may be a default the flow offers

`nl/connection`'s 17.25 kW, `es/2_0td`'s potencias and `fi/energiavirasto-2026`'s 2.50 EUR/kW are marked `assumed` as defaults the flow offers, separate from the published structure around them, which is verified. The household reads its own periods and a default power it's expected to change.
**Rejected:** shipping them with no numbers - the schema requires them, and a preset that can't load can't show up in the select.

### D-0114 · Three tariff-model gaps the presets found, and how each ships anyway

| Gap | Where | Shipped as |
|---|---|---|
| Seasonal pricing and eligible hours (US summer/winter demand rates) | `us/aps-saver-choice-max`, `us/srp-e27` | `eligible.months` covers May-October; winter steers on price alone (HLD §3's degradation) |
| No per-day `price_period_unit` (Ausgrid's c/kVA/day) | `au/ausgrid-ea116` | converted to a year; month length averages out, a few % off per month |
| No kVA demand charge | `au/ausgrid-ea116` | read as kW, exact at pf 1.0 |

Each file says in its `assumed` what's missing. Each gap would be a field that changes what every existing preset means, so the model isn't widened here. Which half-hour matters is right in all three, and that's what steering uses; only the reported fee drifts (INV-68).
**Rejected:** applying the summer version year-round - SRP's winter peak hours differ, so it would shed at the wrong times.

### D-0120 · The site timezone is the environment's

The site zone is `hass.config.time_zone`, stored with `timezone_source` at creation. A `timezone` step appears only when HA's setting is missing or unknown to tzdata. No flow module contains an IANA key, which `test_no_timezone_literals.py` greps for. A market's publication zone stays data on the price source. Affects D8 §4, §5.1.
**Rejected:** asking on the name step with HA's zone as default - two sources of truth for one clock is how a window boundary and a `TimeFilter` end up an hour apart.

### D-0121 · `FieldKind.ENTITY` is the only new member

D-0087 owed it and D8 renders it as an `EntitySelector`. No `DEVICE`, `AREA`, `TIMEZONE` or `CONFIG_ENTRY`: the device pick, the timezone step and the meter's roles are hand-written steps with filters `Field` can't express. Affects D1 §4.
**Rejected:** adding all four so the enum looks complete - members nothing produces can't be checked.

### D-0122 · The entry's unique id is the import register's platform unique id

`unique_id` is `meter:<platform>:<registry unique id>` of the import register (or the grid-power sensor without one), and `site:<flow id>` on the price-only path. INV-50 wants something the household can't rename; an entity id can be renamed, the platform's unique id (the meter serial) can't. Affects D8 §2.
**Rejected:** the entity id - stable only as long as nobody renames it.

### D-0123 · Money crosses `entry.data` as a decimal string, at any depth

`MONEY` fields and any `Decimal` default are stored as `str(Decimal)`, and `jsonable` converts nested ones too. orjson refuses a `Decimal`, and a float turns Tensio's 0.3604 into something that isn't. Affects D8 §4.
**Rejected:** floats - invisible until a month is summed into a bill and compared with an invoice, which is exactly what D11 does.

### D-0124 · The fuse list runs to 400 A

D3 §6's list stopped at 125 A while its own US default is 200 A. The select now offers 16-400 A, matching D3 §5.1's validation band.
**Rejected:** a free-text box above 125 A - every value it could take is a standard rating anyway.

### D-0125 · Norway defaults to the IT system, and the review states the kW

`default_system("NO")` is `IT_230`. Every answer needs a default (HLD §7.9), and IT and TN differ by ~1.74× in watts per amp, too much to hide, so the review states the connection in kW and the field help says how to tell them apart. A wrong answer shows on the review, not as a ceiling 74 % off for a month.
**Rejected:** `TN_400`, the newer stock - but older IT houses are where capacity tariffs hurt most, and the review catches either.

### D-0126 · A modifier is pre-ticked only if every required option has a default

The prices step pre-ticks a country's recommended modifiers except those with a required field and no default. For Norway that's VAT; the grid energy charge comes from the chosen tariff preset as a `tou_schedule` with `source: <preset id>`. Pre-ticking a levy or time-of-use table with no numbers would ship an unsourced price. Affects D8 §5.1.
**Rejected:** tariff step before prices so the preset's components show pre-ticked - D8 §5.1 fixes the order and the review shows the merge either way.

### D-0127 · The price-only path skips the tariff step and gets `NoPeak`

With no meter there's no metric to bill, so on `price_only` the flow skips meter and tariff and stores the `no_peak` preset (HLD §4). Affects D8 §5.1.
**Rejected:** asking for the tariff anyway - stores a ceiling nothing can defend; adding a meter later is a reconfigure.

### D-0128 · The entry holds the preset's identity, not a copy of its model

`entry.data["tariff"]` holds the preset id, file, name, version ids, the chosen version, the rendered description, target and risk. The copy INV-66 relies on is the site store's (D2 §8); the identity lets it be checked and `preset_outdated` raised. Affects D8 §4.
**Rejected:** keeping a `grammar_copy` in the entry - two copies in two shapes, and only the store's is read.

### D-0129 · Advanced is a collapsed `section`; back is `last_step=False` plus sticky answers

Advanced fields sit in a collapsed `section("advanced")` marked `vol.Optional(default={})`, so defaults arrive unopened. `show_advanced_options` is deprecated in 2026.9 and logs a warning naming the integration. The eight notification categories that default to off go in the section too. HA has no generic back, so every step but the review passes `last_step=False` and re-renders with what was answered. Affects D8 §5.1, §5.4.
**Rejected:** `show_advanced_options` until it's removed - deprecated and warns. All eleven notification selects abreast - the three that matter get lost.

### D-0130 · The `Plan`'s four questions are methods on the type

`Plan` and friends live in `core/model.py` with `cap_w`, `desired_state_at`, `idle_seconds_from` and `next_active` as methods; `core/strategies/plan.py` re-exports them and adds `build_plan` and `inputs_digest`. D6 and D8 read a plan without importing D5, as with the curve statistics (D-0030). Affects D5 §3.
**Rejected:** free functions in `plan.py` - every consumer would import D5 for arithmetic over fields it can already see.

### D-0131 · `Desired` moves to `core/model.py`; `DesiredState = Desired | SetpointDelta`

`PlanSlot.desired_state` is `Desired` (`comfort | shed`, for MODE) or a `SetpointDelta` in kelvin (for SETPOINT), so the enum moves below `core/loads/`, as D-0060 did for `Demand`'s types. `from .kinds.base import Desired` still works. Affects D5 §4.
**Rejected:** a dataclass with an optional option and an optional delta - a shape neither LLD draws, and two fields to check where a union dispatches on `isinstance`.

### D-0132 · `LoadView`, `Curves`, `Forecasts` and `CeilingSource` are declared in `context.py`

D5 is the first consumer of each. `LoadView.of(load, demand, …)` builds the projection. `CeilingSource` is a two-method view of the tariff, so D5 reads the ceiling and eligible windows and nothing else, and the real evaluator satisfies it in tests. Affects D5 §4, D6 §4.
**Rejected:** `core/model.py` - `LoadView` projects a `Load` and `Forecasts` is D10's surface, so the model would import domains it sits below.

### D-0133 · `plan_all` lives in `base.py`

The site walk sits next to the registry it dispatches through; `context.py` can't import `base.py` without a cycle. Re-exported from `core/strategies`. Affects D5 §3.
**Rejected:** a new `site.py` - a module D5 §3 doesn't draw.

### D-0134 · `Plan` keeps §4's fields where §3 spells them as methods

`cost_estimate`, `confidence`, `coverage`, `covered`, `planned_kwh` and `required_kwh` are fields. D5 §3 and §4 disagreed; §4 is what §7 persists, and `build_plan` computes them once so no two strategies disagree about a plan's cost. Affects D5 §3.
**Rejected:** methods derived from the slots on every call - a restored plan has slot prices as old as the plan.

### D-0135 · `should_adopt` takes the curve and the zone; stale doubles once

`should_adopt(old, new, policy, *, curve, tz, now, inputs_changed, stale)`. The threshold is a fraction of the local day's spread (INV-8), which needs the curve and the zone, and "doubled when stale" is applied once, not by both the policy and the caller. Affects D5 §3, §5.9.
**Rejected:** a pre-computed threshold passed in - every caller would own INV-8's arithmetic.

### D-0136 · The inputs hash covers demand and knobs, never prices

`inputs_digest` covers strategy, mode, deadline, `max_w`, `min_w`, parameters and presence; the requirement is compared with §5.9's ±10 % rule. Prices in the hash would change it on every fetch, and a changed input adopts unconditionally, so float noise on a flat Norgespris night would re-plan every quarter hour (INV-32). A materially changed curve is what the hysteresis measures, in money. Affects D5 §5.9.
**Rejected:** hashing prices rounded to the minor unit - one øre on one slot would still force an adoption, and the rounding is a hidden second threshold.

### D-0137 · A block is filled by spreading, not front-loading

With `min_block_min`, a block's share of the requirement is spread over its slots by capacity; only extension slots fill to capacity. Front-loading would cover a small requirement in the first slot and break the minimum run the rule exists for. In `spread` the share is not raised to `min_w`, which is why `fill` is the default for loads with a power floor. Affects D5 §5.3, §5.9.
**Rejected:** filling from the block's start - cheapest inside a block, but it breaks the block length D5 §9 2 asserts.

### D-0138 · Which demand gets `urgent`, and what an empty plan means

`PlanMode.NONE` for an unknown requirement and for `always`; `URGENT` for `price_sensitive = False` outside `force` (min SoC, legionella, a comfort violation); `FORCE` under force. `NONE`, `URGENT` and an empty plan all mean `cap_w = None`: the allocator runs the load against the ceiling, where precedence lives (INV-1). Affects D5 §4, §8.
**Rejected:** planning urgent demand at `max_w` from now - a plan asserting a grant is the allocator's job.

### D-0139 · `ReplanTrigger`, and which triggers skip the rate limit

The seven triggers are a `StrEnum`; `replan_due()` allows one replan per load per 60 s except for `force`, `service` and `startup`. A switch the household flicked shouldn't wait a minute. Affects D5 §5.9.
**Rejected:** rate-limiting everything - a "charge now" that does nothing for a minute reads as broken.

### D-0140 · The executor ships before the runtime

`writegate.py` depends only on the pure gate and `hass`, and exposes what the runtime will call: `async_apply`, `async_release`, `async_release_all`, `cancel`, `track`/`untrack`, `budget`. Building it against the pure gate proves the split (PLAN §7 dec. 5) and settles `blocking=True`, the read-back timer and the `hass.states` rule in one file. D4 §5.10's four report-backs fix its shape.
**Rejected:** waiting for the runtime - the API would be designed with the runtime in view, but D4 §5.10 already names it.

### D-0141 · The read-back reads through an injected `StateReader`

`WriteGate(hass, read_state=…)`: only `writegate.py` may write and only `runtime.py` and `providers/` may read `hass.states` (INV-3). The read-back is a read and the compare is the gate's, so the reader is injected, and provider scaling (D-0085) isn't duplicated. Affects D4 §5.10.
**Rejected:** allowlisting `writegate.py` for `hass.states.get` - one line, but the second exemption is what makes a rule negotiable.

### D-0142 · `DeviceCall`, and `WriteTarget.call_for()`

D4 §4.5's `ServiceCall` ships as `DeviceCall(domain, service, entity_id, data)`, since `homeassistant.core.ServiceCall` owns the name. The executor needs one method of a profile, `call_for(write) → DeviceCall | None`; an unbound role answers `None`. Affects D4 §4.5, §5.10.
**Rejected:** the LLD's name with an import alias - an alias in every profile, one careless import from a confusing type error.

### D-0143 · A timeout escalates on the executor's own transient clock

On `TimeoutError` the grace runs from the transient clock the executor last reported for that load, not only the one on the decision. `decide()` clears `transient_since` as soon as the entity reads available, so a device with healthy entities and hanging writes would never reach `unhealthy`. Only the executor sees a call that never returned. Affects D4 §5.10, §8.
**Rejected:** escalating only on the decision's clock - a hung transport would never count a failure, raise a repair or notify.

### D-0144 · A write that wasn't confirmed leaves no settle window

Both failure paths clear `verify_due` and arm no read-back. D4 §8 retries a refused write as `urgent`, and row 5 would otherwise hold that retry inside the settle window of a write that never landed. The window exists to stop us reacting to our own write; a write that didn't happen has nothing to settle. Affects D4 §8.
**Rejected:** arming the read-back after a timeout anyway - the next tick reads the entity regardless, and the settle window would hold the retry.

### D-0145 · The executor takes a `Decision` and hands back a `GateState`

`async_apply` takes `Actuation(load_id, name, target, cfg, decision)` and returns an `Outcome` whose `gate` the runtime folds into `LoadState.gate` (or receives through `on_state` for the async read-back). `Decision` is the one pure object with both the command and the gate state, and the executor's outcome is a state change.
**Rejected:** taking the `ApplyResult` - it has no `GateState`, so the executor would need the whole `LoadState` to report one write.

### D-0146 · The site's transport buckets live in the executor

`WriteGate.budget` is the site's `TransportBudget`, read into each tick's `LoadCtx`. It's the one piece of gate state that's per site, not per load, and it has to count writes the engine doesn't drive, like releases at unload (INV-58). Affects D4 §5.10.
**Rejected:** the engine's own state - it would need telling about every out-of-band write.

### D-0147 · A release is a registered plan, so unload needs no engine

`track(load_id, plan)` registers a callable that returns the release `Actuation` for that load from the pure `load.release(state, ctx)`. `async_release(load_id)` performs one, `async_release_all()` all of them. The lifecycle releases at setup, at the site switch and at unload, none of which the engine drives, and the decision still has to be the pure one. Affects D4 §5.10.
**Rejected:** the runtime computing every release and calling `async_apply` - "release everything" becomes a loop written in two places, which is how a shed survives an unload (INV-26).

### D-0148 · A command is atomic: an unaddressable role sends nothing

If any write in a `Command` has no bound entity, nothing is sent and the load reports `failed`, naming the role. A transport that dies mid-command reports what went out in `Outcome.calls`. Stopping a charger is "switch off, then 0 A", and half of that is a state nobody designed. Affects D4 §8.
**Rejected:** sending what can be addressed - a charger left enabled at 0 A, or disabled with 32 A armed, is a state the next tick reads as fact (INV-22).

### D-0150 · `DeviceView` has three builders, and a capture is one of them

`from_hass(hass, device_id)` reads the registries, `from_states(hass, entity_ids)` reads named entities for the tick, and `from_dump(document)` reads what `tools/capture_fixture.py` wrote. All are production code, so D9 §9 7's round trip proves the house's entities match, not that a test loader agrees with a profile. A capture carries no platform, so profiles also match on entity shapes (D4 §5.9).
**Rejected:** a test-only dump loader - the flow needs the same view before anything is bound, and two loaders drift.

### D-0151 · A `RoleBinding` carries the range it read, and whether it may be written

`RoleBinding` gets `step`, `min_value`, `max_value` and `writable`. A write is unscaled, floored to `step` and clamped; an unwritable binding answers `call_for` with `None`. The range is read at match time and used on every tick, and the subentry has to store it (INV-66). Affects D4 §4.5.
**Rejected:** leaving quantising to the control kind - the kind's step is physics (whole amps on the pilot signal), the entity's is the interface, and a refused write is measured against the entity's.

### D-0152 · `MatchResult` says which profile made it and which required role is missing

`MatchResult` gets `profile` and `missing: tuple[Role, ...]`, plus `claimed` (`confidence > 0`). `registry.match(view)` returns claimed matches ranked by confidence, then key. The flow renders the missing roles itself rather than parsing prose. Affects D4 §4.5, §5.9.
**Rejected:** a mapping from profile key to match - a match travels alone into goldens and the review.

### D-0153 · A `Provision` names an entity, because some have no role

`Provision(entity_id, value, reason, role=None, scaled=False)`, and `provisions(view)`. `easee_ble` insists on `select.*_bluetooth_mode = always_on`, since on `button_press` the Bluetooth link only works briefly after someone presses the charger and the control path disappears silently. powerplan never steers it, so it gets no role. Affects D4 §2, §4.5.
**Rejected:** a `TRANSPORT_MODE` role - a role is something powerplan reads or commands on purpose.

### D-0154 · `Quirks` is a whole row of the §5.10 table, and its numbers are floors

`Quirks` gets `min_interval_s`, `tolerance`, `statuses` and `forgets_limit_on_link_loss`. `gate_config(kind)` raises the kind's config to the profile's floors with `max`. `easee_ble`'s 30 s read-back is a fact about the radio; as a floor, `Modulate`'s 60 s settle still wins (D-0065). Affects D4 §4.5, §5.10.
**Rejected:** the profile returning a whole `GateConfig` - it'd have to know which kind it serves.

### D-0155 · Link loss is an unreadable role, not a forgotten memory

While `easee_ble`'s status is `LINK_DOWN`, `CURRENT_SET` and `POWER` read `available = False` with no reading, even if the entities hold their last value. powerplan decides against the entity (INV-22), and during a link loss the charger may have fallen back to its own 32 A; the value is unvouched-for. The reconnect re-arms from scratch. Affects D4 §5.11.
**Rejected:** clearing `GateState.last_value` from the profile - reaches into the pure gate and suppresses the deviation log a lost write shows up in.

### D-0156 · A profile returns the whole `Reads` bundle

`read(role, states) -> Reading` ships as `BoundDevice.reads(view, now) -> Reads`: one frozen bundle at one instant, including statuses, options and switch states, which aren't `Reading`s. It also lets the link-loss rule be a statement about the bundle. Affects D4 §4.5.
**Rejected:** per-role reads assembled by the runtime - the link-loss rule would become a conditional on the profile key in `runtime.py`.

### D-0157 · A profile matches; a bound device writes

`DeviceProfile.match(view)` and `bind(bindings) -> BoundDevice`. The `BoundDevice` is the executor's `WriteTarget`, holding `call_for` and `reads`. A registered profile can't carry one device's entity ids, and bindings live in the subentry (INV-66). `easee_ble` adds `EaseeBleDevice` for the link-loss rule. Affects D4 §4.5.
**Rejected:** a profile instance per load - `match()` would become a classmethod and the split would happen anyway, less visibly.

### D-0158 · A whole-number device value is sent as an integer

`number.set_value` and `climate.set_temperature` carry `int(value)` when the quantised result is integral: `{"value": 16}`, not `16.0`. Same call to HA, clearer logs and goldens; a 0.5 A step or a 0.1 °C setpoint still sends a float.
**Rejected:** always a float - `15.0 A` in a log invites the question whether something rounded.

### D-0160 · `LoadView` gains the fields D6 needs and D5 ignores

`LoadView` gets `thermostatic`, `sheddable`, `min_on_s`, `phase_names`, `phases`, `quantiser` and `quantise()`, filled from the materialised params (INV-66) and the kind's dwell. D6 needs each by name: a thermostatic inverter drawing 23 W doesn't reserve 3 kW, a heat pump isn't sheddable below stage 4, stickiness needs `min_on_s`, phases turn amps into watts. A vetoed stop is charged the floor's watts (D6 §9 23). Affects D5 §4, D6 §4.
**Rejected:** a D6-local wrapper around `LoadView` - two projections per load per tick where the LLDs draw one.

### D-0161 · `budget()` takes a `Baseline` before it uses one

`Baseline` is a protocol in `core/allocation/budget.py` and `budget()` accepts it where D6 §3 puts it, reporting `projection_source = "smooth"` until D10's baseline arrives. The σ floor is implemented now: it stops a forecast shrinking the reserve to its minimum (INV-62). The engine calls this signature, so it's fixed early. Affects D6 §2, §5.1.
**Rejected:** adding the parameter later - a signature change rippling through the engine and the benchmark runner.

### D-0162 · `allocate(ctx, constraints, cfg, state)`: one frozen tick bundle

D6 §3's eleven positional parameters become `AllocCtx` (`now`, `meter`, `budget`, `electrical`, `loads`, `plans`, `views`, `previous`, `stage`, `blunt`, `frozen`, `hard`, `marginal_cost`). §3's list missed the meter snapshot, the per-load controlled views and last tick's grants, and `Constraint.prepare` already needs an `AllocCtx`. `Demand` rides on its `LoadView`. Affects D6 §3.
**Rejected:** fourteen arguments on every tick, with constraints reading a separately built context that could disagree.

### D-0163 · `proportional_trim` returns the grants; the report is the caller's

The trim returns `(grants, freed_w)` and the allocator derives `trimmed`; `Ladder.update` takes the `Budget` instead of five loose numbers. `AllocReport` is frozen, so nothing accumulates into it in place. Affects D6 §3.
**Rejected:** a mutable report draft through the trim and the walk - two shapes of the report that can disagree (INV-40).

### D-0164 · A load is judged against the allowance less what the loads decided before it hold

The walk's availability is `P_allow − uncontrolled_w − Σ reserved(loads decided so far)`. Read literally, D6 §5.2 judged a high-priority load against the reservation of a lower-priority load the walk is about to trim: a 3 kW tank denied because a 4.6 kW charger still runs. Single-load cases come out the same. The uncontrolled term is explicit because the reserve covers its deviation, not its level. Affects D6 §5.2, §5.3.
**Rejected:** §5.2 as written - priority would depend on what lower loads happen to hold.

### D-0165 · A `Constraint` declares its own `shed_reason`

The protocol carries `shed_reason: ClassVar[ShedReason]`; a load a constraint took to zero is shed for that reason. A mapping table in the walk would be a conditional per constraint kind, and new constraints add a line of their own instead. Affects D6 §2.
**Rejected:** deriving it from `scope` - `site` covers both the fuse and a DSO event.

### D-0166 · A breached circuit or phase re-decides its members; a breached site limit doesn't

`post()` returns `Violation`s and the walk applies stage 4 to a blunt violation's members only, with stage 4's exemptions. The site limits return none: a site breach is already a blunt ladder reason reaching every load, and a contracted-power trip needs the ladder's tolerance judgement (D2 §5.8). Affects D6 §5.8.
**Rejected:** every constraint reporting and the walk shedding the union - stage 4 twice, the second time without exemptions.

### D-0167 · A sub-metered circuit and a phase give the asking load its own draw back

`CircuitLimit.cap_w = fuse − (sub_meter − own draw) − unmetered`; `PhaseLimit.cap_w = headroom_a × w_per_amp + own draw`. Both readings include the asking load, so a charger at 16 A on a 32 A circuit would otherwise be offered only the remaining 16 A every tick and walk itself down. Affects D6 §5.8.
**Rejected:** subtracting the sub-meter reading whole - a ratchet to nothing for a load already inside its fuse.

### D-0168 · `measured_w(view)`: unmeasured is not zero

`measured_w(view)` is D3's `controlled_power` precedence (commanded value while settling, INV-18) without its `0.0` fallback: `None` when nothing knows. An unmetered thermostatic load reserves its rated power; one measured at zero reserves the margin. The fallback is right for σ and wrong here.
**Rejected:** checking `view.measured_w is None` at each call site - D3's rule restated three times, and the settling case is the one a restatement gets wrong.

### D-0169 · A relay still closed keeps its reservation after it's shed

A shed on/off load still drawing above `ON_W` reserves its nameplate, so `p_free_w` doesn't count its watts as free yet. The trim does count them as freed: the relay will open. Otherwise a lower load could be granted the same 3 kW in the same tick. Affects D6 §5.2.
**Rejected:** a shed load reserving nothing at once - the same watts go to two loads.

### D-0170 · Accounting's modules and unit tests land before its scenarios

D3's `loads.py`, all of D11 §3 and their unit tests ship first. The `savings_vs_twin` and `observe_calibration` scenarios need D9's runner and follow with it. D11 is the number people will quote (PLAN §6 R10), so its arithmetic gets tested against the simulators as early as possible, and four other parts read its API.
**Rejected:** waiting to ship it whole - `savings_vs_twin` is the evidence for the shadow model, but it's a runner-wiring job once `close_slot` exists.

### D-0171 · `LoadMeterState` is frozen, with a tuple of closed slots

Same reason as `WindowState` (D-0021): it crosses into D7's store, and one frozen object can't be saved with a new anchor beside an old pending list. Both share the `meter` section. Affects D3 §4, §5.12.
**Rejected:** a mutable state as D3 §4 drew it - less `replace` noise, but a half-saved state becomes representable.

### D-0172 · `sample()` returns nothing; `closed()` and `ack()` are the seam

Nothing reads a load meter per tick: D11 asks once per closed price slot. So `sample()` returns `None`, and `closed()`/`ack(upto_utc)` hand over slots. A slot is kept until D11 has recorded it, as a window is kept until D2 has. Affects D3 §5.12.
**Rejected:** returning closed slots from `sample()` - invites consuming without acknowledging.

### D-0173 · A slot-length change is adopted at a boundary both lengths share

The next boundary when the slot shortens, the next boundary of the longer length when it lengthens. Applied literally, 15 → 60 at 10:15 opens a slot at 10:00 and bills its first quarter hour twice. Affects D3 §5.12.
**Rejected:** opening the longer slot at once - it'd be misaligned with every price slot after it.

### D-0174 · The plug-in shadow takes `required_kwh` as it arrives

D11 §5.3 divided `required_kwh` by `charge_eff`, but `EnergyStore.required_kwh` already returns kWh from the wall. Dividing again overstates the counterfactual by 11 % at 0.90 on the house's largest load; D11 §9 5's own numbers (30 kWh at 11 kW, 17:00-19:44) agree. Affects D11 §5.3.
**Rejected:** reading `required_kwh` as energy into the battery - INV-69 means the same convention as the real load.

### D-0175 · A slot the curve doesn't cover is priced at zero and marked

`slot_price` returns zero with `ESTIMATED` for a slot the curve lacks, and it's queued for its one re-price. Zero is the one number that's certainly not a guess, and `estimated_share` shows the household an hour is missing. Affects D11 §5.2, §8.
**Rejected:** carrying the nearest known price forward - invents a number and presents it as priced (INV-5).

### D-0176 · Calibration lives outside the month; the site's confidence counts material loads

`AccountingState.calibration[load_id]` holds the trailing seven days of observe slots and a lifetime `observe_days`, outside the month records so a rollover doesn't reset them. The site's confidence is the worst among loads with at least 10 % of the site's `|savings|`, `none` if no load reaches that. Affects D11 §4, §5.5.
**Rejected:** a savings-weighted average - the average of `ok` and `low` isn't a state.

### D-0177 · A bang-bang shadow is integrated in one-minute steps

`ThermostatShadow` steps its store per minute inside the price slot. One step per slot can't produce an on-fraction: a 1.6 kW cable in a 0.55 kWh/K slab overshoots a 1 K band by 2 K in an hour. A 20-load month is still microseconds. Affects D11 §5.3.
**Rejected:** an analytic duty cycle - drops the store, and a slab below its band draws far more than steady state.

### D-0178 · The observe anchor lands once per local day, not per slot

A bang-bang shadow sits centred on its target while a real thermostat sits about half a band below it. Re-anchored every slot, the shadow re-heats that offset each slot: calibration error 1.16 against `tests/sim/slab.py`, versus 0.004 anchored daily. The error gates `savings_confidence`, so per-slot anchoring would read `low` on every thermal load. Affects D11 §5.3, §5.5.
**Rejected:** crediting the stored-energy change each anchor implies - a priced signed correction per slot, for the same error.

### D-0179 · The counterfactual bill is priced before the actual

`Evaluator.bill` always sets `last_bill`, which D7 persists as the site's bill, so `_close_window` bills the counterfactual first and the real history second. Affects D11 §5.1, §5.6, D2 §5.9.
**Rejected:** restoring `last_bill` afterwards or a side-effect-free `bill` - reaches into D2, or changes its signature for one caller.

### D-0180 · A role may be bound to an attribute

`RoleBinding.attribute`: a `climate` entity binds `SETPOINT` to `temperature` and `TEMP` to `current_temperature`. A climate entity's state is `heat` or `off`, so without this every thermostat's setpoint could be written and never read back (INV-22). Affects D4 §4.5, §5.9.
**Rejected:** a climate-specific `BoundDevice` - the domain leaks back into the layers above.

### D-0181 · `call_for_provision`: the cold path's own addressing

`BoundDevice.call_for_provision(provision)` sends a provision on a role through that role's binding (scaled, quantised, clamped) and one on an entity nothing steers as it stands. Without it, nothing could set the Easee's Bluetooth mode. Affects D4 §4.5.
**Rejected:** the runtime building the call - the ×10 scaling would live in two places.

### D-0182 · The `StateReader` answers in powerplan's units

The injected read-back reader (D-0141) returns a role's value through the load's bindings, from the attribute where one is named. `verify()` compares with `GateState.last_value`, which is in degrees; a `0.1 °C` entity counts tenths, and a raw reader would log a deviation on every landed write because 210 isn't 21.0.
**Rejected:** comparing in device units - the pure gate would hold a number whose meaning depends on an entity it can't see, and D4 §5.10's tolerances are in powerplan's units.

### D-0183 · A `MatchResult` carries the suggested kind and the capabilities

`suggested_kind` (`mode` where the device has an operation-mode select, else `setpoint`) and `capabilities` (bound role names plus climate extras like `cool` and `sensor_mode`), passed to `QCtx.capabilities`. Which kind steers a thermal load is a property of the device (D4 §5.5), and the flow renders from the registry. Affects D4 §4.5, §5.9.
**Rejected:** the flow deriving the kind from the bindings - puts §5.5's rule in the flow where a profile can't override it.

### D-0184 · A generic profile adds no gate floors, and its transport is configuration

The generic profiles' quirks are all zero, so `gate_config(kind)` is the kind's own row of D4 §5.10. The radio is the one thing they can't read off entities (the same Z-TRM is `zwave_js` in one house and MQTT in another), and the site's token bucket needs it, so `quirks_for(cfg.transport)` uses the transport the flow recorded. Affects D4 §5.9.
**Rejected:** guessing from the entity platform - a capture has no platform, bridges are spelled differently, and a wrong guess silently changes a site-wide budget.

### D-0185 · The generic confidence band, capped at 0.75

`generic_climate` starts at 0.6 and adds 0.05 per control capability (mode select, eco setpoint, floor minimum), up to 0.75. `generic_number` is 0.6 with an enable switch, 0.5 without; `generic_switch` 0.4. The cap keeps generic evidence below any specific signature (`easee_ble` is 0.80). Affects D4 §5.9.
**Rejected:** a flat 0.6 - a Heatit and a bare `generic_thermostat` would tie.

### D-0186 · `provisions(view, cfg)`: the device resolves entities, the subentry supplies numbers

`generic_climate` reads `floor_min_limit_c` (falling back to `floor_c`), `eco_setpoint_c` and `swing_k` from `LoadConfig.params`; no config, no provisions. A thermostat's hardware floor is the questionnaire's comfort floor (INV-64), which nothing on the device knows (INV-27). Affects D4 §4.5, §5.9.
**Rejected:** keyword arguments for the three numbers - one keyword per device type.

### D-0187 · A generic profile declines what a more specific one owns

`generic_switch` returns 0 for a device that also has a `climate` entity or a `number` in A or W. The Z-TRM and the ESPHome heat pump both have a switch and a power sensor; steered as plain switches they'd lose their own regulation (INV-64), and a heat pump's mains switch is never actuated (INV-29). Affects D4 §5.9.
**Rejected:** claiming at 0.4 and letting ranking sort it out - most people accept the first suggestion.

### D-0188 · `TEMP` is the climate entity's; `TEMP_FLOOR` falls back to it in floor mode

`TEMP` binds to `current_temperature`. `TEMP_FLOOR` binds to a `*floor*` temperature sensor if one exists, else, when `sensor_mode` says `floor` or `both`, to the same `current_temperature`. The Z-TRM in F-mode publishes the slab as its current temperature and has no floor-sensor entity. `air` is not floor evidence. Affects D4 §5.9.
**Rejected:** leaving `TEMP_FLOOR` unbound for the type to fall back - the same fallback in air mode would call a room temperature a slab.

### D-0189 · A quantised value is rounded to six decimals before it's sent

A 0.1 step turns 21.0 into 21.000000000000004 through `quantise_down`. Six decimals is far below any device step, so it can't move a value to another step, and D-0158's integer path then works for 0.1 °C thermostats too.
**Rejected:** quantising in integer step counts - the step is itself a float, so multiplying back reintroduces the dust.

### D-0190 · `NO_HOLIDAYS` is D5's own empty calendar

`core/strategies/context.py` defines a `HolidayCalendar` that names no day, used when the site has none. `schedule` and `heat_capacitor` ask about holidays, and a `None` check at every call site is the branch that gets forgotten. Affects D5 §4.
**Rejected:** importing D1's - a dependency on D1's holiday module for a one-line null object.

### D-0191 · A forced load gets a plan that says nothing

`cheapest_hours`, like `deadline_fill` (D-0138), returns a free plan with `PlanMode.FORCE` under force. Force ignores price, and asserting a grant is the allocator's job (INV-1, INV-30). Affects D5 §5.4.
**Rejected:** `max_w` in every slot - a cap equal to the maximum says nothing a free plan doesn't, and reads like a grant.

### D-0192 · `best_save` compares against the cheapest slot in the postponement horizon

D5 §5.5's "next slot that is on" is circular. The comparison is the cheapest slot in `(s, s + max_off_min]`: where the load would run if `s` were skipped. A negative slot is never postponed. Affects D5 §5.5.
**Rejected:** iterating on/off to a fixed point - two passes per load per replan for a definition still arbitrary at the edge.

### D-0193 · `run_once` reads the programme from its parameters

`duration_min` and the ten-segment `profile` are strategy parameters (D4 §6.8's answers, later the learned profile), defaulting to a three-hour eco programme. A strategy owns no device state, and parameters are what `inputs_digest` covers. Affects D5 §5.6, §6.
**Rejected:** reading the profile off the `LoadView` - a learned profile would change the plan without changing its inputs hash.

### D-0194 · `schedule` takes configured windows first, the load's own profile second

Windows are local weekly `(weekday, start_min, end_min)` triples (weekday −1 = every day, wrapping allowed); with none configured, the target profile's comfort hours are the schedule. Inside, the envelope is `max_w`; outside, 0, with `comfort`/`shed` for MODE and SETPOINT loads. Affects D5 §6.
**Rejected:** windows only - a household with a weekly thermostat table would type it twice.

### D-0195 · `heat_capacitor` scales the cold term against the slot's own target

The outdoor-cold scaling of the banked delta (0.5-1.5 over 10 K) is measured from the slot's target, not a fixed reference. A 24 °C bathroom and an 18 °C bedroom lose heat differently at the same outdoor temperature. Affects D5 §5.7.
**Rejected:** one site-wide reference - wrong for every room but one.

### D-0196 · A tariff window is a peak only if some of the horizon isn't

Tariff-window banking treats the heaviest-weighted eligible windows as the peak. Under the Norwegian model every hour is eligible at weight 1, so nothing is a peak and the strategy doesn't coast for two days; under Ellevio the half-weight night isn't what a store banks against. Affects D5 §5.7.
**Rejected:** every eligible window as peak - on the reference tariff that's the whole day.

### D-0197 · Combinators are extras on any plan, applied merge → threshold → opportunistic

`threshold`, `merge` and `opportunistic` aren't registry rows; their knobs sit in `COMMON_SCHEMA` and `plan_all` applies them after the strategy, in that order, so the most specific statement ("this hour is paid for") has the last word. `merge` gets its partner through an injected closure. Affects D5 §3, §5.11, §6.
**Rejected:** registering each as a wrapping strategy - the strategy select would ask the household about the planner's structure.

### D-0198 · A reward event is one more price component, keyed by the slot's start

A demand-response reward raises the effective price by `per_kwh` for participating loads, as a composed component (INV-31). Every strategy already avoids dear slots. Affects D5 §5.11, §9 15.
**Rejected:** masking the window - a mask has no value, so the planner couldn't weigh it against price.

### D-0199 · The block variant enumerates runs, scores by capacity-weighted price, extends and prunes

Every contiguous candidate run of at least `min_block_min` is a block (prefix sums, O(n²)), scored by the capacity-weighted mean price of what it can carry. Take the cheapest; extend while an adjacent slot beats the best free block; once covered, extend while a neighbour is cheaper than the set's mean, then drop slots dearer than the mean when cover and block length still hold. The requirement is spread over the set (D-0137). Scoring by duration and stopping at cover missed brute force by up to 34 %. Measured: D5 §9 2's 300 seeded instances within 5 %; worst over 1 200 instances 9.6 % of the price span. Affects D5 §5.3, §9 2.
**Rejected:** exact search (a Dinkelbach iteration over a run-selection DP) - optimal, but pages more algorithm for a worst miss of a tenth of the price span.

### D-0200 · One latch per type on `LoadState`, and `Learned` is the types' numeric memory

`LoadState` gets the legionella timestamps (tank), `cycle: CycleState` (appliance) and `defrost_since` (heat pump). A type's numbers between ticks (the sensorless tank estimate, the legionella hold, the defrost detector's samples) live in `LoadState.learned` as `Learned(value, at, samples)` under documented keys. A cycle surviving a restart is INV-59's point. Affects D4 §4.1, §7.
**Rejected:** a free-form dict per type - untyped state is what migrations can't route.

### D-0201 · `QuestionKind.CURVE` is the seventh question kind

The heat pump's COP curve is shown and editable (D4 §6.4), so the questionnaire gets a `CURVE` kind: `(x, y)` points with bounds. Affects D4 §4.6, §6.4.
**Rejected:** JSON in a `TEXT` field - unreadable and unvalidated.

### D-0202 · `ModulateCfg.enable_role` may be `None`

A battery inverter takes a signed setpoint and nothing else, so its stop is 0 W with no enable write (a command naming an unbound role would send nothing, D-0148). Affects D4 §4.2.
**Rejected:** a separate kind for setpoint-only devices - duplicates the ramp, tolerance and suppression for one missing write.

### D-0203 · The tank's ready temperature is its anchor, and the legionella cycle overshoots 65 °C

The sensorless estimate re-anchors on `ready_temp_c`, the one number in D4 §6.3 that says how hot the tank gets. The legionella cycle drives a margin above 65 °C because a mechanical tank thermostat has a 5-8 K band and the hold is measured at the sensor. Affects D4 §5.7, §5.12, §6.3.
**Rejected:** asking for the dial position - the household describes a tank, not a control loop (HLD §7.9).

### D-0204 · A tank charge is planned in blocks of at most `TANK_BLOCK_MIN`

The water heater gives `deadline_fill` a `min_block_min` so the element runs in blocks, not quarter-hour bursts that wear the contactor. Affects D4 §6.3.
**Rejected:** placing the tank with `run_once` as one block - a tank is a store and may take its energy in two blocks around a draw-off.

### D-0205 · The defrost latch expires, and an inverter may step up a fifth per tick

`defrost_since` lives at most `DEFROST_MAX_S`; a stuck latch would suppress every shed forever. The heat pump reserves a fifth of its measured draw as margin (`RESERVE_MARGIN_FRACTION`), what an inverter ramps before the next tick sees it. Affects D4 §5.14, D6 §5.2.
**Rejected:** reserving rated power - 1.5 kW held for a unit drawing 23 W.

### D-0206 · The radiator table's areas and the bank-above-comfort limit

D4 §6.5's heater sizes get the floor areas they're sold for (the `RoomStore` mass hint), and a radiator banks at most 2 K above comfort (INV-56 needs a number). Area is also an advanced question; the table is the default. Affects D4 §6.5.
**Rejected:** asking the area up front - it's there under Advanced for anyone who knows it.

### D-0207 · The cycle's programme table carries a peak draw, and running is read from power first

D4 §6.8's rows get `peak_w` (the heater's connected load, the default nameplate). Running is `POWER ≥ 20 W` first and `PROGRAM_STATE` second; finished is the text, or a long idle after half the programme; a learned profile must fall within 0.5-2× the default. Residual-heat drying draws 5 W for an hour and looks finished. Affects D4 §5.13, §6.8.
**Rejected:** learning from every run - one aborted-and-restarted run would double the reservation.

### D-0208 · A cycle request is state; `force` is the same request with the price ignored

`ApplianceCycle.request(state, now)` records `requested_at`; `button.run_now` and a loaded machine both call it. It survives a restart (INV-59). Affects D4 §5.13, D8 §5.5.
**Rejected:** a `run_now` mode - it would expire with `force_max_h` and drop the wash.

### D-0209 · The battery type: signed `MODULATE` in watts, the reserve as floor, 0 W as release

A signed `MODULATE` over `BATTERY_POWER_SET` (step 100 W, no enable role, release 0 W, INV-64); an `EnergyStore` whose usable window comes from the chemistry (LFP 95 %, NMC 90 %) with the floor at `reserve_pct + 1`. With grid charging off, `max_w` is 0 until `surplus`. The flow doesn't offer the type until `peak_shave`/`arbitrage` exist. Affects D4 §6.6.
**Rejected:** waiting for the battery strategies - the questionnaire and the store are what they need first.

### D-0210 · D10's core is built before its providers

`core/forecasts/` (model, baseline, reconstruction, the five fits, the registry) lands before the providers, the planning-loop refresh and the baseline-aware reserve. It's pure and can't open a gate, and it settles the baseline's shape before D6's `budget.py` is written against it.
**Rejected:** one D10 WP in phase 5 - one PR per LLD reads better, but a working baseline is easier to design against than a sketch.

### D-0211 · `predict` is pure; decay lands on update, and confidence is one number

`update()` decays the weights to the window's end; `predict()`, `confidence()` and `n_eff()` never mutate and apply the decay for `t` to the confidence only. `predict`'s confidence is `min(bin, day-mean)`. Read literally, "decay lazily on read" would let a 48 h planning query age the state it plans from. Affects D10 §3, §5.1, §5.3.
**Rejected:** decaying all 168 bins on every read - side effects on persisted state from a read.

### D-0212 · `n_eff` is a property on `weight`, and the state is frozen

`Bin` keeps `mean_w`, `m2`, `weight`, `beta_w_per_k`, adds `samples`, and `n_eff` returns `weight` (D10 §5.1 defines them as equal). `samples` matters: a variance from one sample is 0.0 and mustn't be published as certainty (INV-62). Frozen state, mutable wrapper, as with D3's `WindowMeter`. Affects D10 §4, §7.
**Rejected:** storing both - a stale `n_eff` beside a fresh `weight` is one migration away.

### D-0213 · `Fit.effective` is `float | None`

When a fit fails and there's no configured value, `effective` is `None`. For a slab's loss coefficient there's usually no default, and D4 §5.7 skips an unknown loss term rather than guessing. Affects D10 §4.
**Rejected:** returning the fitted value as fallback - applies the fit INV-63 just refused, silently.

### D-0214 · The site's reconstruction is the worst of its loads

`UncontrolledHistory.reconstruction` is the worst per-load mark (`none < partial < full`), and a load with neither power nor on/off history is `none`. A site with one metered EV and one unmetered tank shouldn't report `full`. `loads` carries the per-load marks. Affects D10 §2, §8.
**Rejected:** `partial` for anything missing - hides which load a household could fix by binding one sensor.

### D-0215 · The constants and key D10 §5.6 leaves unnamed

Coast or idle episodes ≥ 2 h, heat-up ≥ 30 min; "on" above 10 % of rating without state history; nearest-rank p95; idle falling faster than 3 K/h is a draw; no area → per-unit bounds; `fit_all` keyed `"<load_id>.<fit_key>"`; the nameplate fit excludes `heat_pump` and `battery`. Fits publish their reasons, so a wrong constant shows up as a refused fit. Affects D10 §5.6.
**Rejected:** configuration options - nothing a household could answer (HLD §7.9).

### D-0216 · A well-insulated slab's coast fit lands under the floor, and the floor stays

On a two-node floor only the screed's share of the loss (~27 % per m²) comes out of the screed, so a 0.7 W/m²K envelope fits ~0.19 W/K·m² and is refused by the [0.5, 50] bound; the store then skips the loss term and charges again next slot. The bound caught a model mismatch. If real houses land under it too, the fix is a two-node store model, not a wider bound. Affects D10 §5.6.
**Rejected:** lowering the floor to 0.1 - it would apply the screed's share as the house's loss and under-charge every night fourfold.

### D-0217 · `for_planner()` bridges D10's answers to D5's protocol

`Forecasts.for_planner()` returns a `PlannerForecasts` satisfying D5's `Forecasts`: `outdoor_c(t)`, `surplus_w(t) = 0.0` until PV, `baseline_w(t)` with 0.0 when the baseline isn't offered. D5 takes bare floats; D10 answers with a confidence. 0.0 is right because the planner subtracts it (INV-62). Affects D10 §3, §9.
**Rejected:** widening D5's protocol - D6, not D5, is where confidence changes a decision.

### D-0218 · A series carries a float confidence, and `STALE` is never produced

`SeriesPoint.confidence` is 0..1, mapped for publication (≥ 0.85 `KNOWN`, ≥ 0.6 `ESTIMATED`, else `SYNTHESISED`). D10 §5.4 ages confidence numerically and D10 §2's gate is 0.6, so the float is primary. Affects D10 §4.
**Rejected:** `STALE` for an aged series - in D1 it means a source stopped answering; a forecast decays even when every fetch works.

### D-0219 · The `ForecastSource` protocol lives in `core/`

Declared in `core/forecasts/model.py`, with the entity readers in `providers/forecasts/base.py`. The registry is in `core/`, and a core registry typed by a providers protocol would invert INV-2's direction. It mentions no HA type. Affects D10 §3.
**Rejected:** keeping it in `providers/` with a loosely typed registry - the flow renders from the registry, so a type error would move to the flow.

### D-0220 · The backtest ships in two halves; `--simulate` waits for the engine

`tools/backtest.py --recorder|--csv` reads history, reconstructs windows (D3 §5.11), bills them (D2) and reports `BacktestMetrics`. `--simulate` needs the engine. The replay puts reconstruction, money and the recorder's quirks under test early, and showed the recorder holds years of hourly register rows but no water-heater power (PLAN §6 R8). Affects D9 §5.4.
**Rejected:** one tool in one go - the replay has no dependency on the engine.

### D-0221 · What a statistics row's `sum` refers to is measured, not assumed

`_anchor` scores both readings of an hourly `sum` (value at the period's start or its end) against the energy the power history shows, and takes the closer; `--register-anchor` overrides. HA files a row under its start with the last value inside it, which for a Norwegian AMS register (one report at HH:00:12, D3 §5.5) is the register at HH. Either fixed assumption shifts every window an hour and moves evening peaks across days. On the reference house: mean error 0.026 kWh per window for `start`, 0.807 for `end`.
**Rejected:** HA's `end` convention - wrong for the one meter this exists for, invisibly in totals, decisively in peaks.

### D-0222 · A window the register didn't measure is filled from power or dropped, never interpolated

Unless register rows sit within `max(60 s, cadence / 2)` of both boundaries, the window is rebuilt from the power history (`estimated`) or dropped with a note. D3 §5.11's helper interpolates across holes, which smears a peak and still reports `exact`. The helper is right for a baseline; for a peak metric the caller decides differently.
**Rejected:** interpolating and marking `estimated` - the dropped windows on the reference house are a recorder outage, not a quiet hour.

### D-0223 · The reader dispatches on the unit, not `has_mean`/`has_sum`

A `statistics_meta` row with Wh/kWh/MWh is a register, W/kW/MW is power. `has_mean` is NULL on current HA and moved to `mean_type`; the unit works across versions. Affects D9 §5.4.
**Rejected:** `mean_type` with a fallback - two schema variants now, three at the next rename.

### D-0224 · The backtest's zone has four sources and no default

`--tz`, then the export's `meta.json`, then `.storage/core.config` beside the database, then the preset's `tz` (D-0111); otherwise refuse, naming `--tz`. The report says which was used. The recorder stores only UTC epochs, and a wrong zone gives a plausible table, not an error. Affects D9 §6.
**Rejected:** the system zone - databases are routinely read on another machine.

### D-0225 · "Over target" is counted per tariff window against the step the period reached

`over_target` counts windows above `target_kw` from D2's `resolve_target_kw` (for `auto`, the upper bound of the step reached); `--target` asks about another bound. `gate` is zero over target per window per period. The top step's bound is infinite and reports `open`. Linear and tier markets fall back to the metric.
**Rejected:** counting windows above the period's metric - on a top-3 mean most windows are above it by construction.

### D-0226 · `BacktestMetrics` carries what a plain replay can fill, and says what it can't

A replay has no controller, so D9 §4's comfort minutes, shifted kWh, writes and dropped sessions are left out rather than reported as zero. It adds `metric_kw`, `target_kw`, `gate`, `confidence`, coarse and estimated window counts, `days` and per-load kWh and quality, so a reader can judge each row. The money columns stay `None` until accounting fills them. Affects D9 §4, §5.4.
**Rejected:** D9 §4 filled with zeros - `sessions_dropped = 0` on a replay isn't a measurement.

### D-0227 · Per-load energy has four qualities, and a climate entity's mode isn't one

A load reads `energy` (own register), `power` (mean power integrated), `on_fraction` (nameplate × on-time from raw states) or `missing`; `reconstruction` summarises them (D9 §2). A `climate` entity's state is its mode: the reference house's tank is a `generic_thermostat` that reads `heat` for months, and nameplate × that would fabricate 2 kW × 240 h. So it reads `missing`, which is true.
**Rejected:** `hvac_action` from state attributes - purged with the states, so ten days of a year.

### D-0228 · The CSV layout is one file per role, and a naive timestamp is refused

`--csv <dir>` reads `grid_register.csv`, `grid_power.csv`, `loads/<id>.{energy,power,onoff}.csv` and an optional `meta.json` (`tz`, `window_min`). Two columns, a documented but unparsed header, and ISO-8601 with offset; a naive timestamp raises (same rule as D-0224). A file name is the one piece of metadata a hand export always has.
**Rejected:** one wide CSV with a mapped header - the roles differ in kind, so it'd need a schema file, and partial exports become special cases.

### D-0229 · The total row sums money and windows and reports the worst month for the rest

`total` sums windows, `over_target`, coarse and estimated counts, days, fees and kWh; takes the max window; reports the highest month's metric, level and target; ANDs `gate`; and takes the worst confidence and reconstruction. Twelve months at 8.7 kW isn't 104 kW, and a mean would be a bill nobody was sent.
**Rejected:** a blank metric in the total - the worst month is what the gate asks about.

### D-0240 · Rotation clocks and zone choices live on `AllocState`, rebuilt from the constraints present

`starved_since` and `zone_choice` are rebuilt each tick from the group and zone constraints present and left alone on a tick without them. A tick without groups isn't one where nobody's starving. Affects D6 §4, §7.
**Rejected:** clocks inside the constraints - constraints are rebuilt from config every tick (D-0162).

### D-0241 · A zone's effect is a cap of zero with reason `zone_substituted`

The sources a zone didn't choose are capped to 0 W and shed with their own reason; the chosen one is uncapped. A cap is the one way a constraint acts (D6 §5.3), and INV-40 wants a reason. Affects D6 §5.7.
**Rejected:** re-ranking priority - can't express "off because the other is cheaper".

### D-0242 · A non-electric zone source's nameplate is its electric draw

A gas or district-heat source declares its pump or fan as its D6 nameplate; its fuel cost enters the zone's ranking through D1's carrier curves. Affects D6 §5.7, §6.
**Rejected:** one nameplate for both - 14 kW of capacity reserved for a 90 W pump.

### D-0243 · Zone hysteresis and dwell are wall-clock instants

`ZoneChoice.since` and `candidate_since` are instants; a switch needs its margin to hold for `switch_confirm_s` and the incumbent to have served `min_dwell_min`. Same behaviour at any tick rate. Affects D6 §5.7, §7.
**Rejected:** tick counts - a dwell that halves when the meter cadence doubles.

### D-0244 · After a switch the new source's dwell starts now

The incumbent's clock isn't carried over, so a pair can't flap around the threshold that caused the switch. A comfort-urgent member overrides the penalty and gets its own source back (INV-42). Affects D6 §5.7.
**Rejected:** symmetric hysteresis alone - the pair flaps every confirmation window.

### D-0245 · A running cycle reserves at least its nameplate

`CycleReservation` holds the profile's power for a running cycle through stages 1-3, never less than a relay load's nameplate; at stage 4 it's released and the cycle may be cut. A dishwasher's mean is 300 W and its heater 1.8 kW, and a cut cycle restarts from zero (INV-59). Affects D6 §5.2, §5.3.
**Rejected:** reserving the profile's mean - under-reserves the heater spike.

### D-0246 · The zone report carries floats and strings, not money

`ZoneReport` shows each source's price per kWh of heat and why one wasn't a candidate (`cop_below_floor`, `no_price`, `absent`). Summed money is D11's (INV-68). Affects D6 §5.9.
**Rejected:** `Money` in the report - two ledgers.

### D-0247 · A constraint's zero is a shed with its reason; a vetoed stop falls through to the floor

A load capped to 0 W is denied with the constraint's `shed_reason`, never a silent zero grant (INV-40). A modulating load whose stop is vetoed isn't denied; it's held at its floor (INV-28, INV-39). Affects D6 §5.3.
**Rejected:** a zero cap as a 0 W grant - the silent zero INV-25/40 forbid.

### D-0248 · The allocator seeds group and zone constraints from `AllocState` before `prepare`

`allocate()` calls `GroupCap.seed(...)` and `Zone.seed(...)` before `prepare(ctx)`, and rebuilds both on the way out (D-0240). Constraints are rebuilt every tick, so their memory has to come from the state or a starving loop is forgotten. Affects D6 §3, §7.
**Rejected:** `prepare(ctx, state)` on every constraint - six of eight have no memory.

### D-0230 · The domain objects are collaborators; `EngineState` carries their persistable projection

`Engine(site, meter, tariff, loads, constraints, accounting)` holds D3's, D2's and D6's mutable objects; what persists between ticks is a frozen `EngineState`, and the collaborators are restored from it before each tick, so the same state and inputs give the same tick. Affects D7 §3, §4.2.
**Rejected:** rewriting three finished domains frozen - no behavioural gain.

### D-0231 · The store sections are spelled twice, and a test compares them

`core/engine.py` defines `Section` with the same ten names as `storage.py`, and `test_sections_agree.py` asserts they match. `core/` can't import `storage.py` (INV-2). Affects D7 §2, §7.
**Rejected:** defining it in `core/` and importing it in `storage.py` - the cleaner direction, left for when the runtime lands.

### D-0232 · `SiteWarning`, not `Warning`

D7 §4.1's `Warning` shadows a builtin in the type the whole surface imports. Affects D7 §4.1.
**Rejected:** keeping the LLD's word.

### D-0233 · A closed window's ceiling for the PI is the flat target

The PI integrates a closed window's use against `target_w_at(window.start) × window_h`. D2 can still answer the flat target for a past window; the slack and free ride are properties of the moment. Affects D7 §5.1, D6 §5.1.
**Rejected:** persisting each window's live ceiling - one more number per window for a term the outlier gate already damps.

### D-0234 · `LoadView.level_now` is the engine's to fill

A thermal load's level is the temperature its comfort is measured on, an EV's its SoC; only the engine sees the reads, so it fills `level_now` from the comfort state or the reads. Affects D5 §4.
**Rejected:** each type exposing `level()` on the view - the reads and the view meet in the engine.

### D-0235 · `Snapshot` lives in `core/model.py` with forward references

HLD §5 places `Snapshot` in `core/model.py`; its section types are domain types, so they're annotated under `TYPE_CHECKING` to keep the import graph acyclic. `meter`, `budget` and `tariff` are optional: a failed tick republishes without them. Affects D7 §4.1.
**Rejected:** defining it in `engine.py` - D8's imports shouldn't depend on the engine module.

### D-0236 · A frozen tick applies nothing

On a frozen tick (stale meter, seam), the allocator returns last tick's grants and the engine skips `apply`: no command, not even a re-assertion, and every load is `held`. Blindness never opens a gate (INV-15, INV-17), and a rewritten limit can't be told from a new decision. Affects D7 §5.1.
**Rejected:** applying the held grants - the gate's interval would still let a write out during blindness.

### D-0237 · `safe_mode` is runtime state that's never stored

Safe mode enters after `safe_mode_after_failures` engine exceptions (every load released, site observing, repair `engine_failing`); it's written as `False`, so a restart clears it (D7 §2). Affects D7 §4.2, §7.
**Rejected:** persisting it until the repair is acknowledged - a restart is the household's acknowledgement.

### D-0238 · Peak warnings are edge events; the live warning has its own key

A coming window's warning fires once and clears once below `clear_fraction`; the live warning for the current window fires one event and one notification on its edge. The accounting hook is a protocol called from `plan()` oldest-first and unreachable from `tick()` (INV-68). Affects D7 §5.2, §5.4, §9 16.
**Rejected:** emitting every tick and de-duplicating in D8 - 360 events an hour for one fact.

### D-0250 · A thermostat's watts in the walk follow the grant, not the kind

Temperature kinds answer `effective_w = None`, which the engine's quantiser read as 0 W: every thermostat was charged nothing, and a tank under its floor "served" a 0 W grant with its resting setpoint. A non-held quantisation is now the element's nameplate when the grant covers it or a comfort violation overrides the ceiling, else 0 W. Affects D7 §5.1, D6 §5.3.
**Rejected:** each temperature kind returning `effective_w` - it doesn't know where the grant sits in the walk.

### D-0251 · Row 3b: a value already sent is held until read back, and a read-back older than the write isn't one

(a) A command equal to `last_value` is `held_settling` until `verify_due`. (b) After that, a read-back whose `taken_at` predates the write holds one more verify window. (c) Row 5 compares an upward move with the value sent. (d) `verify()` stays due for a stale read-back. `Reads.taken_at(role)` is HA's `last_reported`. The Easee limit is a poll old, and every write was being re-sent 60 s later against its own stale read-back: 106 EV writes on `flat_price_night`, 79 after. Affects D4 §5.10, §9 7.
**Rejected:** a two-poll `verify_after_s` - delays every real deviation on every device.

### D-0252 · A thermostatic load with no desired state gets `COMFORT` in its active slots

`plan_all` fills `Desired.COMFORT` into active slots of a thermostatic load when the strategy left it empty. D4 §5.4's tank charges on `desired is COMFORT`, so a `deadline_fill` tank never charged. Affects D5 §4, §5.1.
**Rejected:** every energy strategy emitting it - one line in the walk covers them all.

### D-0253 · An exhausted plan authorises no stop and gives way

D6's EV stop gate also requires the plan to draw again later or the load to owe nothing; otherwise the car is held at its floor until the next cycle re-cuts. In D5's adoption, an old plan with nothing active ahead yields to a new one that has something. On `flat_price_night` the car stopped and resumed two minutes apart over 0.17 kWh, and the tank sat on a plan whose only block had passed. Affects D6 §5.3, D5 §5.9.
**Rejected:** replanning the moment a plan runs out - the tick can't plan (D7), and a reversed stop is what INV-39 prevents.

### D-0254 · `heat_capacitor` holds on a flat day

On a flat local day every slot gets the median rank, so nothing banks or coasts; tariff peaks still coast and the slots before them still bank. Ranking equal prices by clock redrew the bank/coast line every cycle: 50 plan flips and 60 writes per loop on `flat_price_night`, nine after. Affects D5 §5.7.
**Rejected:** float noise as tie-break - INV-32's forbidden case.

### D-0255 · A load with no vote reserves its maximum in the planning headroom while it draws

In `plan_all`, a `PlanMode.URGENT` load reserves `demand.max_w` slot by slot until `required_kwh` is covered; an unknown requirement reserves the current slot. The EV kept re-planning each time the tank crossed its floor and took 3 kW. Affects D5 §5.1.
**Rejected:** reserving the whole horizon - a 40-minute recovery would starve the night plan for 48 hours.

### D-0256 · A tank within `READY_BAND_K` (1 K) of its target owes nothing

`wants` is `level < target − 1 K`, and `required_kwh` is 0 otherwise. At 74.4 °C against 75 no tank thermostat fires, and the loss-to-deadline term kept 0.4 kWh owed forever: re-cut plans every half hour and up to 114 setpoint writes a night. Affects D4 §5.12, §9 20.
**Rejected:** pushing the setpoint above target to force a reheat - setpoints never walk (INV-29).

### D-0257 · Plans are cut to the ceiling the ladder defends

`Headroom.build` uses `(target_w − ε_w) × 0.95 − baseline`: the ε-reduced ceiling at the ladder's stage-2 threshold. Cut to the bare target, every full-power slot opened at 103 % and the ladder went straight to stage 3 and shed the bathrooms for the EV. Affects D5 §5.1.
**Rejected:** letting the tick trim - stage 3 sheds comfort before it trims (D6 §5.4).

### D-0258 · `heat_capacitor`'s rate-limited ramp continues from the delta in force

The ramp starts from the previous plan's `desired_state_at(now)`, not zero. Starting at zero each cycle wrote a sawtooth of two setpoints per quarter hour on a Z-Wave thermostat allowed one per ten minutes. Affects D5 §5.7.
**Rejected:** rate-limiting in the type - the plan owns the ramp (D4 §9 19).

### D-0259 · The floor is physical: the lowest setpoint written is the floor plus half the swing

`floor_heating` adds half of `swing_k` to the shed setpoint and the clamp. A bathroom with floor 21 °C and swing 1 K is never told less than 21.5 °C: a thermostat holds its setpoint ± half its swing, so a setpoint on the floor is a floor violated half the time. Affects D4 §5.4, §6.1, §9 20.
**Rejected:** judging violations with the swing instead - INV-55 promises a temperature, not a dial position.

### D-0260 · The runner plans on D7's triggers and reads INV-32 as unforced commitment breaks

The scenario runner plans at quarter-hour + 20 s, at startup, after a restart and on plug edges. Its price pipeline is the NO site's own (the preset's components as a `tou_schedule`, D-0126). Its INV-32 metric counts a committed slot re-cut without an input change or a smaller requirement; forced re-cuts are `plan_recuts`. The catalogue is Python, the BLE simulator polls every 30 s on a seeded phase, and the tank's differential is 2 K. Affects D9 §5.2, §5.3.
**Rejected:** a YAML catalogue - Python keeps the house builder typed.

### D-0261 · The curve and the plan are indexed; day figures and the period metric memoised

`PriceCurve` and `Plan` build never-compared indices in `__post_init__` and bisect instead of walking. The engine memoises a curve's local-day figures, and the evaluator memoises behind a non-persisted `PeakHistory.revision`. D9 §5.9 wants ≥ 500 ticks/s; slot walks and re-derived day stats were two-thirds of every tick, and the runner went from 110 to 420 ticks/s. Nothing observable changes, and a test pins the indexed lookups to the linear ones. Affects D1 §4, D5 §4, D7 §4.1, D2 §5.
**Rejected:** a coarser tick - D9 §5.9 forbids it. Caching in the runner - HA's tick pays the same cost.

### D-0262 · A start role is pressed, never released

The `switch` kind on a `START` role sends a command only when the grant says go and the programme isn't running. A `start_program` action or a button has no off and no state to read back, so the benchmark dishwasher was writing `START = False` every 60 s all day. Affects D4 §5.6, §5.13.
**Rejected:** a read adapter that answers the press - a button's state is its last press time.

### D-0263 · An appliance with no hours to fill is on call

A `generic_switch` with `hours_per_day = None` (sauna, hot tub, other) wants power only when the household has the relay on, when our shed left it wanting, or under force. Otherwise the walk granted the sauna 6 kW on a Saturday afternoon nobody asked for. Affects D4 §6.7, §9 21.
**Rejected:** on-call appliances only under force - pressing the sauna's own button should heat it.

### D-0264 · The first benchmark baseline controls every load

`nordic_detached@1` steers all twelve loads (`controlled_share = 1.0`); the builder still meters what it doesn't steer (D9 §9 11). Zero-class tolerances start as `not_worse`, and the money columns appear once accounting is wired in. A fully controlled baseline is the strictest gate for later work. Affects D9 §5.9, §5.11.
**Rejected:** EV and floors only - later work would be rewarded for flipping a flag.

### D-0265 · A panel heater's floor is physical too

The `radiator` type lifts its comfort target, shed setpoint and clamp by half a band (`swing_k`, default 1 K), like floor loops (D-0259). Under `away` a plug that closes only below target let a bedroom fall to 16.9 °C against a 17 °C floor. Affects D4 §5.4, §6.5.
**Rejected:** tolerating a tenth of a kelvin - the promise is a temperature.

### D-0266 · A restore that serves a violated comfort floor is urgent

`switch`, `setpoint` and `mode` mark a turn-on or turn-up urgent while `comfort_violated` is set, buying past the interval and dwell (rows 6-7), never past row 3. A bedroom heater sat 30 minutes behind its `min_off` dwell after falling through its floor. Affects D4 §5.6, §5.10.
**Rejected:** a shorter relay dwell - the dwell protects the device, and a compressor's must stay.

### D-0267 · One bridge module between D7 and D11

`core/accounting_hook.py::AccountingAdapter` alone knows both D7's `SlotClose` and D11's `ClosedSlot`/`CloseCtx`; INV-68's AST check forbids the engine importing accounting. The engine meters site import and export under reserved ids, keeps the last 48 closed windows, starts a fresh ledger at the earliest integrated slot (otherwise 1 January opened in December), and hands a window over on the first slot close past its end. D11 sums a window's counterfactual from its own slots, so a late register report doesn't lose it. The section codec moves to `core/state_codec.py`. Affects D7 §4.2, §5.1, §5.2, §7; D3 §5.12; D11 §5.1.
**Rejected:** the engine building `ClosedSlot` from D11's types - "only the types" is the exception every later import would cite.

### D-0268 · `nordic_detached@2`: the loops answer their loss, the car carries its own limit

The benchmark's floor loops answer `loss_coeff_w_per_k` with a fit against their own slab (0.745 W/m²K × area, the one-node value D10 converges to), and `EvSim` gains the car's own app limit (80 %). Without a loss term the slab shadow drew nothing, and a car with no limit charges to 100 % uncontrolled while the shadow stops at the target. D4 §6.4's 0.7 left the shadow 10 % under the floor's real draw. Radiators keep no loss coefficient until D10 fits one. Baseline reset with a changelog line (D9 §5.11). Affects D9 §5.9, §5.11.
**Rejected:** asserting only on the EV - a slab shadow that can't calibrate on the reference house won't anywhere. A D4 derivation for the coefficient - D4 §5.7 leaves it to D10's fit.

### D-0269 · What the shadow holds and what the car asked for

(1) The shadow's target is the load's target profile under the current presence, not `Demand.comfort.target`: under `heat_capacitor` that's the plan's eco setpoint, and the counterfactual reproduced the plan. (2) The plug-in shadow latches `required_kwh + measured_kwh` at the edge, charges what it still owed in the slot `wants` falls, and a later edge re-latches only what the car spent since; the charger's link drops made every return look like a plug-in, and the EV counterfactual read 225 kWh against 64 real. (3) A shadow with no level takes the first it sees. Affects D11 §5.3.
**Rejected:** reading the demand a cycle earlier - the planning loop only sees it at closes.

### D-0270 · The modifier registry decodes what the entry stores

`registry.build(key, options)` decodes stored options against the schema (decimal strings to `Decimal`, lists to tuples), and modifiers with record lists (`tou_schedule`, `day_type`, `cumulative_tier`) declare `from_options`. A preset's `tou_schedule` arrived as dicts and every Tensio site's first planning cycle failed on `period.when`. Affects D1 §6.
**Rejected:** decoding in `runtime.py` - one branch per record-bearing modifier.

### D-0271 · Six things the runtime settles

`runtime.py` holds `build_site(hass, entry)` and `Runtime` (D7 §4.3, §5.3, §5.5, §5.6). (1) Grid power, production and load entities share one 10 s debounce. (2) The window fallback checks the register reported since the boundary (`last_register_at`), since "rolled" is always true by :05. (3) Loads and their devices ride on `SiteBuild`. (4) The first price fetch starts after the first tick, outside the lock (INV-46). (5) Every subscription is released by one unload hook and by `stop()`, which unload and `homeassistant_stop` both call. (6) A stale `engine_failing` repair is deleted at `start()`. Affects D7 §4.3, §5.3, §5.5, §5.6, §8, §9.
**Rejected:** subscriptions only through `entry.async_on_unload` - kept, plus `stop()`, so shutdown is clean too.

### D-0272 · Safe mode releases sheds; a plan's coast setpoint isn't one

Safe mode is D4's `release()` per load: sheds undone, site observing. A setpoint a plan moved within the comfort band stays; the next start's `restore()` corrects it (INV-27). Re-targeting to comfort would be a restore, a write decided by an engine that has just proven it can't be trusted. Affects D7 §8, D9 §5.3.
**Rejected:** restoring comfort in safe mode - the failing engine would be writing setpoints.

### D-0273 · Event payloads follow D8's table, and one that doesn't is dropped

`events.py` has one voluptuous schema per `EventKind` (listed fields required, extras allowed) and the runtime validates before firing. The engine's payloads were brought in line with D8 §5.6 (`stage_changed`, `breach`, per-load `comfort_violation`, `device_unhealthy` with recovery, new `level_changed`, `month_closed` enriched from the ledger). A drifting schema becomes a logged exception in tests rather than a missing key in someone's automation. Affects D8 §5.6.
**Rejected:** documenting the payloads as they were - D8 §5.6 is what automations are written against.

### D-0274 · Notification texts live in code, not in `strings.json`

`notifications.py::TEXTS` holds each category's title and body in `en` and `nb`, filled by `render(category, params, language)`. hassfest validates `strings.json` against HA's own list of sections and fails on a custom `notifications` one, and hassfest is a gate (D8 §9 13). Affects D8 §5.8, §5.11.
**Rejected:** hiding them under `exceptions.*` or `issues.*` - misuses sections whose meaning HA checks.

### D-0275 · The site surface: restored knobs, one repairs catalogue, no empty rows

(1) `switch.<site>_active`, the three selects and `number.<site>_margin_kwh` are `RestoreEntity`s that push their state into the runtime on add; the runtime keeps knobs in memory only (INV-47). (2) `repairs.py` is one catalogue with severity and fixability per id, used for both engine and runtime conditions, with a fix flow for `engine_failing`. (3) The notification policy's `last_sent` lives in `EventsState.last_sent`, the `events` section D8 §7 names. (4) A row with no action behind it yet isn't shown. (5) `select.<site>_target` offers `auto`, the tariff's steps, or the configured kW for a stepless tariff. Affects D8 §5.5, §5.7, §5.9; D7 §5.6, §7.
**Rejected:** knobs in the store's `runtime` section - that shape is the engine's. Disabled placeholder buttons - disabled-by-default is for noise, not for absence.

### D-0276 · The roast is judged at 3 kW, and a cleared warning is a notification too

`oven_sunday_roast` runs with `target_kw = 3.0`: the roast alone (2.5 kW on 0.63 kW base) crosses it whatever the controller does, which makes the row checkable (the PI doesn't move across the breaching window, INV-35; the reserve is back next window; the warning lands 21 minutes ahead). At 10 kW nothing would warn. The EMA's 900 s time constant sets the lead: about 14 minutes after the oven goes in. A cleared warning now also emits `Notification(cleared=True)`, so the policy dismisses the persistent notification. Affects D7 §5.4, D9 §5.3.
**Rejected:** skipping the row until the baseline-aware reserve - the EMA ships until then, and its lead is the number to beat.

### D-0277 · A register report that never comes costs one window, not the rest of the day

When a pending window closes on the integral and had its own anchor, the next window's anchor is `anchor + integral` (`WALL_CLOCK`); a report arriving while the pending window has no anchor closes it on the integral and re-syncs the current one. The meter simulator's repeated frame (2 % of hours, as the real AMS does) otherwise left every later window closed on the integral: the re-syncing report was consumed by a pending close that couldn't use it. Affects D3 §5.5, §8, §9.
**Rejected:** closing the pending window from the next report - same arithmetic on the wrong window, and two repeats in a row still leave it unanchored. Treating a repeated value as a report - a stale frame and a quiet hour look the same.

### D-0278 · The `e2e` day: one stepping, the gate's two definitions, a pytest marker

(1) The household, simulators and meter step in one `HouseDriver`, shared by `run_scenario` and `tests/e2e/fake_house.py`, so both days are the same house at the same instants. (2) `fake_house` publishes after firing due timers, so a tick reads the sample pushed ten seconds earlier, as in a real house. (3) D9 §5.10's numbers: projection error over each window's last quarter at p95, and warning lead measured to the instant the window's energy crosses the ceiling, for windows that raise the metric. A car plugged in at 16:25 makes a 16:00 peak no warning could precede. (4) The site binds power and both registers, not the AMS hour accumulator, which has no `last_reset`. (5) `e2e` is `pytest -m e2e` on a weekly workflow. (6) The mid-day restart writes the store to disk as HA would. (7) The site starts in observe at `step:2`. (8) A bus payload never carries envelope keys: `events.build` refuses them, so the peak warning's kind is `warning`. Measured: 11 339 ticks, 24 windows, 2 over, projection p95 0.292 kWh, 35.5 min lead to the crossing. Affects D8 §5.6; D9 §5.2, §5.10, §6, §9 10.
**Rejected:** lead to the window start for every window - unattainable for the plug-in window, and a waived gate is no gate. A `benchmark.py` tier - the tool has no `hass`.

### D-0279 · A stored `NUMBER` option decodes to the modifier's own field type

`modifiers.build` decodes `NUMBER` options as it already did `MONEY`: to whatever the modifier's dataclass annotates (`Decimal`, `float` or `int`). A flow-made site stored `vat.rate = "0.25"` and the first price fetch raised `TypeError`; no test had built a modifier from stored data. Affects D1 §6.
**Rejected:** `Decimal` everywhere - some fields are compared with D3's floats. Storing numbers as numbers - `Decimal` defaults would become binary floats (D-0123).

### D-0280 · The runtime restores the tariff evaluator at start

`Runtime.start` calls `Evaluator.restore(state.tariff)` after reading the store and before the accounting adapter or the engine take the history. The section was written every tick and never read back, so a reload mid-month billed the month from that moment (12 of 24 windows on the `e2e` day). The pure runner kept the evaluator object across its restart, which is why no scenario saw it. Affects D7 §5.5.
**Rejected:** restoring on the engine's first tick - the adapter has already taken the old history object.

### D-0281 · The `ev` type: connected words, the calendar deadline, the blocked notice, the plug-in edge

(1) `de_authorizing` is connected; the cable is in. (2) The deadline is the earlier of the weekday table and the bound calendar's next event; an empty calendar is silent. (3) A charger that shows granted (limit ≥ `min_a`, enable on) but draws under 100 W for 180 s is blocked: one WARNING per reason naming `blocked_by`. (4) The engine fires `ev_connected` on both edges, never on the first observation, and the runtime plans on it; a plan for a car that has left keeps a reservation for up to a quarter hour. (5) `LiveDevice` is D7's `LoadDevice` over a `BoundDevice` with a fresh view each tick. Affects D4 §5.11; D7 §5.2; D8 §5.6.
**Rejected:** the calendar replacing the table - a household that keeps both wrote both. The blocked notice in the profile - the three-minute rule is the type's, and generic profiles have no `blocked_by`.

### D-0282 · The load flow, the load device and the knob path

(1) `LoadSubentryFlow`: device, match, questions, review; `reconfigure` → questions → a review with the re-derive diff. The subentry stores the answers, `device_id`, the full bindings and `manual_overrides`. (2) The reconfigure review shows re-derived values under Advanced, and an edit is whatever differs from what was shown. (3) One `LoadEntity` base and one builder per platform in `load_entities.py`, plus a `time` platform. (4) Parameter knobs push into `Runtime.load_params`; the engine merges them over the configured load each tick and rebuilds the target profile when a comfort key moved, keeping store and gate state (INV-47). (5) `runtime.build_loads` builds loads and devices from subentries, and a broken subentry doesn't stop the site (INV-53). (6) Labels for every question, option, type, profile and strategy are generated from the registries, en and nb. Affects D7 §2, §5.5; D8 §5.2, §5.4, §5.5.
**Rejected:** rebuilding the `Load` each tick - discards the store model's state. Hand-written translations - eight types, ninety questions, two languages.

### D-0283 · Circuits: the reading rides in `Inputs`, the spec in the subentry

(1) `Inputs.circuits` maps each sub-metered circuit to this tick's `MeterSample`; the engine passes `None` where it's not OK or older than 300 s, and the constraint falls back to its members' figures (INV-17). (2) `CircuitSpec` is the subentry's circuit, and `spec.limit(electrical)` converts amps with the site's `w_per_amp`. (3) `Engine(constraints=)` are the constraints beyond the hard limits; the engine always adds fuse and phases. `Constraint.key` is an instance member. (4) `CircuitMeter` reads one power entity. (5) `runtime.build_circuits` builds specs and meters, dropping a member that's no longer a load. (6) The circuit subentry owns membership; the load's `circuit` key stays `None`. (7) `CircuitReport.sub_meter` says where the figure came from. (8) A circuit breach fires `breach` once per edge. Affects D3 §3; D6 §5.8, §6, §8; D7 §3, §4.1, §5.5; D8 §5.3, §5.6.
**Rejected:** rebuilding `CircuitLimit`s every tick - the engine already holds mutable collaborators (D-0230).

### D-0284 · A circuit is budgeted like the site

Supersedes D-0167's circuit half. (1) `unseen_w = max(0, sub_meter − Σ measured(members))`; `cap_w = fuse − unmetered_w − unseen_w − Σ reserved(members decided before)`. (2) `post()` is a blunt violation only when what the grants leave standing exceeds the fuse; a modulating load counts its grant, a relay its reservation or reading. (3) A relay whose cap doesn't cover its nameplate is denied, never partly granted. (4) A scoped restate authorises a charger's stop on the site's blunt terms and carries `stop_ok`. With D-0167's arithmetic, a sauna lit beside a charger at 32 A breached on the next reading, both went to stage 4, and a 90-minute sauna evening became a 15-minute flap. Affects D6 §5.3, §5.8, §9 14.
**Rejected:** a tolerance or hold before breaching - delays a real breach as much as a transient; the flaw was charging members by measurement while re-granting them.

### D-0285 · The circuit flow is one step and a review

`CircuitSubentryFlow`: `user` (name, fuse A, phases, members, optional power-sensor sub-meter, `unmetered_w` under Advanced) → `review` (D6 §6's sentence, `last_step`) → subentry; `reconfigure` pre-fills. A site without loads aborts `no_loads`. INV-67 wants the review before saving. The scenario runner also returns the sauna's mode knob to `auto` when a session ends; a sticky knob kept it forced until `force_max_h`. Affects D8 §5.3, D9 §4, §5.3.
**Rejected:** the review sentence in the `user` step - it needs the answers. A circuit select in the load flow - two owners for one relation.

### D-0286 · The subentry snapshot is plain values, because `ConfigSubentry` mutates itself

`_subentry_snapshot()` returns `{id: (type, title, dict(data))}` and updates diff the previous snapshot against a fresh one. `async_update_subentry` replaces `data` on the same `ConfigSubentry` object, so a snapshot of the live objects has its "old" values overwritten by the change it's meant to detect.
**Rejected:** diffing `entry.modified_at` - doesn't say which subentry changed.

### D-0287 · A load's entities carry its subentry id; the site's never do

`Runtime.setup_load_platform` adds the site's entities without `config_subentry_id` and each load's in its own call with `config_subentry_id=load.load_id`. HA removes an entity with its subentry only when that id matches; without it the entity outlives the load. Affects D7 §2, §9 9.
**Rejected:** removing by enumerated unique ids - a second copy of D8 §5.5's table.

### D-0288 · The Snapshot carries D11's full site and load figures

`AccountingStatus` carries what D8 §5.5's attributes need: `pricing_confidence` (distinct from savings `confidence`), the cost and savings components, `estimated_share`, previous-month and lifetime figures, `month_start` for `last_reset` and `since`. `LoadStatus` gets `lifetime_kwh` and `energy_source`. `SnapshotSchema` 3. D11 already computed them all. Entities read the Snapshot only (D7 §4.1).
**Rejected:** sensors reading the adapter directly - state could change between coordinator updates with nothing calling `async_write_ha_state`.

### D-0289 · `period_closed` fires on the ledger's month edge, priced by D2's `bill()`

Beside `month_closed`, the engine rebuilds D2's `Period` and prices it with `bill(period)` and `bill(period, history.counterfactual())`, emitting period, level, metric, fee, counterfactual fee and capacity savings. Every shipped preset's period is the month. One code path prices both worlds, as D11's capacity savings already do (INV-69). `TariffModel.history` joins the protocol.
**Rejected:** a separate rollover watch for yearly periods - dead code until such a preset exists.

### D-0290 · `savings_low_confidence` is per load, watched HA-side

`RepairsWatch` tracks per load how long `savings_confidence` has read `low` unbroken and raises `savings_low_confidence_<load_id>` after seven days, named with the load's name. D11 applies the threshold; the duration clock is the same pattern `scaling_mismatch` already uses in `repairs.py`.
**Rejected:** a clock in `core/accounting` - a second mechanism for one repair.

### D-0291 · The review's shadow sentence is a fixed table by type

The load review adds one sentence naming what savings are measured against, by type ("would hold 24 °C on its own thermostat"; for an on-call appliance, "its savings are not shown"). D11 §6's per-load `counterfactual: none` opt-out isn't built: nothing depends on it, so a shadow's presence decides whether savings show.
**Rejected:** building the opt-out now - a new question threaded through every type for no current need.

### D-0292 · The group subentry owns the relation; the default cap is a suggestion

`GroupSubentryFlow`: one step (name, members, `max_concurrent_w`; `from_stage`, `ceiling_fraction`, `starve_seconds` under Advanced) → review → subentry. Like circuits, the group owns membership. D6 §6's default ("the two largest members' nameplates") can't react to members picked in the same step, so the box is pre-filled from the site's loads' stored nameplates as a starting point the review lets the household correct. Affects D6 §6, D8 §5.3.
**Rejected:** reading `runtime_data` for exact nameplates - flows answer from subentry data only. Two steps - D8 §5.3 draws one.

### D-0293 · Groups are rebuilt beside circuits, and a newly grouped load gets its rows without a reload

`_reload_relations` rebuilds circuits and groups together and re-adds the entities of any load newly named in a group; HA skips existing unique ids, so only the new `starved_s` row lands. Loads come first and groups after, so this is the normal path, not an edge case. Affects D7 §2, D6 §6.
**Rejected:** a single-entity re-add - no cheap way to pick one platform's builder, and the whole re-add is proven code.

### D-0294 · `sensor.<load>_starved_s` reads the allocator's own rotation clock

`LoadStatus.starved_s` is `AllocState.starved_since` for the load as elapsed seconds, 0 without a clock; `SnapshotSchema` 4. The row exists only for loads a group names. `GroupCap` already keeps this clock for its ranking (D-0240), and re-deriving it in the HA layer could drift from the number that decides admission. Affects D8 §5.5.
**Rejected:** publishing the queue position - D8 names a duration, and seconds already exist.

### D-0295 · `Observation` gets five flat `legionella_*` fields, not the type's `Legionella`

`legionella_due_at`, `_last_completed`, `_active`, `_in_progress` and `_at_risk`, filled in `Load.observe()` by the same duck-typed dispatch as `connected`/`soc`. `base.py` never imports a concrete type, and `Legionella` holds tank-specific fields nothing else shares; consumers only ever need one or two fields. Affects D4 §5.12, D7 §4.1.
**Rejected:** moving `Legionella` to `core/model.py` - not shared. Recomputing due dates in the engine - a second copy of §5.12's arithmetic.

### D-0296 · `powerplan_legionella`'s four states are four one-way edges

The engine tracks `due`, `started`, `at_risk` and `completed` per load and fires on each rising edge (or a new completion time), never on first observation, the same pattern as circuit events. `due` and `started` currently fire together for the water heater, but D8 names four states and a future type may separate them. Affects D4 §5.12, D7 §5.1, D8 §5.6.
**Rejected:** merging `due` and `started` - D8's schema has four independent values.

### D-0297 · `sensor.<load>_next_legionella` is a table row

A `LOAD_SENSORS` row (timestamp, `applies` when the type is `water_heater`) reading `LoadStatus.legionella_due_at`. Whether a load has a legionella cycle is a fact of its type, decidable from the `Load` alone, unlike group membership. Affects D8 §5.5.
**Rejected:** a dedicated class like `starved_s` - that one needed runtime state; this doesn't.

### D-0298 · The heat pump's outdoor and outlet sensors are bound after `derive()`, replacing only what they answer

`_extra_bindings` turns `heat_pump`'s `outdoor_entity` and `outlet_entity` answers into `RoleBinding`s through the same `numeric_binding()` the match step uses, and replaces a match-step binding only for a role actually answered, so a blank field keeps `generic_climate`'s own detected outdoor sensor. Without it `OUTLET_TEMP` was never bound and defrost detection could never fire. Affects D4 §5.14.
**Rejected:** folding them into the match step - the household may point at a sensor on no device the match step ever saw.

### D-0299 · `heat_pump_defrost_evening` exercises "no shed" end to end, and the PI needs no exemption

`kind_ctx()` already forces `shed=False` while defrosting (INV-29), but it reads `OUTLET_TEMP`, which only D-0298 binds. The scenario runs a simulated defrost through the real binding and engine: six defrost runs, none shed, `over_target` 0, no comfort minutes; the evening's one stage-2 shed lands 22 minutes clear of a defrost. "Window excluded from the PI trim" needs no code: a setpoint load's reservation tracks its measured draw, spike included, so the PI never sees an outlier. Affects D4 §5.14, D9 §5.3.
**Rejected:** a defrost carve-out in the PI trim now - it changes no result, and should be written against a failure when one appears.

### D-0300 · A second read-only action: a schedule helper's week

`providers/schedules/ha_schedule.py` calls `schedule.get_schedule` with `return_response=True`. A `schedule.*` entity's state is only on/off with `next_event`; the weekly table is private and not recorded, and this `SupportsResponse.ONLY` action is the public way to read it. `HaScheduleEntity.target_at(t)` must answer for 24-48 h ahead, which the live state can't. INV-3's single-writer rule is about device writes; `test_single_writer.py` machine-checks `return_response=True` here as for D-0080. Affects HLD §5, D9 §5.7, D4 §4.4, D8 §5.2.
**Rejected:** polling the live state - can't tell the plan about a change before it happens. Reading the component's private `_config` - no contract at all.

### D-0301 · `fetch_windows`: `None` for "couldn't read", `()` for "empty"; on/off reuse `comfort_c`/`vacation_c`

`fetch_windows` returns `None` when the call raised or the response omits the entity, and `()` when all seven days are genuinely empty. `_hydrate_schedule` swaps in an `HaScheduleEntity` only when it isn't `None`, so a transient failure can't turn into a schedule that's off all week. The schedule's on and off values are the load's own `comfort_c` and `vacation_c` ("on means comfort, off means setback"). Affects D4 §4.4, D7 §5.5.
**Rejected:** a separate on/off pair per type - a third pair of numbers nobody asked for. Treating `None` and `()` alike - ignores a real schedule that's empty some days.

### D-0302 · `arrival_sources` reuses the calendar plumbing, made plural

The four thermal types get an `arrival_sources` entity question; `_calendar_events` gathers from both `calendar_entity` and a profile's `arrival_sources` through the same `_one_calendar_event`, and subscribes to all of them. The flow's multi-entity keys become a set (`never_switch`, `arrival_sources`) with domain filters for calendars and schedules. `Answers.as_json` now turns any tuple into a list, since an untouched tuple default didn't survive a store round trip. Affects D4 §4.4, D7 §5.3, §5.5.
**Rejected:** a separate path for thermal arrivals - same question, different cardinality, twice the parsing.

### D-0303 · `switch.<load>_follow_presence` is its own entity class

A `SwitchEntity` (config, disabled by default) for thermal loads with a target profile, writing through the existing `async_set_load_param` path; the engine already rebuilt the profile on `follow_presence`. A boolean isn't a row in the `ParamNumber` table, and `LoadForceSwitch` is the precedent. Affects D8 §5.5.
**Rejected:** a `ParamSwitch` table for one row - a table of one is the class it replaces, plus indirection.

### D-0304 · The `on_request` shadow: `run_started_at` and the default profile

`OnRequestShadow` runs a cycle's programme from the request instant in its ten-segment shape (D11 §9 7). `ShadowState.run_started_at` is separate from `anchored_at`, which the generic driver overwrites on every re-anchor; it stays set after the programme ends until `demand.wants` falls, so a lingering request doesn't restart the programme. `LoadParams.cycle_profile` comes from `appliance_cycle.profile_of(load)`, the type's default profile, like every other shadow's parameters. Affects D11 §5.3, §9 7.
**Rejected:** counting slots since the request - slot length changes across DST and granularity changes.

### D-0305 · `CycleReservation` is built fresh every tick inside the engine

`Engine._cycle_reservations` builds one for each load whose cycle is `STARTED` or `RUNNING`, from its profile, and splices them into `allocate()`'s constraints beside the structural ones. It needs this tick's observation, so it can't live with circuits and groups, which change only on subentry edits; `ContractedPowerLimit` is already built per tick the same way. Until now the allocator's protection had only been tested against a hand-built object. Affects D6 §2, §5.7.
**Rejected:** building it in `runtime.py` - it needs no I/O and would drag `LoadState` across the HA boundary.

### D-0306 · `powerplan_cycle`'s states come from `CycleState.notify_state`

`notify_state` maps the six phases to D8's four: finished, aborted, started (`STARTED` or `RUNNING`), and planned (idle with `requested_at` set). Nothing ever assigns `CyclePhase.PLANNED`, so reading it literally would never fire. `Observation` carries `cycle_state` and `cycle_started_at`; `_cycle_events` detects edges on one string. Affects D4 §5.13, D8 §5.6.
**Rejected:** making `latch()` assign `PLANNED` - changes a tested state machine to simplify one read.

### D-0307 · The smoke baseline's comfort minutes rise with the cycle reservation

`total.comfort_violation_min` went from 10.5 to 12.0 once `CycleReservation` was wired. Re-running the January week before and after the change in isolation: 9.83 vs 10.17 minutes, on the same two bedroom radiators (17 °C floor, 0.2 K swing), the tightest comfort margin in the house by design. Reserving the dishwasher's power ahead of the walk takes flexibility the site shouldn't have had. The same update also records the small, constant delta D-0277 caused, whose baseline update had been missed. Baseline updated with a changelog line (D9 §5.11).
**Rejected:** tuning the house so the radiators absorb it - flatters a metric. Gating the reservation - INV-59 is why it exists.

### D-0308 · `observe` and `opportunistic` aren't strategies; `battery` defaults to `always` for now

Eight types listed `"observe"` among their strategies and two listed `"opportunistic"`, neither registered, so picking one in the flow would `KeyError` on the next tick; `battery`'s default `peak_shave` wasn't registered either, breaking every new battery on its first tick. Observe is a mode (`select.<load>_mode`), and `opportunistic` is a combinator (D5 §5.11). Both are removed, the battery defaults to `always` until its strategies exist, and a test asserts every type's strategies are registered. Affects D5 §3, §10; D8 §5.4.
**Rejected:** registering trivial `Observe`/`Opportunistic` strategies - duplicates the mode select and the combinator. Hiding batteries from the flow - covers one bug with another.

### D-0309 · `ContractedPower` already exists; the benchmark houses split two now, four later

The plan still listed the `ContractedPower` node as open, but the model node, evaluator, allocator constraint and preset loader are all in place and tested (D2 §9 12). What's left is D9 §5.9's other houses: `nl_pv` and `be_quarter` now, `fi_linear`, `es_contracted`, `us_demand` and `fr_tempo` in a follow-up. `nl_pv` alone needs a PV production simulator, and each other house is similar weight again.
**Rejected:** all six at once - six houses of simulator work in one package, where every other package this phase is one feature.

### D-0310 · `WeatherSim` takes a latitude; a PVWatts-style `ProductionSim` joins `sim/`

`WeatherSim.latitude_deg` feeds only the sun-angle formula; the temperature tables stay the default climate's, and the default latitude keeps `nordic_detached` byte-identical. `nl_pv` passes Amsterdam's latitude. `ProductionSim` turns irradiance into export watts: `rated_kwp × irradiance/1000 × 0.859` (PVWatts' default losses), clipped at the rating; `HouseDriver.step` adds it to the meter. The house's point is the roof, the tariff and the price shape, not a Dutch climate.
**Rejected:** a Dutch climate-normal table - research for a claim this house doesn't make. A temperature-coefficient derate - PVWatts' losses already include one.

### D-0311 · `sim/prices.py` gains `SOLAR_GLUT`; `be_quarter` reuses `SPOT_LIKE` in EUR

`SOLAR_GLUT` has a midday trough, an annual mean of €87/MWh (TenneT's 2025 market update) and extra volatility April-August, so the deepest hour goes negative on roughly a third of summer days and rarely otherwise, tuned against TenneT's negative-hour counts rather than fitted, which the module's `SOURCES` say. `be_quarter`'s point is 15-minute windows and a rolling 12-month average, not a Belgian price curve. `_curves` now reads the house's currency instead of hardcoding NOK, which stopped both houses at the first slot close.
**Rejected:** fitting exactly to the yearly negative-hour count - a market-wide count isn't a per-hour probability. Forking `_curves` - it reads everything else from the house already.

### D-0312 · `nl_pv` and `be_quarter`: TN 400 V, real holiday calendars, their own price regimes

Both reuse `nordic_detached`'s twelve loads and simulators ("same generators", D9 §5.9) behind a `TN_400`, EUR site and their own presets (`nl/connection`, `be/fluvius`) with the country's calendar. Their benchmark wrappers take the shared year's start and weather events but not its Norwegian price regimes, which would overwrite the one thing each house exists to prove.
**Rejected:** their own synthetic year - shared fault and weather instants are what make runs comparable. Researching NL/BE fuse conventions - the fuse is wiring realism, not the house's point.

### D-0313 · A `ForecastHook`, mirroring `AccountingHook`, feeds D10's baseline from slot closes

`ForecastHook.close_slot(SlotClose) -> ForecastClose` is called from `_close_slots` off the same object as accounting; `plan()` folds its state into `EngineState.forecasts` and fires `baseline_ready` on its edge. `ForecastsAdapter` accumulates controlled loads' slot energy and updates `HourOfWeekBaseline` only when a window closes, then reads the confidence of the bin it just updated (the window's start, not the slot's end, which is the next bin). The engine imports neither accounting nor forecasts (INV-2). Affects D7 §5.2, D8 §5.6.
**Rejected:** folding it into the accounting hook - couples D10 and D11. `baseline_ready` as a level - D10 §8 says "first time".

### D-0314 · `weather_entity.py` joins the read-only-action allowlist; confidence decays linearly to 0.6 at 48 h

A weather entity's state holds only the current condition, so `WeatherEntitySource` calls `weather.get_forecasts` (hourly, `SupportsResponse.ONLY`), the fourth file on `READ_ONLY_ACTION_CALLERS`. Confidence is 0.9 for 24 h, then linear to 0.6 at 48 h and held there, so age alone never makes a forecast "synthesised". The physical outdoor sensor override (D10 §5.4) waits for `Inputs.outdoor_c` to be populated, which is D4's binding work. Affects D10 §5.4, §9 6.
**Rejected:** wiring the sensor override from the forecasts provider - reaches into D4's role binding from the wrong direction.

### D-0315 · `recorder_baseline.py` seeds from the site register; per-load sources and fits stay unwired

`async_seed` reads the import register's short-term and long-term statistics and folds them through `uncontrolled_history` into the same `update()` calls the live adapter makes. No controlled load's history is read yet, so the seed is D10 §2's `none` grade: biased high, conservative for the reserve. The live path already subtracts every controlled load's measured energy, so what the baseline learns from install on is exact. `fit_all()` isn't called; its consumer is D6's reserve. Affects D10 §5.2, §9 5.
**Rejected:** per-load sources now - a second recorder surface for a one-time bias the 28-day half-life works off anyway.

### D-0316 · `Inputs` carries `forecast_confidence` and `forecast_ready`

The runtime fills both from the real baseline and the engine republishes them in `ForecastStatus`. `Inputs.forecasts` is D5's narrow protocol, which deliberately has no confidence (D-0217). Affects D7 §4.1.
**Rejected:** importing `OFFER_CONFIDENCE` into the engine - the first crack in the one-way import rule.

### D-0317 · `rebuild_baseline` is a full reset, not a blend

`button.<site>_rebuild_baseline` (config, disabled by default) and `powerplan.rebuild_baseline` replace the baseline with a fresh one and re-seed. D10 §8's use case is a lifestyle change (new EV, new tenant), where the point is skipping the month-long wait. `rebuild_peak_history` isn't built yet and the services docstring says so. Affects D8 §5.5, §5.7.
**Rejected:** blending old bins at reduced weight - the half-life already is a continuous blend.

### D-0318 · The site review names the detected weather entity and the baseline's timeline

The review's "Forecasts" paragraph names the first loaded `weather.*` entity and, with a meter, that the baseline is offered after about two weeks. It doesn't count months of recorder history: that would be a throwaway recorder read at flow time. `detect_weather_entity` lives in `providers/forecasts/base.py`, since reading `hass.states` from `flow/review.py` breaks INV-3 (the grep test caught it), and the runtime uses it too. Affects D10 §6.
**Rejected:** querying the history span at review - a second recorder read for phrasing.

### D-0319 · `budget()` takes `controlled_planned_kwh`; projection and reserve switch at `BASELINE_CONFIDENCE`

D6 §2's formula needs the loads' planned energy over the window's remainder, which `budget()` can't compute: the tick sums `plan.kwh_between(now, now + t_rem)` over the plans and passes it as a defaulted seventh argument. `Plan.kwh_between` prorates envelopes; a `None` envelope counts nothing (INV-30). With a baseline at confidence ≥ 0.6 (`BASELINE_CONFIDENCE`, kept separate from D10's `OFFER_CONFIDENCE`), `projected = used + planned + baseline.energy_kwh(...)` and σ is the baseline's residual; otherwise the smoothed-power path is unchanged. The σ floor clamp holds on both paths (INV-62). Affects D6 §2, §3.
**Rejected:** passing `plans` into `budget()` - it runs before `AllocCtx` exists. Separate confidences for σ and projection - D6 §2 names one.

### D-0320 · `BudgetForecast` bridges D10 to D6's `Baseline` protocol

D6's `Baseline` wants a bare `confidence`, `energy_kwh(start, hours)` and `residual_sigma_w(t)`; D10's baseline takes a time argument for each. `Forecasts.for_budget(at)` binds one instant, like `for_planner()` (D-0217), and satisfies the protocol structurally, so neither domain imports the other. `Inputs.forecast_baseline` is the third field in D-0316's pattern, built from the same per-tick `Forecasts` the runtime already assembles. Affects D6 §2, D10 §3.
**Rejected:** handing `budget()` the raw `HourOfWeekBaseline` - ties D6's protocol to one concrete model.

### D-0321 · The tick memoises two recomputations that don't change between replans

Profiling the smoke tier (187 ticks/s against D9 §5.9's 500) found `_warnings` re-asking the same plan the same planned-kWh question every tick between replans, now cached per load on `plan.built_at`, and `_accounting_status` decoding the ledger's money through the generic reflective decoder every tick, now an `lru_cache`d constructor. About 8 % faster, results unchanged. The larger cost, `dataclasses.replace` across forty-odd state transitions, needs its own pass.
**Rejected:** hand-optimising `replace` now - forty call sites, each needing its own correctness check. Caching `LoadView.of()` - its inputs change every tick.

### D-0322 · The test suite runs on `pytest-xdist --dist=loadgroup`, with scenario fixtures grouped

xdist's default `--dist=load` recomputes a module-scoped scenario fixture on every worker that draws one of its tests (`test_phase0.py` took 25 minutes on four workers), and `loadscope` pins a whole file to one worker. `loadgroup` plus an `xdist_group` per module-scoped fixture fixes both: `test_phase0.py` runs in 67 s. The two thirty-day accounting runs (`controlled`, `twin`) were most of the suite's wall time on one core, so they run as two `spawn` processes via `ProcessPoolExecutor`: 29 minutes to 17. `forkserver` is blocked by `pytest-socket`, and `fork` from xdist's threaded worker can deadlock. The PR command gains `-n auto --dist=loadgroup`.
**Rejected:** splitting a scenario run by month - each tick depends on the last. xdist in `addopts` - a targeted three-test run would pay worker startup.

### D-0323 · `ZoneSpec` holds a zone's configuration; the engine builds a `Zone` from it every tick

A `Zone` needs this tick's prices and outdoor temperature, so unlike circuits and groups it can't be built once. `ZoneSpec` holds the subentry's half (members, sources, `never_substitute`, tuning) and `spec.build(prices, outdoor_c)` builds the tick's `Zone`, like `CircuitSpec.limit()`. `Engine.set_zones` and `_zone_constraints` mirror `set_constraints` and `_cycle_reservations`; `allocate()` already seeds any `Zone` from `AllocState.zone_choice`.
**Rejected:** rebuilding zones inside `allocate()` - the allocator decides, the engine composes. A mutable `update_prices` - every other per-tick constraint is a fresh value.

### D-0324 · The zone flow asks for members and which are never substituted; carrier and efficiency come from each load

`ZoneSubentryFlow` asks a name, the members (also the candidate sources), `never_substitute` and the five tuning numbers under Advanced, the same one-step-plus-review shape as groups and circuits. `runtime.build_zones` reads each member's `load.config.carrier` and, for a heat pump, its COP curve (`heat_pump.curve_of`); everything else is resistive, as D6 §6 says ("from D4"). No D4 type lets a household set a non-electric carrier yet, so zones built through the UI rank electric sources (a heat pump against resistive backup). The cross-carrier `Zone` logic is implemented and tested against hand-built sources. Affects D6 §6, D8 §5.3.
**Rejected:** a separate sources pick - doubles the form for a hydronic case D4 defers. A per-source efficiency field - meaningless without the carrier's price curve.

### D-0325 · `arbitrage` and `peak_shave` rank both ends of the horizon and simulate the state of charge once

`_candidates()` walks the price ranking from both ends together (Kth cheapest against Kth dearest) and stops at the first pair where `p_discharge × round_trip_eff − p_charge` doesn't clear the threshold; profit is non-increasing in K. Pairs aren't literal, since energy is fungible through storage: `_simulate()` walks the horizon once in time order, applying `peak_shave`'s forced reservation first and then the ranked sets, clamped to `[reserve_soc, max_soc]` and the inverter's limits. `peak_shave` reads negative `PlanContext.headroom` as the slots it must cover and forces the cheapest slots to charge for them. The battery defaults to `peak_shave` again (D-0308). Affects D5 §5.8.
**Rejected:** exhaustive pair search scored by clamped energy - O(n³) on a 190-slot horizon for no visible gain. Two separate simulations - the second could double-book slots the first claimed.

### D-0326 · The ladder's tick-level battery discharge and a battery shadow wait

D6 §5.3's "(design)" note, a stage ≥ 1 discharge before any comfort shed, is new allocator-walk logic whose placement relative to steps 3-8 the note doesn't settle, in code INV-1 governs tightly. `peak_shave` already protects the ceiling at the planning cadence. A battery has no registered shadow, so `shadow_for` answers `None`: cost shown, savings not (D11 §5.3). A battery's honest counterfactual is "no battery at all", closer to a whole-site question than a per-load one.
**Rejected:** building the tick-level discharge now - precedence code shouldn't be a rushed addition. A trivial idle shadow - not what a battery's savings mean.

### D-0327 · `_external_limits` bridges `Inputs.events` to `ExternalLimit`; the DSO provider and its UI are v1.x

`ExternalLimit` (D6 §5.8) and `Mode.DELEGATED` (D4 §5.2) were already built and tested. `Engine._external_limits(events, now)` turns each active `load_limit` event into one `ExternalLimit` from its payload, built fresh per tick like cycle reservations and zones. D1's `EventKind` is imported as `PricingEventKind` beside the engine's own. D8 already defers the DSO limit's configuration UI to v1.x. Note: the runtime doesn't yet hold an `EventStore`, so none of D1's event kinds reach a live tick; tests drive `_external_limits` with hand-built events. Wiring that belongs to the first work that needs a live event kind.
**Rejected:** a `providers/events/` module and a publish service now - DSO and aggregator shapes differ enough to build the wrong one.

### D-0328 · Tick and planning budgets are gated at 20 loads; the 500 ticks/s benchmark figure isn't met

`tests/perf/tick_budget.py` and `plan_budget.py` build a 20-load engine and gate P95 against D9 §5.1: tick 6.0 ms (budget 50), plan 14.6 ms (budget 500). They're marked `perf` and named explicitly in the command, since their filenames don't match pytest's default glob. D9 §9 8's ≥ 500 ticks/s for the full benchmark is a different property and isn't met: the smoke tier runs at 151 ticks/s. The profile is diffuse: `dataclasses.replace` across forty-odd call sites, `derive_rng` building a seeded RNG per draw (D9 §8's determinism depends on it), and tz-aware datetime arithmetic everywhere (a core convention). D9 §9 8 is annotated with the gap.
**Rejected:** lowering the assertion to the measured rate - the number is normative. A systemic rewrite now - cuts across the determinism and safety properties the design exists for.

### D-0329 · Four bugs a live install surfaced

(1) `build_site()` reads preset files and builds holiday tables, blocking I/O HA's loop detector flagged on every setup; `async_setup_entry` now runs it in the executor. (2) Load devices used the deprecated `via_device` tuple; the site device is registered up front in `Runtime.start()` so every load's `DeviceInfo` carries `via_device_id`. (3) One malformed `loads` entry in the store made `decode` raise and took the site down on every restart; each entry now decodes independently, and a dropped one degrades to `LoadState()` as a missing one already did. (4) `sensor.<load>_plan` read a `PlanSlot.w` that never existed; it reads `envelope_w`, keeping `None` distinct from `0.0` (INV-30). Each now has a test.
**Rejected:** fixing only the two crashes - the warnings name a breaking release or already cost latency.

### D-0330 · The site's own config entry gets `async_step_reconfigure`

The site had no gear icon: changing the fuse, meter roles or tariff target meant removing it. `async_step_reconfigure` restores every attribute `_assemble()` would set and re-enters at `name`, never the path menu. Seven schema functions gain a `values`/`default` parameter to pre-fill. The finish calls `async_update_entry` then aborts `reconfigure_successful`; the existing update listener reloads. `async_update_reload_and_abort` would reload twice. The stored fuse is numeric while the select needs `"63"`, so the restore converts back. Modifier and carrier options aren't pre-filled yet. Affects D8 §5.1.
**Rejected:** letting reconfigure change the onboarding path - adds steps a site never walked; a different, larger flow.

### D-0331 · The test pipeline stops repeating work

No `core/` change, no test removed, no assertion changed (D9 §5.13). (1) Benchmark spans run in `spawn`ed processes (`POWERPLAN_BENCH_PROCESSES=1` keeps them in-process for a profiler): smoke 662 s to 310 s, same result. (2) The determinism test runs its two runs concurrently and still compares digests. (3) `tests/conftest.py` schedules the groups and tests `tests/durations.json` names longest-first. (4) `tests/scenarios/cache.py` caches every scenario result under a SHA-256 of `core/`, the test support code, the asking module, the lockfile, `pyproject.toml` and the Python version; `POWERPLAN_SIM_CACHE=off` bypasses it, and the determinism test's second run is never cached. (5) CI splits into `lint`, `ha`, `core`, `scenarios`, `bench` and `coverage`, with a nightly uncached run. PR command: 24 min cold to 20, 8.5 min warm.
**Rejected:** comparing one run against the committed baseline for determinism - every in-tolerance change would force a re-baseline. Caching inside the benchmark tool - it measures time.

### D-0332 · The HACS limitation sits in the README until `docs/limitations.md` exists; the brand generator stays in `tools/brand/`

HACS's blank store icon (hacs/integration#5171) goes in the root README's "Known limitations" until the docs tree exists, then moves. `tools/brand/make_brand.py` reads Inter from `tools/brand/fonts/` (from `npm pack @fontsource/inter`) and writes to `tools/brand/out/`, both git-ignored; copying the six PNGs into `brand/` is a manual step so a regeneration never replaces a shipped image unseen. `quality_scale.yaml` marks `brands: done`.
**Rejected:** a one-line `docs/limitations.md` stub - ships before the docs tree has headings and link tests.

### D-0333 · The incremental tick: byte-identical and 11 % faster

Every change is pure and keyed on identity or stamps: the evaluator keeps `level()`/`state()` until history moves; `LoadCtx` and `KindCtx` are built once per load per tick; a step that would write back what a state already holds returns it as is; `model.epoch()` caches the last `timestamp()`; `free_blocks` filters its previous answer; `RollingStd` keeps its intervals; `LoadView.of` copies only params. D9 §9 13's gate: `POWERPLAN_DIGESTS` makes the cache record every digest, and `tools/digests.py --against <rev>` fails on any moved result; CI runs it on PRs labelled `speed`. All 22 digests identical. One simulated day: 196 → 218 ticks/s, planning −25 %. `gc.freeze()` adds 1 %. About 27 % of a tick is dataclass `__init__`, and most of the rest is `replace` on states that genuinely change every tick, so 500 ticks/s isn't reachable this way (see D-0334). Affects D7 §5.1, D9 §5.13, §9 13.
**Rejected:** a committed `digests.json` checked on every PR - every in-tolerance change would force a re-record. A `TickClock` threaded through every signature - the epoch cache gets most of its gain.

### D-0334 · mypyc isn't adopted: byte-identical results, but 1.00-1.08× faster

The whole `core/` (and then the simulators and runner) was compiled with mypyc on CPython 3.14 in scratch copies and compared side by side with pure Python. It needed seven patches to mypyc itself to be faithful: annotations as source text (mypyc builds them from type objects, which segfaults on `Snapshot`'s `TYPE_CHECKING` forward references and silently breaks `state_codec`'s `get_type_hints`), non-native exception subclasses, `Protocol` kept among bases, CPython's compensated `sum()`, a `Final` float tuple read, and pickling of native frozen dataclasses. Measured: 1.00-1.04× on three scenarios, 1.08× at best, one benchmark day 1.04×. `perf` shows 27 % of samples in the stdlib-generated dataclass `__init__`, 42 % in interpreted code called from compiled code, ~17 % allocation and GC; mypyc speeds up a small share of a tick built from frozen dataclasses, tz-aware datetimes and `Decimal`s. A mypyc compiling dataclass methods too would cap near 1.4×. Affects D9 §5.13.
**Rejected:** adopting it for 4-8 % - seven compiler patches pinned to one release, a 5-8 minute build and a second artifact to keep equal, for a gain inside the machine's noise. Cython - meets the same dataclasses and datetimes.

### D-0340 · Assembled words live in four `selector` vocabularies; `flow/text.py` formats numbers per language

Every word Python assembles into a label is a translation in `selector.text`, `selector.tariff_text`, `selector.review` or `selector.load_text`, since hassfest's schema has no free-text section. `flow/text.py::Text` reads them in `hass.config.language` (D8 §5.15 H7). `nb` groups thousands with a no-break space and uses a decimal comma; other languages get English numbers, as HA gives them English words. Money gets a symbol per shipped currency and its minor unit (øre, cent, p…); an unlisted currency shows its code. A price keeps its written scale: Tensio's 0.3604 is "36,04 øre/kWh". Affects D8 §5.11, §5.15.
**Rejected:** a Python `{"nb", "en"}` table - words outside the translation files are how the English leaked in. `babel` - a new requirement for two languages.

### D-0341 · `TariffSummary` covers every tariff root; the country's generic tariff shows only as "not listed"

`loader.summarize(spec, at)` replaces `render_plain_language` with data: the metric's shape, bands, Linear's price and free kW, eligible filters and weights, contracted limits and whether they trip, the grid energy charge, source, verified date and whether anything is assumed. `flow/text.py::tariff_table` renders it, so every shipped market can be checked against a bill before saving (INV-67). The generic preset appears only as "Finner ikke mitt nettselskap". Affects D2 §3, §6.
**Rejected:** summarising step tables only and saying "see your bill" otherwise.

### D-0342 · `step_<i>` is read in both spellings; nothing is migrated

`runtime.step_index()` reads `step_<i>` and the older `step:<i>`, used for the stored target, the restored select and reconfigure; an entry keeps the old spelling until the site is saved again. The select carries the chosen step's bounds, fee and currency as attributes, since a state translation takes no placeholders (H1). Affects D8 §5.15.
**Rejected:** a config-entry migration - the restored recorder state needs the reader anyway.

### D-0343 · The advice state is the first warning, else the first info; the charging session is read from the plug edge

`sensor.advice` is an enum over `all_good` and D2's advice keys; its state is the first `warn` item in the evaluator's order, else the first `info`, else `all_good`, never unknown. `sensor.<load>_session` is `no_car · waiting · charging · done`: `done` on the latch, `no_car` unless the engine's last plug edge says connected (a dropped link keeps the last state), `charging` when the car draws. The engine's reason stays as an attribute. Affects D8 §5.15.
**Rejected:** a `connected` field on core's `Demand` - a core field for a label.

### D-0344 · Carriers get a step id each; `unsafe_switch` becomes reachable

The carrier step's title was filled with the carrier's key; `carrier_<gas|district_heat|oil|pellets>` join `modifier_<key>`, both generated from their registries. In the load flow `derive()` now runs inside the `try` that catches `AnswerError`, so the water heater's `unsafe_switch` (INV-64) names the field instead of failing the step. Affects D8 §5.15.
**Rejected:** one carrier step titled with the translated name - a lower-case name looks like a key.

### D-0345 · Codes stay codes: Nord Pool areas, price formats, time zones

A registry `SELECT` gets a translation key only when every option can be one (hassfest's `[a-z0-9_-]`), so `NO3` shows as itself. Price formats show the integrations' own brand names in both languages. The time-zone list drops tzdata's lower-case file entries (`localtime`, `posixrules`). Affects D8 §5.15.
**Rejected:** naming the Nord Pool regions now - the step is rebuilt later, and a key can't be `NO3`.

### D-0346 · What the text tests accept as "the same in both languages" and as "English"

D8 §9 18a's allow-list: words identical in both languages by construction (PowerPlan, Nord Pool, OK, LFP, kW…), whole numbers with a unit, and brand-named price formats. 18c's "no English word in nb" is a list of about ninety English words that aren't Norwegian, scanned after removing the household's own names, grid companies, time zones, URLs and inline code. Numbers: no point decimal in `nb`, no comma decimal in `en`.
**Rejected:** a dictionary-based language detector - a dependency, and a device named in English would be a false alarm.

### D-0350 · The period seed: live windows first at setup, the recorder's on the rebuild button; a seeded window is its own counterfactual

`_seed_peak_history` runs after the first tick of every setup and from `button.<site>_rebuild_peak_history`: the register's hourly statistics for the open period (D-0352) become windows at the tariff's length and fold in under the lock. Setup adds only windows the history lacks, so a live-closed window is never overwritten; the button replaces everything it has. Overrides survive both (D2 §9 16). Every window a seed adds also goes to the counterfactual book unchanged: nothing was steered then. Without that, a site created on the 22nd bills the month's real peaks against a counterfactual that starts on the 22nd and reports negative capacity savings. Affects D2 §5.12, D11 §5.4, D8 §5.5.
**Rejected:** seeding once per period - the recorder can't fill a gap the live meter left either. Always replacing - a wrong row placement would overwrite good live windows.

### D-0351 · A fresh baseline is one that has folded no window; `seed()` records its reconstruction

The startup guard is `baseline.state.last_update is None`; `not baseline.state.bins` was never true, since the baseline materialises 168 empty bins, so a fresh site never seeded. `HourOfWeekBaseline.seed(history)` folds every window through `update()` and records `history.reconstruction`. The runtime passes every configured load as a `LoadSource` with no entity, so the mark says `none` (D-0214) where no loads would say `full`. Affects D10 §3, §5.2.
**Rejected:** returning empty bins until the first update - changes the persisted shape of every restored baseline.

### D-0352 · Hourly statistics only, each row placed by the register's own reporting cadence

`async_register_history` reads the register's hourly `sum` rows and places each at `S + 1 h − min(c, 1 h)`, where `c` is the median gap between the last 50 state rows whose value changed; a value republished after `unavailable` isn't a report. With fewer than five gaps, rows sit at `S` (D3 §5.3). A statistics row is filed under its hour's start but holds the register at the last state inside it: for an AMS meter reporting once at HH:00:10 that's S, for a fast register S + 1 h. Counting republished values as reports put the reference month at 8.70 kW instead of 8.98. Affects D3 §3, §5.11; D2 §5.12.
**Rejected:** scoring both placements against power statistics - needs a power role. The 5-minute table - two tables and a seam for no reported case.

### D-0360 · "On record": what release and restore undo, and when the lifecycle writes

INV-26 and INV-27 (PLAN §7 dec. 30) need a record and a value to put back. (1) `LoadState.prior` records, per role, what the device held just before powerplan's first write since it last let go; a later write never replaces it. (2) `release()` and `restore()` are one undo: with a record they write it back (urgent, past dwell and interval) and clear it once held; without one they do nothing. `restore()` adds the restore dwell (INV-29). A shed left in the store with no record is handed back the old way. (3) `release_all`/`restore_all` (startup, unload, stop, a removed subentry, the `release` service) act only on loads under control: site on, not in safe mode, load `auto` or `force`. A site that's off writes nothing. (4) Since release undoes every write of ours, a plan's coast is undone on the edge to off too. A start used to write every load's hand-back value in observe, whatever the device held and whoever set it. Affects HLD INV-26, 27, 29, 48; D4 §4.1, §5.1, §5.2, §5.4, §5.5, §7; D7 §5.5, §8.
**Rejected:** the kinds' hand-back values gated on the last sent value - releasing a paced charger would still write 32 A over the household's 10 A. A stack of earlier values per role - an earlier write of ours never needs restoring.

### D-0361 · The site switch's position is recorded every tick and read back before startup writes

The tick records `edges["site_active"]` from the switch, and `_mode_edges` compares against it; `Runtime.start()` sets `active` from the record before step 4 of D7 §5.5. Nothing wrote `site_active`, so the site→off release (PLAN §7 dec. 20) never fired; and the switch entity restores only after platforms load, so startup read the entry's "start in observe" instead of what the household last set. Affects D7 §5.5.
**Rejected:** reading the switch's restore state in `start()` - needs the entity id before the platform exists.

### D-0362 · The tick reads every bound entity by id; a stale role carries its `since`

`LiveDevice.reads` uses `DeviceView.from_states(hass, bound.entity_ids)`. The reference tank's power and energy sensors live on no device (a template and an `integration` sensor), so a device-scoped view read them as missing from the first tick; the flow binds off-device entities on purpose. `LoadState.stale_since` latches when a bound role stops answering, and `Health.transient_since` is the earlier of it and the gate's clock, so a stale load can escalate. Affects D4 §4.1, §5.9, §7.
**Rejected:** a device view patched with the off-device bindings - two reads of one thing.

### D-0363 · Observe decides against the device and reports each would-be value once

Row 1 runs row 3 first in observe: a device already at the value is `same`. An observe decision stores its value in `GateState.observed` (persisted, cleared by a write), and the engine passes it to the executor only when it changed, so the log is one line per change, across restarts. `ApplyResult.current` puts the old value on the line: `old → new`. Observe was logging one line per load per tick (11 366 in three hours), including "would write 21.0" to a heat pump already at 21.0. Affects D4 §4.1, §5.10, §7.
**Rejected:** de-duplicating in the executor - forgets at every restart, and the executor has no logic of its own.

### D-0364 · A load subentry update swaps the load in place; entities are added once

`_update_load` rebuilds the `Load` and its device and swaps them into `SiteBuild`, keeping the `LoadState`, knobs, meter rows, plan and entities; accounting refreshes the load's params and shadow. `_add_entities_for` adds only unique ids not already added, and `LoadEntity.load` reads the current `Load` by id. Remove-then-add logged an ERROR per re-registered entity and lost the load's mode, knobs and state. Affects D7 §2.
**Rejected:** removing entities first - ids, dashboards and history would churn on every reconfigure.

### D-0365 · A one-time listener forgets itself when it fires; the store's `schema` stamp isn't a load

(1) `_track_once` wraps `homeassistant_started` and `homeassistant_stop` and removes its own unsubscribe before running, since HA drops a one-time listener on firing and unsubscribing again logs an ERROR. (2) `from_sections` decodes `loads` without its `schema` key. (3) `stop()` stays once-only, but an unload after `homeassistant_stop` still unloads the platforms, or a later setup added every entity twice. Affects D7 §5.5.
**Rejected:** catching the error around the unsubscribe - the log line is HA's own.

### D-0366 · The read-back reads a load's role through its bindings

`StateReader` is `(load_id, role) → value`; `Runtime._read_state` answers with `device.reads(now).current_of(role)`, the same reading the next decision makes (attribute, scale, quirks). Amends D-0141. The entity-state reader compared a climate's `heat` with 22.0, so every setpoint write would have counted a deviation; the tests' own reader was already correct, which is why nothing caught it. Affects D4 §5.10.
**Rejected:** resolving the binding in the runtime from an entity id - one entity can carry two roles.

### D-0370 · A `DeviceCall` carries `device_id` beside its `entity_id`

`DeviceCall.device_id` and a `target` property (`{"device_id": …}` when set, else `{"entity_id": …}`); `entity_id` stays as the read-back's witness (INV-22). `BoundDevice.device_id` comes from the subentry in `runtime.device_from_subentry`. `easee_cloud` writes `easee.set_charger_dynamic_limit` with whole amps and `time_to_live: 0`, and is unaddressable without a device id. Affects D4 §5.10.
**Rejected:** `bind(bindings, device_id=…)` - every profile takes an argument one uses. An optional `entity_id` - a call with no witness.

### D-0371 · Fixtures written from an integration's source live in `captured/`, in the capture format, and say so

`zaptec_charger.json` and `easee_cloud_charger.json` are hand-written from the integrations' source (zaptec v0.8.7, easee_hass v0.9.74) in `tools/capture_fixture.py`'s format, with a `source` key and `written_at`, no `captured_at`, a `device_id` and, for Zaptec, the installation as a nested `parent`. The production loader has to read them (D9 §9 7), and the keys tell them apart from real dumps. The Easee dump includes the three disabled-by-default sensors the profile asks to enable. Affects D4 §5.9.
**Rejected:** `tests/fixtures/formats/` - that's for format-adapter payloads.

### D-0372 · Both cloud chargers stop and start on the limit alone, via a `limit_pauses` capability

Neither profile binds `ENABLE`. Zaptec's *Charging* switch is unavailable whenever its command is invalid, and its off leaves `Connected_Finished`, which would park every pause as a finished session. Both sources say the limit is the switch (0 A holds, 6 A or more charges). Both matches declare `limit_pauses`; `ev.derive` materialises it, and the type builds `MODULATE` with no enable role, so a stop is one write at 0 A and "enabled" means the limit is at or above `min_a`. Affects D4 §5.9.
**Rejected:** binding the switch and treating an available `connected_finished` as a pause - rests on an entity also unavailable when a poll fails. Inferring "no enable" from a missing read - a fixture could switch it off.

### D-0373 · A charger's vocabulary reaches the core as the core's words; an unmapped status is a lost link

`SessionState.status_word` maps states to `offline`, `disconnected`, `car_connected`, `charging` and `completed`, words `types/ev.py` already uses. `ChargerDevice(BoundDevice)` rewrites the status read to that word and applies the link-loss rule. `StatusVocabulary.state` returns `LINK_DOWN` for an unknown word (INV-15); `SessionState.UNKNOWN` goes. A second charger is a second table, not a conditional (D4 §5.11). Affects D4 §5.9.
**Rejected:** adding each charger's words to the core's sets - every charger would edit `core/`, and words would collide.

### D-0374 · The Easee cloud re-arm is the read-back

After a plug-in or reboot the charger resets its dynamic limit, the sensor reports it, row 3 sees it differs from the grant, and the held limit is written again. The integration drops a call whose current equals its own record, which is the sensor's source, so a blind re-send can't reach the charger when the sensor is stale anyway. The reset value isn't documented; the test's fake uses the maximum, marked assumed. Affects D4 §5.9, §5.10.
**Rejected:** marking the limit unknown for a tick after plug-in - edge memory in a stateless provider, ending in a call the integration drops.

### D-0375 · The runtime raises each load's gate to its profile's row

`Quirks.raised(cfg)` lifts tolerance, interval and settle to the profile's floors, and `runtime.load_from_subentry` applies it to the load's gate. The profile's row had only reached tests; no profile was stricter than its kind until Zaptec's 900 s. Existing loads get identical gates. Affects D4 §5.10.
**Rejected:** three new `LoadConfig` fields for numbers that belong to the profile.

### D-0376 · `DeviceView` knows its parent; the tick reads bound entities that live off the device

`DeviceView.parent` is the `via_device`'s view. `get()` falls back to it; `find()` doesn't, so a parent's entities never answer another profile's heuristics. `LiveDevice.reads` appends a `from_states` view of bound entities the device doesn't own. Zaptec's *Available current* is on the installation device, and heat-pump sensors from other devices need the same. Affects D4 §5.9.
**Rejected:** merging the parent's entities in - a Z-Wave controller's entities would join every thermostat's view.

### D-0377 · `zaptec_slow_trim`: the cloud takes every write; a change inside 15 minutes may drop the session

`ZaptecChargerSim` wraps `EvSim` behind the installation's *Available current*: every write lands, the read-back is prompt, 0 A pauses, 6 A or more resumes. A change less than 900 s after the last is counted and interrupts charging with a seeded probability of 0.25 (assumed), per Zaptec's note that frequent changes may interrupt a session. The scenario asserts `over_target == 0`, no raises inside 15 minutes, and at least one such trim.
**Rejected:** a sim that ignores a second change inside the window - Zaptec doesn't refuse, and urgent sheds would be modelled as lost.

### D-0380 · The tank shadow's dial is `anchor_c`; η paid on the way in

`TankShadow` holds `anchor_c` (`min(ready_temp_c, max_c)`, D-0203) with a 2 K hysteresis, heats at nameplate over `C_tank` and loses standby and draw-off over `C_water = C_tank · η`, in one-minute steps (D-0177). `draw_off_of(params)` builds the draw-off profile in one place for the sensorless model and the shadow; the adapter fills `ShadowCtx.draw_off_kwh` per slot. One `C_tank` for both terms would understate every kWh by 2 %. An idle day: 1.469 kWh against the simulator's 1.443. Affects D11 §5.3.
**Rejected:** `ready_temp_c` directly - `anchor_c` is already bounded and is the sensorless model's anchor. A per-tank hysteresis question - changes when reheats happen, not how much.

### D-0381 · A tank shadow takes a measured level once and is never pulled onto a steered one

`TankShadow.reanchor` adopts `level_now` only while it has none. A plain tank's thermostat keeps the shadow in its band, so there's no drift to correct, and the level powerplan steers the real tank to (45 °C most of the day) is the difference being measured; pulled onto it, the shadow would book a 10 kWh reheat no plain tank needed. `_first_level` falls back to what `init` would give (`None` for a tank). Note: `_blind_for_a_day` measures time since the last anchor, not time without a level, so thermal shadows are re-anchored daily in `auto`; fixing it moves the thermal loads' money columns and is left for its own change. Affects D11 §5.3.
**Rejected:** re-anchoring as §5.3 says and letting the thermostat recover - the recovery is the spurious reheat.

### D-0382 · `legionella_active` is the tank's in-progress latch; the shadow keeps its own trajectory through it

`SlotLoad.legionella_active` comes from the tank's `legionella_in_progress_since` at the slot's close and fills `ShadowCtx.legionella_active`. While set, the shadow's kWh for the slot is the real slot's, so cost and counterfactual match; its level carries on under its own thermostat, leaving the cycle where a plain tank would be. The latch opens with the 24 h lead window, so up to a day in seven shows zero tank savings, the conservative direction. Affects D11 §4, §5.3.
**Rejected:** passing through only the slots the element drives - needs a new load-state field for a savings figure, the wrong direction for INV-68.

### D-0383 · The schedule shadow divides `hours_per_day` by 24 every day; the idle shadow carries an unused SoC

`ScheduleShadow` draws `nameplate · hours_per_day / 24 · dt`, reading the same subentry key `store_kind_of` uses; a DST day runs 23/24 or 25/24 of the quota. `IdleShadow` draws nothing and carries the measured SoC so its state has the common shape. Affects D11 §5.3.
**Rejected:** a per-day length - needs the site zone in the shadow for ±4 % on two days a year.

### D-0384 · `tests/sim/tank.py` served every draw twice

`DrawProfile.litres_at_55(t0, t1)` read the draws of the day before, `t0`'s day and `t1`'s day, and within one day that's the same day twice: 270 L a day for three persons instead of 135. It now reads each day once, with a tick-by-tick test. Found because `observe_calibration` with the new tank shadow read a calibration error of 0.455. Every scenario with a tank moves, and the smoke baseline is updated once with a changelog line.
**Rejected:** dropping the tank from `observe_calibration` - narrows a test to make a change pass. Doubling D4's profile - the simulator was the one breaking its own spec.

### D-0390 · A modifier that replaces the energy price runs first

`chain_from` puts every modifier whose component is `spot` (`fixed_price`, `export_price`) ahead of the rest; the others keep their order. A site that ticked VAT before Norgespris composed VAT on spot and then replaced spot, pricing Norgespris at 0.40 + 25 % × spot instead of a flat 0.50 (it's VAT-inclusive by law). Stored order is tick order, not tax law, and sorting fixes every entry without a migration.
**Rejected:** migrating stored entries - `chain_from` makes it moot.

### D-0391 · A form list's nested selectors are plain mappings, for the 2026.3 floor

`_period_fields`, `_tier_fields` and `_rate_fields` write each `ObjectSelector` field as a dict. HA 2026.3 validates nested fields with a function that takes only mappings; the fix accepting `Selector` instances (core PR #170453) came later. Tests importing current HA don't show it.
**Rejected:** instances until the floor moves - the manifest promises the floor.

### D-0392 · A meter role's unit and state class are checked on submit

`_ROLE_FILTERS` carries each role's device class, units and, for a register, cumulative state classes, and `meter_data` raises `StepError` naming the field on a mismatch. The picker filters on device class only: the floor's entity selector has no unit filter, and no version filters state class.
**Rejected:** a unit filter on newer lines only - a filter that changes shape between versions.

### D-0393 · A cross-field bound is declared per questionnaire and checked after coercion

`Questionnaire.bounds` names which answer must sit between which others (floor heating's comfort between min and max; the tank's temperatures against comfort min and max). `_check_bounds` raises `outside_bounds` on the value's field, only when the household answered both sides. Declarative, in the core, with no HA import (INV-49).
**Rejected:** checking in `flow/load.py` - validation belongs with the schema.

### D-0394 · `generic_switch` never claims a config or diagnostic entity, and a light needs a power sensor

`EntityView.entity_category` carries the registry's category, and `generic_switch` drops `config` and `diagnostic` entities before matching; an on/off `light` counts only if its device has a power sensor. A network access point's status LED was being offered as a load. Affects D4 §9 16.
**Rejected:** a manufacturer denylist - the registry already states each entity's purpose.

### D-0395 · A derived default shows what `derive()` would make of it; leaving it isn't an override

`suggestions()` runs `derive()` on the answers so far and shows a derived-default question's value as the suggestion. `answers_from_form` drops a field equal to its suggestion before validating, so the derivation keeps following the other answers (a floor's comfort follows its area). The same mechanism covers Nord Pool's publication clock and the per-phase limit. Affects D8 §5.15.
**Rejected:** storing whatever is submitted and re-deriving only on reset - freezes values nobody chose.

### D-0400 · The entity pass covers the site and home entities; per-appliance entities wait for device attachment

The device-attachment spec moves per-load entities onto the appliance's own device with a smaller set, as separate work. This pass: site entities and translations, window names by `window_min`, kW display precision, `stage` numeric and diagnostic, the savings name, the peak warning's next window, `sensor.<load>_measured`'s default-enabled flag (D-0403), the home device's info, plus recorder and decoding fixes that touch any entity. Affects D8 §5.15.
**Rejected:** building the full per-load map now - entities built in the old shape would have to be undone, and INV-50 guards removals.

### D-0401 · `_accounting_status` decodes every field the hook encodes

`AccountingStatus` had fifteen fields and the hook encoded them all, but the engine decoded four, so every money sensor's components and history read `None` and `last_reset` had no month start. Every key is decoded now; the hook also sends `month_start` and `since`. Affects D8 §5.5, §9 14.
**Rejected:** backfilling old status blobs - the next slot close republishes the section.

### D-0402 · The recorder-volume budget follows the state that changes; two exemptions, each with a reason

`peak_warning`'s `next_window_start` re-sorted several times a tick with two windows over target, so it joins the volatile attributes. `sensor.<load>_session` exceeds budget because its state toggles near the simulated charger's 6 A cliff, a real state change; damping it is per-load state logic for the device-attachment work. `event.<site>_events` is one row per domain event by contract. Both exemptions are named in the test with their reasons (D8 §9 19).
**Rejected:** fixing the session hysteresis here - it's appliance-entity state logic.

### D-0403 · `measured`'s power-role rule is the registry default, never existence

`LoadSensorRow.enabled` becomes `Callable[[Load, Runtime], bool]`, like `meter_health`, checked against a bound power role. HA reads the default only at first registration, so an existing `sensor.<load>_measured` keeps its state; only new loads without a power role start disabled. Gating existence would silently remove entities (INV-50).
**Rejected:** reading `measured_w` at construction - no snapshot exists yet, and a transiently unavailable role would read as absent.

### D-0410 · An entity id without the device-name prefix comes from `suggested_object_id`

A preset `self.entity_id` becomes `suggested_object_id` on registration, which the registry ranks after a user rename and before the translated name (which is device-prefixed when `has_entity_name=True`). HA's own collision handling adds `_2` as needed. Affects D8 §5.16.
**Rejected:** another route to `suggested_object_id` - `self.entity_id` is the only hook before registration.

### D-0411 · Priority becomes three fixed numbers, 15 / 30 / 45, split at the midpoints

The `priority` select (Lav · Normal · Høy) maps to 15, 30, 45; a stored number rounds at 22.5 and 37.5. Every type's default lands where D4 §6 would lead a household to expect: EV, pool pump, sauna, cycles → Lav; ventilation, floors, radiators, battery → Normal; water heater, heat pump → Høy. Affects D4 §5, §6, §9.
**Rejected:** five levels, or the free number with a select over it - the walk's `(priority, load_id)` tie-break already orders loads on one level.

### D-0412 · `always` stays a strategy; it leaves the household's select only where the type has a real alternative

The spec folds "Alltid på" into `control = Ikke styr` (`mode = off`), which is right where the type can be price-steered. For `generic_switch`'s on-call subtypes (sauna, hot tub, other), `always` is the right model for something started by hand: no plan, capacity still governs (HLD §3). Folding them into `off` would silently drop fuse protection from 6 kW loads. So `always` stays registered, the strategy select is hidden for those subtypes, and they keep `control = auto`. Migration moves `always` to `Ikke styr` only when the type has another strategy. Affects D4 §5.2, §6.7, §9; D5 §3, §6; D8 §5.16.
**Rejected:** applying the spec literally everywhere - a silent regression on the loads where it matters most.

### D-0413 · `control` keeps all five `Mode` values; three lead the list

The merged `control` select keeps `auto`, `force`, `observe`, `delegated` and `off` (labelled Ikke styr), with `observe` as Prøvemodus and `delegated` as Styres av noe annet. `observe` still computes, logs would-be writes and calibrates; `delegated` still reserves nameplate for an outside controller. Affects D8 §5.16.
**Rejected:** trimming to three - `select.<load>_mode` is the only per-load way into `observe` and `delegated`.

### D-0414 · Comfort-override detection reuses the gate's record of its own writes via HA's `Context`

`writegate.py` sends each command under an explicit `Context`, and `GateState.last_context_id` records it. A setpoint whose state carries that id is our write settling; one that doesn't is the household's, once the record is reconciled after a restart. Before that it's held, neither adopted nor ours. This is what INV-27's "user-originated only" needs, using H.2's existing record. Affects D4 §4.1, §5.4, §5.10; D8 §5.16.
**Rejected:** comparing state against what we commanded - can't tell our eco setpoint from a hand-turned dial after a restart, which is the setpoint-walk incident.

### D-0415 · A hardware device's removal detaches our entities; it never deletes them

HA deletes an entity on device removal only when it belongs to the removing integration's own entry; ours are kept with `device_id = None`. So the runtime listens for device removal among its bound devices, creates the fallback device, re-points the load's entities to it and raises a repair. No entity id, history or statistic changes: the recorder tables carry no `device_id`. Affects D7 §5.3, D8 §5.16.
**Rejected:** recreating the entities on the fallback device - removal and re-adding is what loses history.

### D-0416 · The fallback device is the old `load_device_info`, now the exception

The fallback device (the load's own identifiers, `via_device_id` = the site) is kept as is, used when a load has no hardware device and while a removed device awaits re-attachment. Its model becomes the translated type name. Affects D8 §5.16.
**Rejected:** a new identity or icon for it - nothing asks for one.

### D-0417 · The migration's writes are ordinary gate writes, after release and restore

The one-time comfort write in the device-attachment migration runs in setup after `release_all` and `restore_all` and before the first tick, as a normal `SETPOINT` decision through the gate. While the site is off it's skipped, and the device's own setpoint becomes the target on the first `auto` tick; a migration write is exactly what puts a fresh `last_context_id` on record. Affects D7 §5.5, D8 §5.16.
**Rejected:** writing at migration regardless of site state - a site left off must stay silent through an upgrade.

### D-0418 · The brand icon as entity picture replaces the "PowerPlan-" prefix

An appliance entity on a hardware device gets `entity_picture = /powerplan_static/icon.png`, served from a static path registered in `async_setup`; its name has no prefix, so its entity id is HA's default and D-0410's helper isn't needed. The picture marks the row wherever it's drawn without cluttering the name. HA's own brand endpoint needs auth or a rotating token an `<img>` can't carry. Entities on PowerPlan's own devices have no picture. Affects D8 §5.16.
**Rejected:** a custom icon set via a frontend module - loads before every frontend, and at 24 px the brand is bars and a bolt, indistinguishable from MDI. Keeping the prefix - clutter in every row.

### D-0419 · `device_missing` is fixed in the gear flow, so the repair isn't fixable

`device_missing_<load>` is an ERROR repair pointing to the appliance's "Endre oppsett". Reconfigure opens on a device step when the bound device is gone, re-matches roles with the type kept, then asks the usual questions; `Runtime.settle_devices()` moves the entities back, removes the empty fallback device and clears the repair. A repair fix flow can't open a subentry's reconfigure, and one that only confirms would read as fixed while the appliance stays uncontrolled. Affects D8 §5.16.
**Rejected:** a repair flow that asks for the device itself - a second copy of the gear flow's steps.

### D-0420 · The override test: context, then our value, then settling, then the first sighting

`gate.setpoint_origin` says whose change a setpoint is. Ours if it carries our last write's context or equals the value we last wrote, within tolerance. Held while our write settles, or before the first sighting after a start (which is only recorded). Otherwise the household's: it becomes the subentry's `comfort_c`, joins `manual_overrides` and applies next tick. Context alone fails for a sleepy Z-Wave thermostat reporting after HA's five-second context window. A persisted `reconciled` flag would never turn true for a load we haven't written since start. Affects D4 §4.1, §9 28; D8 §9 28.
**Rejected:** context only - can't tell a late report of our write from a hand.

### D-0421 · No migration for device attachment: nothing is released yet

D8 §5.16's migration steps, merge repair and golden-registry test aren't built: no released install exists, and a new install gets the new entity set directly. INV-50's merge clause has no case yet. Affects D8 §5.16, §9 25.
**Rejected:** building it anyway - tested against a store shape no user has.

### D-0422 · Priority: the select shows the nearest level; derived numbers stay

`select.<appliance>_priority` shows the level nearest the stored number and writes that level's number when chosen. `derive()` keeps each type's own numbers (car 10, tank 40, heat pump 50), so allocation doesn't change: snapping would make tank and heat pump equal and move every digest. Affects D8 §5.16, D4 §6.
**Rejected:** snapping every derived priority now - an allocation change dressed as a screen change.

### D-0423 · `plan_status` adds `observing` and `idle`; its `reason` is the engine's

Beside D8 §5.16's states, `observing` (effective mode `observe`, including a site switched off) and `idle` (the load wants nothing: tank full, room warm). Precedence: device, override, mode, the car's session, shed, idle, then running or waiting. `reason` is the engine's `action_reason`, since the frontend shows attributes untranslated. Every attribute of the merged rows keeps its name, so no automation loses a key. Affects D8 §5.16.
**Rejected:** mapping observe to `not_controlled` and a satisfied load to `waiting` - both untrue on the entity a household reads first.

### D-0424 · Where the entity set differs from D8 §5.16's table

(1) `temp_min`/`temp_max` exist for every thermal type with a target, even with a bound `floor_min_limit`, because the profile writes the configured floor to that role (INV-64). (2) No battery `charge_min`: the kind reads its reserve at build time. (3) No strategy select for `generic_switch`: one choice remains. (4) `energy` is diagnostic and enabled. (5) `measured_power` only where the power role isn't on the appliance's own device. (6) `appliance_cycle` keeps `run_now`. (7) No appliance binary sensors. Affects D8 §5.16.
**Rejected:** for (1), reading the device's floor role back as the source - changes INV-64's provisioning.

### D-0425 · The gear flow asks level 3 only; `ENTITY_SETTINGS` says which is which

`const.ENTITY_SETTINGS` lists, per type, what an appliance entity owns (comfort, floor and ceiling, follow presence, charge targets, hours per day, ready by, run-now limit). The gear flow doesn't ask those, keeps their stored answers, leaves strategy and priority out of the review and the re-derive diff, and reads them back under a link to the device page. The add flow still asks them as starting values. The map lives in `const.py` to avoid an import cycle, and a test checks every knob's parameter is in it. Affects D8 §5.16, §9 29-31; INV-66.
**Rejected:** deriving the map from `load_entities` - circular import.

### D-0430 · What the grid company's preset prices isn't offered as an add-on

The add-on step comes after the grid company and omits add-ons the preset already prices (Tensio's day/night `tou_schedule`), naming them instead: "Already included from your grid company: …". On reconfigure a hand-ticked copy is dropped in favour of the preset's numbers. `_preset_modifiers` had let a ticked add-on silently replace verified numbers. `SelectSelector` can't disable one option, so leaving it out and naming it is the closest. Affects D1 §6, D8 §5.15.
**Rejected:** offering them ticked with a manual override - that's the custom preset's job.

### D-0431 · The contract question: Norgespris is an answer; spot's markup stays an add-on

"Hvilken strømavtale har du?" offers Nord Pool spot, Norgespris (Norway), spot from a sensor, and a fixed price. Norgespris stores the Nord Pool source with `fixed_price` pre-ticked, and reads back from that pair. A per-kWh markup is the `spot_scale`/`levy` add-on; a monthly fee changes no decision and isn't asked. `entry.data` keeps its shape (INV-66). Affects D1 §6.
**Rejected:** a `norgespris` source - a second path to keep equal to the add-on.

### D-0432 · A detected Nord Pool area isn't asked on a first setup

With one Nord Pool entry whose entities name the area, the first setup skips the step (currency from HA, area detected); reconfigure shows it for correction. Areas are labelled by region ("NO3 - Midt-Norge") from `selector.nordpool_area`, keyed lower-case since `NO3` can't be a key. D8 §5.15 rule 3: detect first. Affects D1 §6.
**Rejected:** always showing it pre-filled - a screen with nothing to answer.

### D-0433 · A price per kWh below one øre is refused

A money field in the minor unit per kWh refuses values between 0 and 1 with `price_in_minor_unit` ("The box is in øre, not kroner"), and the help says the fixed price is without VAT. A site stored Norgespris as 0.004 NOK: "0,4" typed into the øre box. Affects D1 §6.
**Rejected:** guessing kroner or øre by size - stores something nobody typed.

### D-0434 · Type first; the flow's own device list; labels for non-slug values

The load flow asks the type first ("Hva vil du styre?", all eight types). Its device list is a flow-built select: devices with a controllable entity, never PowerPlan's own, sorted in the language's alphabet, already-added ones marked and refused. A device no profile claims for the type is refused with `no_profile`; the match step no longer asks the type. Values that can't be keys (a 1.5 kW element) are labelled from the slug's translation. HA's `DeviceSelector` can't exclude or mark (H8). Affects D8 §5.2, §5.15.
**Rejected:** device first with a filtered type list - detection had offered an access point's LED as an appliance.

### D-0435 · A mode-steered thermostat's own setpoint is its comfort target too

`Runtime.comfort_role` covers a setpoint-steered thermostat's setpoint and now also a mode-steered one's where bound (the Heatit, switched between heat and eco). Such a load gets no `number.<load>_comfort`; turning its dial is adopted as `comfort_c`. PowerPlan never writes a mode-steered thermostat's setpoint, so that number is the household's comfort. Affects D8 §5.16.
**Rejected:** keeping PowerPlan's own comfort number - two knobs for one truth.

### D-0436 · The control select keeps five states; its labels use the glossary

`select.<load>_control`: Automatisk · Kjør nå · Ikke styr · Prøvemodus · Styres av noe annet. The old "Bare se på" and "Enheten styrer selv" sounded like "Ikke styr". Each state behaves differently: `off` lets go, `observe` plans and calibrates, `delegated` reserves nameplate without writing (D6). Affects D4 §5.
**Rejected:** dropping per-appliance observe - removes trialling one appliance while the rest are steered.

### D-0437 · The dashboard's version table is read from each release's frontend

`layout.FEATURES`: `distribution` from HA 2026.2.0, `repairs` and view `footer` from 2026.3.0, the "Add dashboard" listing (`window.customStrategies`) from 2026.5.0, read from the frontend build each release pins. At the 2026.3.0 floor only the listing is missing, and `docs/dashboard.md` gives the YAML. Affects D12 §5.5, §9 3.
**Rejected:** raising the floor to 2026.5 - D12 §2 says the dashboard doesn't move the floor.

### D-0438 · The appliance tiles follow D8 §5.16's entity set

The `loads` view draws `control`, `plan_status`, the type's own knobs, `ready_by`, `granted_power` with a trend where enabled, and the month's cost and savings. "Where the power goes" shows enabled `granted_power` rows and is left out when none is. D12 was drafted against the entity keys device attachment replaced. Affects D12 §5.1.
**Rejected:** `granted_power` on by default - it's diagnostic and off by design (D-0424).

### D-0439 · Several sites: four views each, on one dashboard

Without `entry_id` the builder builds every loaded site. One site keeps paths `overview`, `plan`, `loads`, `history`; with several, each gets them as `<path>-<entry_id>`, titled "‹site› · ‹view›". `entry_id` narrows to one. The strategy regenerates on every open, so new sites and appliances appear next time. Affects D12 §2, §6, §8.
**Rejected:** a site picker in each view's header - no built-in card switches a whole view.

### D-0440 · The dashboard headings live in the integration's translations

Headings are `selector.dashboard.options.<key>` in `strings.json` and `translations/*.json`, read with `async_get_translations` in the frontend's language. The layout is built in Python, so it reads words the way `flow/text.py` does, with HA's English fallback. Affects D12 §3.
**Rejected:** `frontend/src/i18n` - a second place for every word.

### D-0441 · The site plan's slots are the runtime's, rebuilt on adoption

`Runtime.plan_slots` is computed after every `engine.plan`, from the current slot to 48 h ahead: `start`, `end`, `ceiling_kwh` (from `Engine.window_ceiling_kwh`), `baseline_kwh` and `planned_kwh` by load from each plan's own slot kWh. `sensor.<site>_plan` publishes them with `window_min`, recorder-excluded. Only the runtime has curve, plans, tariff and baseline together, and adoption-time rebuilds add nothing to the tick. Affects D12 §5.6, D8 §5.5.
**Rejected:** a pure core function returning the rows - needs everything only the runtime holds.

### D-0442 · The plan calendar: "Planned runs", with cost and without a reason

`calendar.<site>_planned_runs` has one event per contiguous block with `envelope_w > 0`: summary "‹load›: ‹kWh› kWh", description with kWh and the approximate cost. The planner's reasons are English trail text (INV-50) and never shown raw. It writes on adoption and when its first event changes, not per tick. "Plan" alone would be the same word in both languages. Affects D12 §5.6, D8 §5.5.
**Rejected:** translated reasons - needs a closed set of reason keys from D5.

### D-0443 · A hand-written dashboard shim before the bundle

`frontend/dist/powerplan.js` starts as plain JavaScript: the `ll-strategy-dashboard-powerplan` element (one `callWS`, a markdown fallback linking troubleshooting), placeholder cards and the `customCards`/`customStrategies` entries, served as one file at `/powerplan_static/powerplan.js?v=<version>` beside the brand icon. It works with built-in cards only; TypeScript and esbuild come next. Affects D12 §3, §5.5.
**Rejected:** setting up the build now - the next step's module list.

### D-0444 · A charger with no car is parked at 0 A

`Ev.kind_ctx` sets `park` when `connected is False`, as for the session-done latch, so `MODULATE` stops the charger (0 A, switch off where it has one). A link loss parks nothing. Before, a zero grant with no session was a hold, and the next car drew the last session's 16-32 A until a replan, up to 15 minutes on Zaptec. With no car there's no session for INV-28's cliff to protect. Row 3 makes parking every tick free. Affects D4 §5.11.
**Rejected:** writing 0 A only on the unplug edge - a limit raised by hand while empty would stand until the next car.

### D-0445 · The frontend sources live at the repository root

TypeScript sources, `package.json`, the lockfile and the esbuild config are in `frontend/`; the build writes to `custom_components/powerplan/frontend/dist/`, which is committed. HACS installs the whole integration directory, so sources and `node_modules` don't belong there. Affects D12 §3.
**Rejected:** `custom_components/powerplan/frontend/src` - every household would carry the sources.

### D-0446 · The cards' words come in their config, from the integration's translations

The timeline and gauge take a `labels` map the builder fills from `selector.dashboard.options.card_*`, plus load names and the currency. Only the strategy's "could not load" text is in the bundle, since it shows when the translation fetch itself failed. The frontend doesn't load an integration's `selector` strings for a card. Affects D12 §4.
**Rejected:** `hass.localize` in the card - works only for categories the frontend happened to load, and breaks in a hand-made dashboard.

### D-0447 · The timeline draws power, not energy

Every series is average kW: a slot's planned kWh over its length, the baseline likewise, a window's ceiling over the window. A 60-minute ceiling in kWh beside 15-minute bars in kWh misleads fourfold; in kW, a bar above the line is over. Estimated prices are a shaded, labelled band. Affects D12 §5.2.
**Rejected:** kWh per slot with the ceiling divided down - reads smaller than the number on the bill.

### D-0448 · The bundle is split, served as a directory and keyed by content

esbuild splits: `powerplan.js` (~12 kB) registers the elements on every page, and ECharts (~565 kB) is a chunk the timeline imports on first draw. `frontend/dist` is served at `/powerplan_frontend`, the module's cache key is its SHA-256 prefix, and chunks carry their own hashes. The module URL is added only when `frontend` is loaded, or a headless HA fails setup. HA loads an extra module on every page for every user. Affects D12 §3, §5.5, §8.
**Rejected:** one file - 565 kB on every page load.

### D-0449 · The glossary scan is a word list per language, over every rendered screen

`DESIGN_WORDS` holds one pattern per language with HLD §2's design terms and their Norwegian counterparts, skipping placeholders, inline code and the household's own names, with two written exceptions ("tidssone", "sats"). Scanning the rendered step also catches labels Python assembles. Affects D8 §5.15 rule 7.
**Rejected:** an allow-list - can't be written for free text.

### D-0450 · Every "observe" label reads trial mode

The `observe` strategy option and `plan_status`'s `observing` read Prøvemodus / Trial mode, as the control select does (D-0436). One concept, one label (HLD §2).
**Rejected:** "Ser bare på" on the status - the select sets what the status reports.

### D-0451 · The attention tile shows `meter_health`, hidden at `ok`

The meter tile is `sensor.<site>_meter_health` with `visibility: state_not: ok`, so it also shows while the sensor is unavailable; left out on a price-only site. Affects D12 §5.1.
**Rejected:** showing only for `degraded` and `stale` - an unavailable health sensor is itself worth a look.

### D-0452 · The month gauge colours steps by the target select's `target_kw`

Steps whose lower bound is under the target's kW are green, the next amber, the rest red. Every target option, `auto` included, publishes its kW. Affects D12 §5.3.
**Rejected:** parsing `step_<n>` - says nothing for `auto` or a kW target.

### D-0453 · History's logbook targets `event.<site>` and every `plan_status`

`logbook.py` files each appliance's events under its `plan_status`, so a logbook targeting only the event entity would drop them. Affects D12 §5.1, §5.6.
**Rejected:** the event entity alone - hides the per-appliance rows.

### D-0454 · The appliance colours are HA's 53-colour palette, in order

`HA_GRAPH_PALETTE` is HA's `--color-1…53` from the 2026.9 frontend, repeating after 53; the timeline's fallback is the same list, so a load keeps its colour between our cards and HA's graphs. Affects D12 §5.8.
**Rejected:** a ten-colour list that only looked like HA's.

### D-0455 · "One day above X kW" is measured against the target

`card_day_that_tips` reads "One day above {kw} kW takes you over your target". `days_that_matter.kw` is the largest peak today that keeps the metric at or under the target (D2 §5.6), which equals the next step's boundary only when the target is the current step. Affects D12 §5.3.
**Rejected:** "moves you up" - wrong once a household picks a lower target.

### D-0456 · The "why this plan?" table uses the flows' strategy words

Strategies are named with `selector.strategy.options.<key>`, the load flow's labels; `schedule` gains its label there. One concept, one label (D8 §5.15 rule 7), and a test holds every registered strategy to a label. Affects D12 §5.9.
**Rejected:** shorter dashboard-only words - two names for one setting.

### D-0457 · `powerplan.js` has no static import; the cards load by hashed name

esbuild runs twice: `chunks/cards-<hash>.js` split with ECharts, then `powerplan.js`, which defines the strategy, registers listings and dynamically imports the cards by the name passed in via `define`. HA gives a custom strategy 5 s to define itself, and a static import of a shared chunk was one more round trip on cold load, enough to time out. A test reads the built module for static imports. Affects D12 §3, §5.10.
**Rejected:** one pass with a literal `import("./cards")` - esbuild hoists a helper into a chunk the entry imports statically.

### D-0458 · Until the month gauge lands, Now's capacity section is two built-in tiles

The `level` and `advice` tiles under the `projected_level` badge, replaced by the window card's `mode: month` when it exists. Each step ships a working dashboard. Affects D12 §5.1.
**Rejected:** leaving the section out meanwhile - the household would lose the level.

### D-0459 · History's summary shows the capacity basis as the month's `max`

The metric's `statistic` card uses `stat_type: max` over the calendar month; the card has no "state", and within a period the metric only rises. The period summary card replaces it later. Affects D12 §5.1.
**Rejected:** a tile on `metric` - out of place among three `statistic` cards.

### D-0460 · The timeline's legend and touch readout are HTML

The legend is a row of buttons under the canvas toggling series through ECharts' hidden legend; the touch readout is two lines of text under the price strip. An ECharts legend takes a height the grid can't know in advance, so the price strip couldn't sit at a fixed place, and buttons are larger tap targets. Affects D12 §5.2 rules 9, 11.
**Rejected:** ECharts' plain legend - its wrapped height moves the grids at every width.

### D-0461 · The price strip is a custom series with a canvas-pattern hatch

One rectangle per price run via a `custom` series on a second grid, filled with `--primary-color` at the run's alpha; an estimated run gets a second rectangle with a 45° canvas pattern. ECharts' `decal` applies only to series item styles and doesn't reach custom series or mark areas. Affects D12 §5.2 rule 5.
**Rejected:** bars with a decal - bars on a time axis can't span unequal slot runs edge to edge.

### D-0462 · The y scale steps through 1, 2, 3, 4 and 5 × 10ⁿ

`niceScale(max)` picks the smallest step from 1, 2, 3, 4, 5, 10 × 10ⁿ covering `max` in at most five ticks: 10.8 becomes 12 in steps of 3. A 10 kW limit then sits inside a 12 kW plot instead of 15 or 20. Affects D12 §5.2 rule 3.
**Rejected:** `max: 'dataMax'` - puts the limit on the plot's edge.

### D-0463 · The month gauge runs to the bound two steps above the current step

The arc ends at the upper bound of the step two above the current one, or the highest finite bound. With the metric at 8.97 kW in the 5-10 step, the scale ends at 20 kW, showing the next step in full with room past it. Affects D12 §5.3.
**Rejected:** ending at the next step's bound - the needle sits at 60 % and the next step fills the rest.

### D-0464 · Over more than a day, History's timeline draws daily energy without the limit

For one day, `mode: history` draws hourly grid kWh against the limit and the month's third-highest day, marks the highest hour and adds the price strip. For longer ranges it draws daily kWh by source with a dot on each day that counts, and no limit line: 77 kWh a day and a 10 kWh/h limit share no axis. The peaks gauge shows each day's highest hour. Affects D12 §5.7.
**Rejected:** each day's highest hour as the bar - the usage section is about how much.

### D-0465 · The layout carries the grid statistics; the cards fetch statistics themselves

`ws.py` reads the Energy preferences' grid import statistics in both of HA's shapes and passes them as `grid_entities`. The picker cards take only the period from `energy_powerplan` and fetch `recorder/statistics_during_period` themselves, falling back to the calendar month without a picker. The collection's `stats` are HA-internal. Affects D12 §5.7.
**Rejected:** reading `data.stats` - an internal shape that has already changed once.

### D-0470 · A month total publishes nothing until the ledger has priced a slot

`AccountingHook.status()` publishes `month_start` and `since` only once the ledger is `opened`; until then cost and savings read `None` with no `last_reset`. After that, `last_reset` is `max(month_start, since)`. HA's recorder zero-points a total's sum at its first valid state, and a changed `last_reset` starts a new cycle from 0: a placeholder `0` with the ledger's epoch as `last_reset`, followed by the real month total, booked the whole month's capacity fee as one hour's change. `test_monetary_statistics.py` runs the real recorder. Affects D12 §5.6, D8 §5.5.
**Rejected:** keeping the month start and hiding only the placeholder - claims a month the total never covered.

### D-0471 · A load's month rows reset at the ledger's start

`cost_month`, `savings_month` and `energy_month` use the site's `accrual_reset`; D11 keeps no per-load start. A load added mid-month starts at 0, which HA zero-points whatever `last_reset` says. Affects D12 §5.6.
**Rejected:** a per-load start in `LoadMonthRec` - nothing reads it yet.

### D-0472 · `level.steps` stays out of the recorder

The ladder is static per tariff version, but `level`'s other attributes change with each closed window, and each row would copy the ladder. The gauge reads live state (INV-61's spirit). Affects D12 §5.6.
**Rejected:** recording it to redraw past months - the tariff version history already holds it.

### D-0473 · The logbook's entity rides in the bus event's data

`Runtime.fire_event` adds `entity_id` to the bus payload: the appliance's `plan_status` for an event with a load, else `event.<site>`. HA's logbook filters external events by `entity_id` in the data, in both query and live stream; an `entity_id` attribute on a state would make HA treat it as a group. Events fired before the event entity is registered don't show. Affects D12 §5.6, D8 §5.6.
**Rejected:** every event on `event.<site>` only - the lines belong under the appliance.

### D-0474 · Logbook lines are `selector.logbook.options`, in HA's language

Each line is a template under `selector.logbook.options.<key>`, `<kind>` or `<kind>_<state>`; `logbook.MESSAGES` lists every key and a test holds both languages to it. Numbers and money go through `flow.text.Text` in `hass.config.language`. A describer is synchronous with no user language, and one key per state keeps Norwegian word order right. Affects D12 §5.6.
**Rejected:** `exceptions.<key>.message` - these lines aren't errors.

### D-0475 · A logbook line is named after the appliance as the household named it

The line's `name` is `load.config.name`, or the home's name for a site event. `plan_status` sits on the hardware device, which keeps its maker's name. Affects D12 §5.6.
**Rejected:** letting the frontend name it from the entity - "Charger Plan status".

### D-0480 · The action reason has a key, `ActionReason`, beside the English sentence

`core/loads/kinds/base.py` declares `ActionReason` (43 keys) and `ReasonParams`. `Quantised`, `Hold`, `Command`, `Decision` and `ApplyResult` gain `reason_key` and `reason_params` beside `reason`, and every producer names a key (gate rows, the four kinds, letting go). `plan_status` publishes them, volatile. `SnapshotSchema` 6. The dashboard can't translate "3 s of 600 s elapsed", and parsing English back breaks with every sentence change. An AST test holds every construction in `core/loads/` to an explicit key. Affects D8 §5.16, D12 §5.6, D7 §4.1.
**Rejected:** one `Reason(key, params)` rendering its own English - every log line and test would change for a surface need.

### D-0481 · Each reason key is translated twice: a label for HA, a sentence for the dashboard

`entity.sensor.plan_status.state_attributes.reason_key.state.<key>` holds a plain label; `selector.action_reason.options.<key>` holds the sentence with params. hassfest refuses placeholders in `state_attributes`, and HA's more-info dialog translates from the plain label; the dashboard renders the sentence with `hass.localize`. Affects D12 §5.6.
**Rejected:** the sentence only under `selector.dashboard` - the more-info dialog would show a raw key.

### D-0482 · `sensor.<site>_plan`'s day starts at the window `now` is in

The state sums every adopted plan's `slot.kwh` over the 24 h from the start of the current window, prorating straddling slots; `by_load` still carries whole plans. It used to sum up to 48 h under a name read as the next 24 h. Starting at `now` itself would change the value every tick and write a recorder row each time. Affects D12 §5.6.
**Rejected:** `[now, now + 24 h)` - moves every tick and drops energy the timeline still shows.

### D-0483 · The baseline seed subtracts each load's bound power history

`_seed_baseline` passes every load's `POWER`-role entity as its `LoadSource.power_entity_id`; the query asks for kWh and W so units arrive as `reconstruct` integrates them. A `mean` row becomes two points (its start and end) and long-term rows come before short-term ones, so the trapezoid integrates each period's own energy. Supersedes D-0315 and D-0351's "nothing is subtracted". The reference baseline was the whole register (a night hour at 4.9 kW against a live 1.3 kW uncontrolled, because the car and tank charged at night), and one more week would have fed that into D6's projection. Affects D10 §5.2.
**Rejected:** each load's energy register - D10 §2's table has no energy row and fewer loads bind one. Auto-reseeding old baselines - a schema change for a one-time button press.

### D-0484 · A plan slot's `baseline_kwh` is what D10 offers, `None` below the gate

`_plan_slots` reads `Forecasts.baseline_kwh`, which is `None` below `offer_confidence`, instead of the ungated `Baseline.energy_kwh`. The timeline was drawing a baseline neither planner nor budget used. Affects D12 §5.6.
**Rejected:** drawing it hatched as "still learning" - a visual state for a fortnight's warm-up, of a number the plan wasn't built on.

### D-0485 · Setup binds an answered off-device sensor a subentry was saved without

`async_setup_entry` runs `_bind_answered_roles`: for each load subentry, `extra_bindings` binds the type's answered off-device sensors (`soc_entity`, the heat pump's outdoor and outlet) where the subentry lacks the role. An entity with no state yet binds on a later start. A charger saved before the flow bound `soc_entity` had no SoC, so `deadline_fill` planned nothing.
**Rejected:** a config-entry migration - runs once, often before the car's cloud sensor has loaded.

### D-0486 · A reconfigure offers the power and energy meters under Advanced

On reconfigure, `question_schema(meters=…)` adds `role_power` and `role_energy` pickers, pre-filled and filtered as in the match step. A new entity is re-bound off its own unit, a cleared picker unbinds an optional meter, and an unreadable one leaves the binding. Reconfigure skips the match step, so a heat pump with a plug meter had no way to bind it and reserved its 7.5 kW rating. Affects D8 §5.2.
**Rejected:** sending every reconfigure through the match step - re-asks every role of an unchanged device.

### D-0487 · The shared style sheet is a CSS string

`frontend/src/styles.ts` exports `ppStyles` as a string each card puts first in its shadow root, with `tooltipStyle()` for ECharts. The cards are plain `HTMLElement`s writing `innerHTML`; Lit isn't a dependency. Affects D12 §3, §5.11.
**Rejected:** moving the cards to Lit - rewrites four elements for no visible change and ~15 kB.

### D-0488 · The month gauge colours steps by index against the target step

`targetStep()` finds the target's index (`step_N`, else the step whose lower bound is `lower_kw`, else the one holding `target_kw`, else the current step); steps at or below it are `ok`, the next `warn`, above `alert`. The select publishes `target_kw: null` for a step option, and `Number(null)` is 0, which drew a healthy month as an alarm; D-0452's rule read a number not always there. Affects D12 §5.3, §5.11.
**Rejected:** publishing `target_kw` for every option - the next missing attribute breaks it again.

### D-0489 · `plan_status` carries the next run and the deadline as clock strings

`next_run` is local `HH:MM` of `next_start` when it's in the future, else `""`; `deadline_time` likewise. Tiles show `[state, next_run]` (the car `[state, deadline_time]`), and the subview shows "running now" instead while running. A tile renders a datetime attribute as a full timestamp, and `next_start` followed the clock during a run. Affects D8 §5.16, D12 §5.1, §5.6.
**Rejected:** rounding `next_start` in core - changes what automations read (INV-50).

### D-0490 · The logbook line names the appliance

`async_describe_events` no longer returns `entity_id` (the bus payload keeps it for filtering): HA's logbook titles a line with the entity's own name when one is given, "Plan status". A plan adopted while its load draws reads `plan_adopted_now`. The card matches events by the same target list that keeps `plan_status`'s state rows, and no target keeps one without the other. Affects D12 §5.6, §5.11.
**Rejected:** logging everything on one quiet entity - moves every appliance's events out of its own logbook.

### D-0491 · The timeline sizes its own canvas; the card is `rows: auto`

The canvas is the plot (250 px on desktop, 180 px under 500 px) plus fixed margins; toggle, readout and legend flow around it and the card grows. A fixed seven-row card on a phone with a four-line legend left about 120 px of plot. Affects D12 §5.1, §5.2, §5.11.
**Rejected:** a fixed height with the legend behind a toggle - the legend is where each appliance's kWh is written.

### D-0492 · Next runs is its own element; the tables' words move to `card_*`

`custom:powerplan-runs-card` replaces the next-runs markdown, and the period summary's views replace the per-appliance graph and cost markdown; their words become `card_*` so they arrive through `labels`. The "why" card writes `currency_short` ("kr") for a NOK site and the ISO code otherwise. No table or list of values is a markdown card (D12 §5.11). Affects D12 §4, §5.1, §5.9, §5.11.
**Rejected:** keeping the markdown with a "now" column - the wide bordered table stays.

### D-0493 · `unrecorded` reaches the recorder through HA's per-class set

HA folds `_unrecorded_attributes` once per class in `__init_subclass__`, so a per-instance assignment never reached the recorder: `sensor.<site>_plan` (29 kB) and `price_forecast` (34 kB) exceeded the recorder's 16 kB limit, and large attributes landed in every row (INV-61). `PowerplanEntity._set_unrecorded` also sets the private `_Entity__combined_unrecorded_attributes` on the instance, and a recorder-level test fails if HA renames it.
**Rejected:** one subclass per row with a class-level set - dynamic classes for a row table.

### D-0520 · The entry keeps the tariff itself; a template is never a `TariffSpec`

The tariff step stores the preset's JSON, filled with the household's numbers, as `entry.data.tariff.spec`, and `runtime._spec` builds from that copy, falling back to the file only for older entries. D2 §8 said presets are copied at setup, and nothing did: retiring a file would have stopped sites on it from setting up, and the contracted kW asked in the flow was read by nothing. A template (`"template": true`, nulls where the bill answers) stays raw: `loader.load()` refuses it, `fill_template()` completes it (D2 §9 21 by construction). Affects D2 §4, §6, §8.
**Rejected:** copying into the site store - the entry is what the flow writes and reads back, and the store is rebuilt from it.

### D-0521 · Spain and the Netherlands ship as templates; their kW are the household's

`es/2_0td` (2.0TD's two power periods, BOE-A-2020-1066 art. 7.4) and `nl/connection` (ACM) carry the rule with `limit_kw: null`; the flow starts from `LIMIT_DEFAULTS` (ES 4.6/5.75 kW, NL 17.25 kW) and keeps the answer. No tolerance is assumed: the interruptor and the main fuse trip at the contract, the safe direction (INV-15). The kW had been flow defaults written into the files as facts (PLAN §7 dec. 21). Affects D2 §6.
**Rejected:** keeping a 10 % ICP tolerance - widely described, but no operator document says so.

### D-0522 · What a release removes keeps running: `RETIRED`

`loader.RETIRED` maps each removed file to what its sites run on until reconfigured, with `preset_outdated` raised: `no/tensio` → `no/tensio-ts`; the others → `custom`. Removed because they couldn't be one operator document per version: APS R-3 and SRP E-27 (seasonal), Ausgrid (c/kVA/day), Finland (no national household tariff before 2029), Helen (needs an nth-highest term), Ellevio's old effect terms (the page is gone). The US and Australia return later from their own sources, season by season. Affects D2 §3, §8, §10.
**Rejected:** mapping a retired national file to the largest operator - bills a household on another area's rate.

### D-0523 · A grid charge published with levies included says so

A preset's `energy_components` may carry `includes` (`["vat", "levy"]`), and the add-on step then doesn't offer `levy`; VAT stays. Norwegian sheets publish the energy charge including VAT, forbruksavgift and Enova, and the chain already ran the preset after `vat`, but Norway pre-ticked `levy`, counting about 10 øre/kWh twice. Affects D1 §6, D2 §6.
**Rejected:** storing the charge exclusive and composing - the inclusive figure is the one a household checks against its bill (INV-67).

### D-0524 · Tensio's two areas, from Tensio's own documents

`no/tensio-ts` and `no/tensio-tn` carry three versions from Tensio's PDFs and price page, cross-checked with NVE's tariff data. The earliest version's energy rates are as printed, though forbruksavgift changed mid-period. The benchmark's next-year version is a fixture (the latest steps × 1.06), labelled synthetic. The old file's steps matched neither area and its top steps were guessed. Affects D2 §3, §9 22, D9 §5.9.
**Rejected:** splitting a version at the levy change - the sheet prints one rate.

### D-0525 · The flow shows money to the cent

`Text.money` renders at most two decimals. VREG's sheet carries 49,4036563 EUR/kW/year; the bill shows 49,40. Per-kWh prices are unaffected. Affects D8 §5.15.
**Rejected:** rounding in the preset - the file keeps the regulator's number.

### D-0526 · The template's steps form: twelve rows, bounds offered, empty means no capacity

`tariff_steps` asks up to twelve rows of "up to kW" and "per month"; bounds 2/5/10/…/100 are offered, fees never pre-filled; the last row with a fee is the open top. No fee at all falls back to `custom` and the summary says so; one row or non-rising bounds are refused. Every answer needs a default (HLD §7.9). Affects D2 §6, D8 §5.15.
**Rejected:** a text field for the table - never free text for a tariff (HLD §7.9).

### D-0527 · One Fluvius preset per VREG area

Eight `be/fluvius-<area>` files, each with the area's average-monthly-peak rate from its own VREG sheet (49,40 Antwerpen … 57,10 West) and the 2.5 kW minimum from VREG's capacity-tariff page, confirmed by each sheet's minimum contribution. The single file carried a regional average no one is billed; areas differ by 16 %. `be_quarter` runs on Imewo. Affects D2 §3, D9 §5.9.
**Rejected:** one file with the rate asked in the flow - the areas are published facts.

### D-0494 · A slot's reserve is D10's residual σ at the 90th percentile

`slots[].baseline_p90_kwh` = `baseline_kwh` + 1.2816 · σ · the slot's hours, with σ from `Forecasts.residual_sigma_w`; `None` without either. The forecast draws the difference hatched as "Reserve". D10 already learns and persists σ per bin, which D6's reserve uses; a second hour-of-week profile would disagree with the planner's. Affects D12 §5.6.
**Rejected:** an empirical per-bin 90th percentile - D10 keeps σ, not samples. (See D-0498.)

### D-0495 · The price card reads the curve: spot per slot, and a curve without the fixed price

`price_forecast`'s slots gain `energy` (the spot component with its VAT share) and, with a `FixedPrice` modifier, `reference`: the same slot from a second curve built without it. The curve already holds raw prices, VAT and grid tariff in the household's own configuration, whatever the source. Affects D12 §5.6.
**Rejected:** a websocket that calls Nord Pool directly - a second price path and a service call outside INV-3's allowed files.

### D-0496 · The dashboard prototype's cards are ported, not dropped in

The appliances card, dialog, price card, forecast and status keep the prototype's markup and CSS. Their words come from `card_*` translations (D-0446), the status reads `plan_status`'s states, the forecast is the timeline card's plan mode, and the dialog's mini plan is the timeline element. The prototype's backend pieces are replaced by D-0470/0471, D-0494/0498 and D-0495; it was written against assumed entity ids. Affects D12 §3, §4, §5.1.
**Rejected:** porting its status guard as is - it changes how the engine detects a hand on the dial (see D-0497).

### D-0497 · A hand on the dial: any recent write of ours, a person at once, the device after 2 min; `display_status` holds 90 s

`GateState.recent_context_ids` keeps the 8 contexts before the last; a change whose context or parent is among them is ours, one with a `user_id` is the household's at once, and one with neither (made at the device) is adopted only if it still stands `OVERRIDE_GRACE` (2 min) later. `plan_status` gains `display_status`: a new state shows once it has held 90 s, except device, hand and mode changes. Floor loops were flipping between `running_plan` and `manual_override` every few minutes (86 changes in 6 h on one) as devices re-reported under fresh contexts. Affects D4 §4.1, §9 28; D8 §5.16.
**Rejected:** debouncing only in the card - the flaps reached the logbook, the comfort target and automations.

### D-0498 · The reserve is the empirical hour-of-week P90, σ only without it

`HourOfWeekQuantile` folds the last 28 days of the uncontrolled history D10 is seeded from into a 90th percentile per local week-hour (day-hour under 3 samples; hours over 30 kWh dropped). `async_seed` returns that history, so one recorder read feeds both, rebuilt with every seed. `baseline_p90_kwh = max(profile, baseline)`, D-0494's σ form where the profile has no bin. A real quantile, not a normal assumption. Affects D10 §5.2, D12 §5.6.
**Rejected:** a separate store and hourly refresh - the seed reads 60 days at every start, and a 28-day quantile doesn't move in an hour.

### D-0499 · What the fixed price saved this month is a sensor

`sensor.<site>_fixed_price_savings` (monetary, `total`, reset at the local month's start), only with a `FixedPrice` modifier: each metered hour × (its price without the fixed price − its price), both through the site's own chain so VAT and grid cancel. Past days' prices come from the sources' `fetch(day)` once each, kept in memory; refreshed at :07. Attributes `today`, `kwh`. A sensor gives the figure a history and keeps service calls in the sources (INV-3). Affects D8 §5.5, D12 §5.6.
**Rejected:** a D11 counterfactual tariff - what-if views are deferred, and the ledger keeps no raw prices.

### D-0500 · The fits run daily and reach the load as a parameter the engine rebuilds its store from

`_refresh_fits` runs `fit_all` at 03:17:30 local daily (and at start when none is stored) over a `LoadHistory` per fittable load, assembled by `recorder_fits.py` from 60 days of power statistics and state history (attributes included, for `current_temperature` and the weather entity). A passing fit puts `effective` into `load_params` under the store's parameter; a failing one takes ours back (INV-63). `_apply_load_knobs` rebuilds the load through the registry when such a parameter changes, so the store and D11's shadow see it next plan. Fits persist in the `forecasts` section, and each is published as a disabled diagnostic `sensor.<load>_learned_<key>`. `nameplate` is published but not applied. Affects D10 §5.6, §9 19.
**Rejected:** carrying fits in D4's `Learned` - nothing that builds a store reads it.

### D-0501 · What holding a thermal store costs is in the plan, apart from what it moves

`PlanSlot.hold_kwh`: the standing loss of a slot `heat_capacitor` holds or banks in, or `best_save` leaves free, at its setpoint: loss coefficient × (target − forecast outdoor) where known, else the loop's measured mean draw for that local hour over 14 days (`Forecasts.hold_w`), else 0. Coasting and postponed slots hold nothing. It's priced in the plan's cost and counted in the window projection, but not in `planned_kwh`, so it never makes a need look covered. Floor loops at target showed nothing planned while drawing all day, and since D-0483 that draw was in no projection. D-0216 expects the slab fit to fail, so the measured draw is the usual source. Affects D5 §5.5, §5.7, §9 22; D7; D10; D12 §5.6.
**Rejected:** holding energy in `PlanSlot.kwh` - a floor still catching up would read covered.

### D-0502 · An EV's charging sessions are cut from its charger's power and the car's SoC

`sessions_from` makes sessions from the charger's power (above 10 % of nameplate, gaps under 30 min joined, at least 15 min), energy from the charger's register where bound, else integrated power; SoC is the car's reading near each edge (up to 6 h before the start, 2 h after the end), or the session is dropped. `charge_efficiency` fits over them, and a gated result becomes `charge_eff`, rebuilding the EV's `EnergyStore` (D-0500). Affects D10 §5.6, §9 8.
**Rejected:** sessions from the charger's status history - vocabularies differ, and some report charging at 0 W.

### D-0503 · Holding energy never decides adoption, and a kept plan carries it

`should_adopt` compares `moved_cost`, the plan's cost less holding, and a plan the hysteresis keeps gets the fresh plan's `hold_kwh` per slot. A plan that prices holding is always dearer, so thermal plans built before holding was known were never replaced and published zero holding. Affects D5 §5.9, §9 22.
**Rejected:** comparing total cost - holding is the same whichever plan wins.

### D-0504 · The logbook describer reads `time_fired_ts` from the row

`logbook._fired` takes `time_fired` from a bus `Event` and `row[TIME_FIRED_TS_POS]` from the `LazyEventPartialState` the logbook processor hands over, which has no `time_fired_ts` attribute. Every PowerPlan logbook line was failing to render. The test builds the real class via `async_event_to_row`.
**Rejected:** a stand-in object in the test - it's what hid the bug.

### D-0505 · The baseline seed cuts quarter-hour windows where the 5-minute statistics reach

`async_seed` uses 15-minute windows over the last 10 days' 5-minute statistics and hourly windows beyond; the P90 profile sums quarters back into hours. A store seeded earlier (`seed_version` absent or 1) is re-seeded once at startup, then records `seed_version: 2`. Hourly-only seeding gave each week-hour one sample a week, n_eff ≈ 4.6 after decay, confidence 0.57, under the 0.6 gate: no baseline on any slot. Four quarters of one hour aren't four independent samples, so n_eff overstates recent evidence, as it already does for a quarter-hour site's live updates. Affects D10 §5.2.
**Rejected:** drawing the baseline below the gate on the dashboard - D-0484 removed exactly that.

### D-0506 · Adoption compares both plans on today's curve

`moved_cost(plan, curve, now)` is the plan's estimate less holding, plus each remaining slot's moved energy times its price change since the plan was built. Equal prices leave the comparison as it was; a kept plan keeps its own prices, so noise never changes it (D5 §9 3). Plans built on yesterday's cheaper curve looked cheaper than any fresh plan priced today and were never replaced. Affects D5 §5.9.
**Rejected:** each plan on its own prices - a stale plan wins forever.

### D-0507 · A planned pause is drawn, not left blank

`slots[].paused` lists loads whose plan stands still in the slot (envelope 0: a coast, a postponement; INV-30). The appliances card draws each such stretch as a hatched band with "Senket til 22:00" where it fits. Five loops coasting before a 22:00 price drop read as missing data. Affects D12 §5.6.
**Rejected:** leaving pauses blank - indistinguishable from no data.

### D-0530 · "Tariff model" means the typed rules; the evaluator's protocol becomes `TariffEvaluator`

D2's "grammar" becomes the tariff model (`grammar.py` → `model.py`, `Grammar` → `TariffRule`, `TariffVersion.grammar` → `.rules`), since "grammar" read as text parsing (D13 O25). The evaluator's protocol, already called `TariffModel`, becomes `TariffEvaluator`, so one term doesn't mean two things. D2 §9 42 asserts nothing imports the old names. Affects HLD §2, §6.2; D2 §3, §4.
**Rejected:** "tariff rules" in `rules.py` - `core/tariffs/rules/` already holds the rule templates.

### D-0531 · Only a changed setpoint value is a hand on the dial

`_adopt_setpoint_overrides` remembers the last value seen, not `(value, context)`; a report with the same value is no change whatever its context. After a restart that found the tank's dial at 75 °C with our record at 45 °C, the next temperature report under a fresh context was adopted as a 75 °C comfort target, and the tank held 75 °C all day. Affects D4 §4.1, D8 §9 28.
**Rejected:** asking `setpoint_origin` on every report - a fresh context isn't a change.

### D-0532 · `max_age` is one day-ahead cycle: 36 h

`compose.DEFAULT_MAX_AGE` goes from 12 h to 36 h. A day-ahead source is fetched once a day, so today's rows are ~11 h old at midnight, and 12 h marked every final auction price `STALE` from 01:00, doubling the hysteresis all day. Affects D1 §3, §6.
**Rejected:** re-fetching today at every publication - a call a day to learn nothing, since the auction result is final.

### D-0540 · The entity tables are read from the reference house's registry, through pytest

`entities.md`'s `entities:home` and `entities:appliance` blocks come from the entity registry after `tests/docs/test_generated.py` adds the reference house's eight appliances through the flow; that test is their stale check, and `POWERPLAN_DOCS_WRITE=1` (via `tools/docs.py --write`) writes them. Unit, category and default are the registry entry's. Which entities exist and which are enabled is decided at setup in five places; only the registry holds the answer. Affects D14 §5.6.
**Rejected:** introspecting descriptions statically - the per-runtime `enabled` callables can't be evaluated without a site.

### D-0541 · The pending list is by page; the checks a page needs wait for it

`tests/docs/pages_pending.txt` names pages, and each check skips what a pending page covers (built URLs, key families, a flow's step-link and budget rules; the option-label budget until no flow page is pending). No-URL and placeholder rules run now. `step_placeholders` takes the type, since an appliance's steps link its type's page; the `fields` block is `fields:<flow>.<step>`. The budget violations and missing links are the rewrite's work. Affects D14 §3.2, §5.5, §5.6, §9 1, 3, 4.
**Rejected:** an allow-list of today's violations - 91 entries churned twice.

### D-0542 · The move to `design/` is one idempotent command

`HLD.md`, `PLAN.md`, `DECISIONS.md`, `lld/`, `reviews/`, `benchmarks/` and the design roster move from `docs/` to `design/` with `git mv`, `docs/brand/` to `docs/images/brand/`, and every citing file is rewritten by one command an open branch can re-run before it merges:

```
git grep -lE 'docs/(HLD|PLAN|DECISIONS)\.md|docs/(lld|reviews|benchmarks|brand)\b|"docs" / "(HLD\.md|PLAN\.md|DECISIONS\.md|lld|reviews|benchmarks)"' \
  | xargs perl -pi -e 's#\bdocs/(HLD|PLAN|DECISIONS)\.md#design/$1.md#g; s#\bdocs/(lld|reviews|benchmarks)\b#design/$1#g; s#\bdocs/brand\b#docs/images/brand#g; s#"docs" / "(HLD\.md|PLAN\.md|DECISIONS\.md|lld|reviews|benchmarks)"#"design" / "$1"#g'
```

`docs/README.md` becomes the user index. Affects D14 decision 1, appendix A.
**Rejected:** moving by hand per branch - 140 files.

### D-0543 · American spelling on every English screen

`en.json` and `strings.json` values use liters, meters, millimeters, program and recognizes (D14 appendix A); keys keep their spelling. `events.md` shows event labels verbatim, and the pages' spelling check would fail on "programme".
**Rejected:** changing only the units - the pages quote the rest.

### D-0580 · The price refresher lives on the runtime and reports through the catalogue

`price_refresh.PriceRefresher` (back-off 60, 120, 300, 600, 900 s; `prices_stale` after 30 min; `powerplan/refresh_prices`) is `runtime.price_refresher`, fetches through `Runtime.refresh_prices` (fetch, then replan) and tests `prices_known_now`; the runtime's own fetches report to it, so startup doesn't fetch twice. The issue is a catalogue row with `{site}` and its learn-more link (D8 §5.9). The reference house once planned 37 minutes on estimates after a restart. Affects D12 §5.15 F12, D8 §5.9.
**Rejected:** `hass.data[DOMAIN]` - integration state lives in `runtime_data`.

### D-0581 · A price slot's energy part carries the VAT that covers the energy

`slots[].energy` = `spot × (1 + r)`, `r` the summed rate of the `Vat` modifiers covering `spot` (`energy_vat_rate`). D-0495's total ÷ (total − VAT) is exact only when VAT covers every component; on the reference house VAT covers the energy alone (the grid tariff is entered incl. VAT), and the price card's split disagreed with the house's own sensors. Affects D12 §5.12, §5.15, §9 24.
**Rejected:** keeping the ratio - wrong whenever VAT doesn't cover everything.

### D-0582 · `powerplan/spot_prices` answers from the runtime, not from Nord Pool

The command returns area, currency, VAT, the fixed price and its source, `slots[{start, end, spot}]` for today and tomorrow, `tomorrow_available` and `effect`. `spot` is each slot's spot component on `Runtime.reference_curve` (D-0495); `fixed_price` is `FixedPrice.price × (1 + energy_vat_rate)`; `effect` is D-0499's saving. INV-3 keeps Nord Pool's action in `nordpool_action.py`, and the curves already hold spot and the fixed price. Affects D12 §5.15 F5.
**Rejected:** its own option chain for a fixed-price entity - a second source that can only disagree.

### D-0583 · A load's savings are unknown without a reference

`sensor.<appliance>_savings_month` is `guarded_savings(cost, cf_cost)`: `unknown` with `reason: no_reference` when `cf_cost` is missing or ≤ 0 under a positive cost, `no_cost` without a ledger row, else the ledger's savings. Five loads read exactly −cost: a missing counterfactual reported as a loss. D11's counterfactual never yields 0 kWh for a load that ran. Affects D12 §5.15 F10, D8 §5.5.
**Rejected:** treating 0 as a real reference - it's a missing one.

### D-0584 · The seed finds the meter's lag and skips windows it can't separate

`uncontrolled_history(..., meter_lag_h=None)` detects lag by correlating the hourly meter with the controlled sum at lag 0 and 1 (gain ≥ 0.10, ≥ 24 hours), and skips windows where every load starts. `_integral_kwh` bisects to the window's rows. An evening bump in "other usage" (3.5 kWh against ~1) came from a one-hour lag. Affects D10 §5.2, D12 §5.15 F11.
**Rejected:** a second baseline to cross-check - D10's windows suffice.

### D-0585 · The dashboard's price and appliance cards take the prototype's files as they are

The eleven TypeScript files of the second dashboard prototype go into `frontend/src/` unchanged (one fallback, D-0586), with its compiler options (`strict`, `noUnusedLocals`, no `noUncheckedIndexedAccess`, which alone raised 187 errors) and its nb and en word tables. The cards that now carry their own words get no `labels`, and 92 `card_*` keys only the earlier cards read are removed. What the earlier cards had that these lack (holds and pauses in the lanes, strategy words, a third language) is listed in D12 §5.15. Affects D12 §5.15, §11.
**Rejected:** porting the look onto the earlier cards - a rewrite of a design that was delivered as code.

### D-0586 · The bundle's key is the loader's own `?v=`; the fee falls back to the level sensor

`version-check.ts` reads `__PP_BUNDLE__`, which `bundle.ts` (the loader's first import) sets from `import.meta.url`'s `v` parameter; `powerplan/version` answers `dashboard.module_key()`, the same hash. The hash is of `powerplan.js` itself, so the build can't write it in. `price-card.ts` reads `capacity_fee`, else the level sensor's fee text. Affects D12 §5.15.
**Rejected:** a fee sensor - a new entity for one number on one card.

### D-0587 · Now's Plan card is `renderPlanMode` inside the timeline card

`timeline-card.ts` keeps its element, config and 12/24/48 toggle; with `rail_width` it hands a host `<div>` to `observePlanHost` and `renderPlanMode`. ECharts gains its `SVGRenderer`. A new element would have changed the layout's card type for nothing. Affects D12 §5.15.
**Rejected:** a separate plan element - same code, one more card type.

### D-0588 · Observe is its own counterfactual

A slot in `observe`, `delegated` or `off` settles with `cf := actual`, savings exactly 0; `observe` still steps and calibrates the shadow. In observe the device was uncontrolled, so any other figure would be the reference's own error credited to a plan that did nothing. Only `delegated`, `off` and kind `none` count as excluded slots. Affects D11 §5.9.1, §9 28.
**Rejected:** placing observe slots too - shows savings to a household that switched control off.

### D-0589 · Capacity savings are billed through the last settled day

A closed window waits in `pending_windows` until none of its slots is in an open buffer, then is recorded and `settled_through` moves. Capacity savings bill both books through the last complete day before that, from a `PeakHistory` view cut in `close.py`; the live capacity fee stays for cost (D-0179). A thermal reference settles at midnight and an EV's when the car stops wanting, so an open day's new peak would otherwise read as a capacity loss. Affects D11 §5.9.4, §9 29.
**Rejected:** cutting in D2 - only the ledger needs it.

### D-0590 · A month closes with every buffer settled; a session over the 1st is split

`_rollover` settles every open buffer into the closing month and flushes the windows that frees before freezing. An EV session open across midnight on the 1st settles with its energy so far and continues as a new session. A removed load's buffer settles at removal; one whose load stops arriving settles when over. A frozen month can't hold a cost without its counterfactual. Affects D11 §5.9.2.
**Rejected:** carrying the session - October's cost with November's savings.

### D-0591 · The savings sensor is the settled figure; the model figure is an attribute when trusted

`sensor.<appliance>_savings_month` is `cf_cost − settled_cost`, guarded on `settled_cost`, so an open day reads 0 with `pending: true`. New attributes `pending`, `model_confidence` and `model_savings` (only when `ok`). Guarding the live cost would read `no_reference` most of every day, and a model figure shown before calibration was the red bar this replaces. Affects D8 §5.5, D12 §5.15.
**Rejected:** the model figure as the state - uncalibrated numbers in the headline.

### D-0592 · A schema-1 accounting section is discarded, not migrated

`AccountingState.schema = 2`; an older section is logged and the ledger restarts, `partial`, on the next slot. Its month figures are the shadows' that the reference replaces, and its deferred EV slots have no settled counterfactual to migrate. Nothing released carries it (PLAN §7 dec. 36). HA's statistics take the restart as one negative change. Affects D11 §5.9.6, §9 32.
**Rejected:** a migration - nothing to migrate into.

### D-0550 · Where the copy by party lives, and how an entry reaches it

`HouseholdPrice`, its codec, `spec()`, `from_preset()` and the state's dated rates are `core/tariffs/household.py`; the chain by party (`GridEnergy`, `StateLevies`, `StateVat`, `chain()`, `PARTY`) is `core/pricing/party.py`. The config entry goes to minor version 2: `tariff.price` holds the copy and `tariff.review` kept overrides; `tariff.spec` goes. One pure function, `storage.migrate_tariff`, migrates older entries and builds new ones in the flow, so both are alike. `presets/` becomes `rules/`, company files staying as the migration's source until removed. The copy's schema is its codec. Affects D13 §3, §10, §12; D2 §3.
**Rejected:** keeping `tariff.spec` beside the copy for a release - two tariffs in one entry (INV-66).

### D-0551 · A price published with the state's share is split, not left alone

The grid stage writes the grid's own charge: a copy published incl. VAT and levies has them taken out at the national rates for the slot's date, and the state stage adds back the household zone's. `spec()` does the same to fees. Both copies of one tariff then give identical components, a Nord-Norge house pays Tensio's figures ex VAT, and the grid's VAT is the state's line. Source bases: `octopus_energy` and `amber` quote all four parts, other formats spot alone, and a row may state its own. Affects D1 §5.3, D13 §8, D11 §5.8.
**Rejected:** adding only what's missing - a Nord-Norge household would pay VAT it doesn't owe.

### D-0552 · Country modules: ISO codes, dated rates, conditions

33 modules keyed by ISO 3166 as `hass.config.country` holds it (`GB`, `GR`), each with its TEDB code. A date before a module's first rate uses that rate. A rate may be limited to a contracted power (`upto_kw`: Spain's 10 %) and carry an announced end (`until`: Ireland's 9 %), which `preset_age.py` lists as it nears. Zones are keys (`NO`: `nord`, `tiltakssone`; `SE`: `norr`). Levies ship for NO (forbruksavgift, Enova) and SE (energiskatt). `vat_check.py` reads TEDB's electricity rate, ignoring exempted rows. Affects D13 §5.1, §9, §9.1.
**Rejected:** refusing slots before the first rate - a backtest of older history would fail.

### D-0553 · Savings by party: the grid's VAT is the state's; the flow stops offering VAT

A slot's price carries its split by party (`SlotPrice.parts`); each load's month accrues savings by party at close, settlement and re-price, and capacity savings go to the grid. A Norgespris month saves on grid and state, never on the supplier. The add-on step no longer offers `vat` or `levy` where the module knows them, nor the grid charge the copy has (INV-71). Affects D11 §5.8, §9 21; D8 §5.1.
**Rejected:** booking the grid's VAT to the grid - a VAT change would move the grid's savings.

### D-0554 · What the first tariff-sources step leaves for later

`GridTariff` gets `currency`, `basis` and `capacity_id` and leaves out `per_load`, `switched` and `feed_in` until they have types; `SupplierContract` carries kind, basis and provenance until the supplier step moves the markup and fee into it. The next-year Tensio fixture stays in the rule format: the scenario runner builds curves from it, and it moves with the benchmark houses. Affects D13 §3, §12.1, §19 11.
**Rejected:** rebuilding the fixture now - changes every simulation for a file that's rewritten later.

### D-0555 · Where a country's time zones and its credit live

Each country module lists the IANA zones that pre-select it; `test_no_timezone_literals.py` allows zone names in `core/tariffs/countries/` too, since they only choose a flow default. The credit note is built from the sources registered for the country, each declaring its `Credit`. The country is asked in the electrical step, only without HA's. Two lists of one fact drift. Affects D13 §5.1, §6, §6.1; D8 §5.1.
**Rejected:** the zone table in `markets.py` - a market's clock and a country's zones are different facts.

### D-0556 · The flow by party

Electrical → `postcode` (where the module has a directory; Kartverket for NO) → `tariff` (the country's operators, then shipped rule files, then "not listed" and "enter it myself"; the credit under the list) → `tariff_product` → `tariff_zone` (when the operator spans zones and no postcode settled it) → `tariff_confirm` (the source's gaps) → `tariff_steps` (figures incl. VAT) → `tariff_preset` (the table, what the plan does, source and credit) → target → `prices` → `modifiers` (the supplier's own lines, including `supplier_tou`; Norgespris asked with the agreement) → `state` (VAT and levies stated, schemes asked) → export → carriers. State overrides (O4) are an options flow. An unresolved postcode skips the step; it's stored and redacted from diagnostics. Affects D13 §6; D8 §5.1, §5.17; D1 §5.4.
**Rejected:** `tou_schedule` with a party switch - one add-on writing two parties' lines.

### D-0557 · The renewal's clock and what it writes

The timer fires at 03:17 local on `renew_at`, never within an hour of start (INV-73). A failed renewal retries after an hour, doubling to a day; `tariff_stale` when it has failed and `valid_to` has passed. The renewal walks the same ladder with the household's confirmed answers; a source that disagrees with a confirmed field keeps the household's answer and raises `tariff_review`. The entry is written with the runtime's `_known_data` set first, so the listener doesn't reload; spec and chain are swapped in place. Affects D7 §5.9, D13 §10.
**Rejected:** reloading on renewal - releases and restores every load for no wiring change.

### D-0558 · Reasons and money by party on the surface

`plan_status` carries `why_party`, `why_until` and `why_difference` while a load waits: the party whose price falls most before its next start. Price slots carry `parties`, and the synthesising forecaster writes the grid charge, levies and VAT as components so the tail splits too. The month's cost by party puts capacity on the grid and export credit off the supplier; cost and savings sensors carry `by_party`. Affects D12 §5.13, D11 §5.8, D1 §5.5.
**Rejected:** naming a party only when it explains the whole difference - on spot every wait mixes two.

### D-0559 · The tariff canary is a tool and a scheduled workflow

`tools/tariff_canary.py` fetches every registered source's live endpoint with the integration's User-Agent, requires operators and an accepted tariff, and compares each company across the tiers that list it, as the household pays it. It exits 1 on any finding; `tariff-sources.yml` runs it nightly and opens one issue per day of findings. Affects D9 §5.15, D13 §5.7.
**Rejected:** comparing raw documents - sources publish on different bases.

### D-0560 · fri-nettleie as one archive, held in memory for one flow

`fri_nettleie.py` downloads the repository tarball (405 kB) and reads `tariffer/*.yml` and Elhub's `grid_owners.json` member by member without extracting, skipping `tariffer/old/`. The YAML is parsed in the executor once per `Http`, so a flow's list, copy and confirmation share one download. Every download is released once the copy is taken, a renewal returns or the flow ends; nothing reaches disk (D13 §5.2 rule 6). NVE's county list for the month gives each company its zones. Affects D13 §5.2, §5.4, §11.
**Rejected:** caching the archive in `.storage` - downloaded data doesn't outlive its use, and the copy in `entry.data` already survives an outage.

### D-0561 · A yearly step fee per month, to 1/100 øre

fri-nettleie prices steps per year; the copy stores them per month, rounded to 0.0001 NOK, since `Decimal(1214)/12` doesn't terminate and the copy read back must equal the copy written (D13 §19 4).
**Rejected:** storing the yearly figure - every other source gives monthly steps.

### D-0562 · What fri-nettleie leaves out is asked once; the site's fuse never

An unknown method is asked as a choice of four (`TRE_DØGNMAX_MND` pre-selected), a missing threshold rule as yes/no, a stale file as "these match my latest bill". An answered gap isn't asked again. `OV_TREFASE`'s fee is chosen by the main fuse the electrical step already holds; only a site without one is asked. Affects D13 §5.6.
**Rejected:** sending such companies to the template - asks more than the one missing fact.

### D-0563 · A company across tax zones asks the county

Where NVE lists a company in counties of several zones, step 1b offers those counties and stores the chosen one's zone; a postcode that settled it skips the step. NVE's county names are trimmed. Households know their county, not zone names. Affects D13 §6.
**Rejected:** asking the postcode again - a household that skipped it chose not to give it (O17).

### D-0564 · Norway's cross-checks: fri-nettleie's contract only, for now

The canary checks every company in the archive gives a copy the model accepts. D13 §5.4's cross-checks aren't built: Strømpriseridag sources its data from fri-nettleie, so comparing them checks fri-nettleie against itself; Tensio's price page carries content signals in its `robots.txt` that restrict automated use, so no adapter reads it; Digin (Elvia, Glitre) needs API keys as CI secrets that don't exist yet, and without them no fixture can be captured (§5.2 rule 4). Affects D13 §5.4, §17.
**Rejected:** building the Strømpriseridag comparison - it would flag lag as error every time fri-nettleie publishes first.

### D-0565 · A cabin in Nord-Norge is exempt like a home

Merverdiavgiftsforskriften § 6-6-1 a) counts holiday homes and cabins as household use, so the Nord-Norge exemption (mval. § 6-6) covers a cabin exactly as a home. Affects D13 §9.
**Rejected:** a cabin zone - the regulation doesn't separate them.

### D-0566 · A test sees only the tariff sources it registers

An autouse fixture takes every shipped adapter out of the registry per test; a test that wants fri-nettleie registers it and serves the captured archive (`tests/builders/tariff_sources.py`). Otherwise every Norwegian flow test would reach GitHub with sockets closed. Affects D9 §5.15.
**Rejected:** serving every adapter's fixtures to every test - 73 real companies bury the named fakes.

### D-0567 · Eltariff: which tariffs a household can have, and where a version starts

Household tariffs are `consumption` tariffs whose name names a fuse up to 63 A or a flat, not high voltage, with no reactive-power charge. A version starts wherever a non-tax component's validity does; a cut where nothing paid changes is merged; the copy ends where energy prices stop being published, so renewal fetches the rest in time. Prices are `priceExVat`; `reference: "tax"` components are the SE module's; two priced power components are refused until multiple peaks exist. Validity to 2100 or later is open-ended. The standard has no customer-type field. Affects D13 §5.11.
**Rejected:** offering every consumption tariff - E.ON lists 38, eight of them high voltage.

### D-0568 · A Swedish household is asked whether it pays the northern energy tax

Every Swedish company from Eltariff or Ei's file lists both SE tax zones, so step 1b asks once: the national rate or the reduced northern one. Neither source places customers by municipality, and Sweden has no postcode directory in v1. Affects D13 §5.3, §9.
**Rejected:** asking only for companies known to serve the north - nothing published says which.

### D-0569 · Ei's household file is a T6 source

`ei_household` reads Ei's `Hushållskunder.xlsx` (link read from Ei's page each time, parsed with the standard library) as a document source, below every API (INV-75): per company and network area and customer group, authority and fixed fees per year, one or two energy rates, excl. VAT. One version per year from last year; the power fee is asked; two rates ask the first one's hours. D13 §5.5 names this file as Sweden's source for companies without Eltariff, which is O15's sign-off for this adapter. Affects D13 §5.1, §5.5, §5.11.
**Rejected:** leaving 130 companies on the template - the file is published and the adapter is one registration to remove.

### D-0570 · A grid charge on a share of spot (D13 §18 G22)

`EnergyVersion.spot_share`: the grid energy charge adds that share of the slot's spot price excl. VAT, taxed with the rest of the grid charge. Kraftringen and Skånska Energi charge 5 % of spot, E.ON's capacity tariffs 1.6 %. Affects D13 §18.2, D1 §5.3.
**Rejected:** folding it into a fixed rate at the mean spot - the share is what makes an expensive hour dearer on the grid too.

### D-0571 · Denmark: elpris.dk for the directory and the tariff in force, Datahub for the next season

`elpris_dk` lists the 34 grid areas (postcode → area), builds the area's tariff hour by hour, adds Energinet's system and transmission tariffs and subscription, and appends each later season Datahub has registered (`DatahubPricelist`); Datahub down leaves the season in force. elpris.dk shows only the tariff in force, and a copy without the next season would price winter at summer rates until renewal. Affects D13 §5.3, §5.9, §5.11, §19 3.
**Rejected:** Datahub alone - no postcode directory and no subscriptions.

### D-0572 · Elafgift in the DK module; Energinet's tariffs in the copy

The DK module carries elafgift with its dated rates (skat.dk; elpris.dk agrees) and its announced end. Energinet's tariffs and subscription are company prices and come with the copy (INV-70). Affects D13 §9.
**Rejected:** fetching elafgift - a fetched levy changes silently.

### D-0573 · Several peak charges by composition; nth, per day, kVA

G4: a spec with more than one `PeakTariff` gets a `Combined` evaluator, one `Evaluator` per charge over the spec narrowed to it, each with its own history. The bill is the sum; ceiling, target and slack are the lowest; eligible windows the union at the heaviest weight; level and period the first charge's; the others' histories ride in the first's store section. The rule file carries them as `peaks`. G5: `per_period = "nth"`. G9: `price_period_unit = "day"`. G10: `unit = "kva"` divides by `power_factor`. Helen's rule (the month's third-highest hour, night at 80 %) is checked on a hand-computed month. Affects D2 §3, §4, §5.2, §5.3, §9.
**Rejected:** a tuple of charges inside `Evaluator` - every method branches, and the one-charge case pays.

### D-0574 · A bundled US rate or Australian retail plan is the grid party whole

URDB rates and CDR plans price supply and delivery together; the copy holds them whole as the grid party, excl. (the AU module adds GST). The household's supplier step adds only its own extras. Affects D13 §3, §5.11.
**Rejected:** inventing a split - neither document says whose each charge is.

### D-0575 · Wallonia and Brussels from the regulators' comparators

`cwape` covers CompaCWaPE and BruSim: the postcode's entries, each entry's grid company from one single-rate simulation (the same request the pages send, supplier offers dropped), and a copy from one simulation per meter type, rates as each line's yearly amount over its kWh, excl. VAT. Grid and transmission lines are included; excise and the energy contribution wait for the BE module's levies. BruSim prices a connection-power segment picked from the site's fuse. Affects D13 §5.9, §5.11, §9.
**Rejected:** the price tables directly - they need a supplier login.

### D-0576 · A source's list keyed by the postcode, and products on demand

`TariffSource.operators(http, postcode=None)`: URDB (ZIP) and the CWaPE platform list by postcode, passed by the flow and taken from `entry.data` on renewal; the US and BE modules name their postcode directory (O17). A source may define `products(http, operator, postcode)`, asked once an operator without products is chosen (CDR brands). `Operator.source` names the adapter; `Http.post` sends JSON under the same conduct. Affects D13 §5.1, §5.3, §6.
**Rejected:** a directory step per country - the postcode step already asks it.

### D-0577 · VREG's sheet as a document source; one workbook reader

`vreg_xlsx` reads the year's distribution-tariff workbook linked from VREG's tariff page, overview sheet only: per area and meter, rows excl. VAT. The digital meter's capacity rule is the regulator's (15-minute windows, the month's highest, a 12-month mean, `min_kw` 2.5); the analogue meter a fixed term. O15 names VREG's XLSX as a candidate. `core/tariffs/sources/xlsx.py` reads a sheet with the standard library for both workbook adapters, rounding number cells to nine decimals to return what was typed. Fluvius areas are listed by name. Affects D13 §5.1, §5.11.
**Rejected:** a private copy of Ei's reader - the same parsing and float noise fixed twice.

### D-0578 · URDB: a version per season, the window asked, the importer moved

`openei_urdb` (`DEMO_KEY`: 50 requests a day, a flow is two) lists the utilities serving a ZIP with their rates in force; a rate's demand becomes a version per season over the next twelve months (all-hours and time-of-use charges; several in a month are several peak charges, G4); block demand is refused; a missing `demandwindow` is asked (60 pre-selected); the fixed charge is the fee (G21). The 12 × 24 energy importer moves from `core/pricing/modifiers/tou_urdb.py` into the adapter, since tariff sources mustn't import pricing. Affects D1 §3, §9 7; D13 §5.11, §12.
**Rejected:** keeping the paste importer - every approved rate is in URDB, and a pasted document skips the checks.

### D-0579 · CDR: the demand measurement always asked, 30-minute windows

`cdr_energy` lists the register's 84 brands; a brand's residential plans for the postcode come once chosen (D-0576), and tariff periods become versions from the season in force. A demand charge's measurement (day, month, last 12 months) is always asked with the description's reading pre-selected, because the structured field contradicts the description on the captured plan. A charge named in cents asks the per-kW-per-day price; a kVA charge asks the power factor (0.9). The window is 30 minutes, the NEM's metering interval. Affects D13 §5.6, §5.11, §19 9.
**Rejected:** trusting `measurementPeriod` - bills a twelve-month maximum as a daily one.

### D-0600 · No company's prices ship; an entry still on one is fetched

The twelve company files (Tensio TS and TN, Elvia, eight Fluvius areas, Ellevio) move to `tests/fixtures/presets/`; the integration ships national rules and templates only (INV-70). An entry still naming one migrates offline to a copy naming where it's fetched (`storage.FETCHED_FILES`), `assumed`, with `renew_at` set so the renewal fetches an hour after start at the earliest (INV-73). Ellevio has no capacity charge and migrates to the no-capacity copy. `tools/backtest.py --tariff <file>` replaces `--preset`. The price: a site that skips the release carrying the migration runs up to an hour without capacity control after its first start. Affects D13 §10, §12; D2 §3; D9 §3, §5.4.
**Rejected:** keeping the files a release longer - handled by merge order instead.

### D-0601 · The tests pick a grid company from a fixture source

`tests/builders/presets.py` reads the company files kept as fixtures, and the evaluator's goldens on real tables stay. Flow and e2e tests pick "Tensio TS" or "Fluvius Imewo" from fixture sources registered under fri-nettleie's and VREG's keys, the way a household picks from a source's list. Affects D9 §3, §5.15.
**Rejected:** letting the loader search fixtures in tests - tests a path no household can take.

### D-0602 · ElCom: the category's flat average, the local charges on the grid line

`elcom` (CH) reads the price site's GraphQL: a postcode's municipality by the site's search, else all of them; per municipality, category (H4 first) and year, grid usage and charges become one flat rate and metering a yearly fee; next year joins once published. `aidfee` (the federal Netzzuschlag) is the CH module's levy; municipal and cantonal charges stay on the grid line since they differ by municipality. ElCom publishes no high/low split. Affects D13 §5.3, §5.10, §5.11.
**Rejected:** asking high/low from the bill - makes the household type what ElCom doesn't publish.

### D-0603 · RO: the grid lines from ANRE's comparator, the state's lines in the module

`anre` reads eight distribution zones and one zone's low-voltage household offers; distribution, transport and system service (the same in every offer) are the grid copy excl. VAT. Cogeneration, green certificates and excise are the RO module's levies; the adapter logs when the comparator has moved on. INV-72 names each line's party. Affects D13 §9.1, §5.9.
**Rejected:** carrying the three levies in the copy - they'd be billed as the grid company's.

### D-0604 · ZSDIS: every HDO code a switched window; the two rates asked

`zsdis` (SK) reads the switching-times page's 32 codes into `SwitchedWindow`s (G14); the meter's own code gives the grid's low-rate windows. High and low prices are asked from the bill, and a receiver on winter time all year is asked and read on standard time (G11). The page is the only open statement of the windows. Affects D13 §5.10, D4 §5.16.
**Rejected:** only the meter's code - a water heater's relay often has its own.

### D-0605 · ČEZ's HDO service asks a captcha: excluded

ČEZ Distribuce's switching-times service now answers a request without a verification code with an error. D13 §5.2 ends an adapter at a captcha, so CZ has no HDO source; a CZ household types its windows (G15's `unknown` meanwhile). Affects D13 §5.10.
**Rejected:** solving the captcha - the working-around §5.2 forbids.

### D-0606 · Tauron: the card as published, incl. VAT; OZE and KOG in the PL module

`tauron` reads the calculator page's rate card, which is incl. VAT (its own 23 % row), so the copy's basis is VAT and the OZE and KOG levies, whose net amounts the PL module holds. G11, G12 and G12w are offered, their hours checked against the page's own sentences on every fetch; G13's hours are an image and G14dynamic follows PSE's day-ahead (G19), so neither is offered. Affects D13 §5.10, §18 G19.
**Rejected:** G13 with the commonly quoted hours - the page doesn't state them.

### D-0607 · A load's own tariff: its curve per key, without the house's grid add-ons

`GridTariff.per_load` (`LoadTariff`) and `switched` (`SwitchedWindow`) join the copy. `party.chain_for_load` swaps the grid energy for the load's and drops the household's grid-party add-ons; the runtime builds `Curves.per_load` only for keys a configured load names; `plan_all` plans a bound load on its curve, falling back to the house's. The load review offers `grid_tariff` and `switched` only where the copy has either. Affects D1 §5.3; D4 §5.16; D5 §4.
**Rejected:** a curve per load always - a full composition per load per price tick.

### D-0608 · A switched load: headroom closed, the plan clamped, the grant hard-capped

Outside its windows a switched load's headroom is 0, its plan's slots 0 (`grid_switched`), and D6's `GridSwitched` (a hard scope, sorted first) grants 0 at every stage, a comfort floor included. An unknown code has no window (G15): the load is `delegated`, never written or planned, and reserves its nameplate only while it draws. The grid's relay is open whatever is granted. Affects D4 §5.16, D5 §5.1, D6 §2, §5.2.
**Rejected:** a preference scope so a violated floor could try - the relay is physical.

### D-0609 · The power tier on a flat day; LU's surcharge billed at window close

On a flat day with a priced limit, `deadline_fill` fills by (price, index, tier), so the night fills under the limit first (D5 §9 23). D11 prices each world's excess at window close from `priced_limit_now` and the window's own kWh, actual and counterfactual, inside the capacity line. The counterfactual book keeps days, not windows, so D2's bill can't see the shadow's windows. Affects D2 §5.8, D5 §5.1, D11 §5.4.
**Rejected:** the surcharge in D2's bill - only the actual world's windows exist there.

### D-0610 · PT's VAT band on the month to date

A country module may carry a `VatBand` (PT: 6 % on the first 200 kWh, 300 for a large household, up to 6.9 kVA; the islands 4 %), read by `StateVat` on `ctx.mtd_kwh_at`, the boundary belonging to the full rate. The runtime's month to date was still 0 (as for Norgespris's cap and `cumulative_tier`) until D-0612. Affects D1 §5.4, D13 §9.1.
**Rejected:** feeding the month to date here - it touches every modifier that reads it.

### D-0611 · Templates for IT, PT, FR and IE; AT, SI and DE Modul 3 wait

Rule templates `it/contracted` (kW, +10 % tolerance per ARERA, G20), `pt/contracted` and `fr/kva` (kVA, trip) and `ie/nopeak`, each the module's `rule_template`. Not built: AT's SNE-VO tables (document source, O15), SI's five blocks (a union of season × day type × hours per block that one `PeriodLimit` per block can't express without asking a kW several times, G3), DE Modul 3 (a commercial API, O19). Affects D2 §9 41; D13 §5.10, §17, §18.
**Rejected:** SI with repeated limits - asking one agreed power three times (INV-74).

### D-0612 · D1's month to date comes from D3's closed windows

`WindowState.month_key` and `month_kwh` sum the local month's closed windows; `WindowMeter.month_to_date_kwh(now)` adds the open one; `pricing.context.month_to_date` projects at the month's mean rate and restarts a later month from zero. The runtime's price contexts read it, so Norgespris's cap, `cumulative_tier` and PT's band see the month. No meter reads 0; year to date stays 0. Affects D1 §2, D3 §4.
**Rejected:** the ledger's `import_kwh` - accounting feeding the planner, against INV-68's spirit.

### D-0613 · A load on its own meter is billed on its own curve

`CloseCtx.load_curves`: the load's cost, counterfactual and re-pricing read its own curve, and the site's line moves that load's kWh from the house's price to its own, by party too. D4 §5.16 promises D11 bills a tariffed load on its own meter (G13). Affects D11 §5.1, §5.8.
**Rejected:** billing everything at the house's price - a §14a heat pump's cheap kWh would read as dear.

### D-0614 · Eltariff's two power prices are two peak charges

A version with several power prices (night and day) becomes several `PeakTariff`s on their own hours, billed side by side by the `Combined` evaluator (G4). Hours that differ by day type within one price are still refused. Affects D13 §5.11, §18 G4.
**Rejected:** refusing until asked - households have the tariff today.

### D-0615 · A site with no capacity component publishes no ceiling, not an infinite one

The ceiling sensor is unknown when the ceiling is infinite, and `metric` when the level has none; a price-only or no-peak site failed to add both (`inf` into a numeric sensor, `round(None)`). Affects D8 §5.5.
**Rejected:** publishing 0 - reads as a closed gate.

### D-0616 · The tariff-sources series joins main: the settled ledger and the new cards

Merging the tariff-sources work with main: D11 is the settled-reference ledger, with the series' additions on top (savings by party as each slot settles, energy cost by party per slot, a priced limit's surcharge in both worlds, a tariffed load on its own curve). The frontend is the second card set as delivered: the price strip's party stack and source credit aren't drawn yet, though the sensors still carry `parties` and `credit`. The price card's energy part uses the state stage's VAT where the chain is by party. Affects D11 §5.4, §5.8, §5.9; D12 §5.13.
**Rejected:** re-applying the party stack to the new cards in the merge - a card change belongs in its own step.

### D-0620 · The dashboard layout is a response action

`powerplan.get_dashboard` (`SupportsResponse.ONLY`: `site`, `language`, `hidden_views`, `hidden_cards`) answers `async_dashboard_config`, the former websocket command's body. `strategy.ts` sends HA's `call_service` with `return_response: true`. A response action is HA's channel for "answer me something", as `dump_state` already uses (PLAN §7 dec. 42), and the strategy's `entry_id` option keeps its name. Affects D12 §5.16, §9 4; D8 §5.7, §9 38.
**Rejected:** keeping the private websocket command - a private channel where HA offers a public one.

### D-0621 · The spot rides on `price_forecast`; the card computes `tomorrow_available`

`_slots` adds `spot` (ex VAT, from the reference curve where a fixed price exists), the row adds `fixed_price`, and `fixed_price_savings` adds `today_kwh`. `price-card.ts` builds its `Spot` object from these states, so its rendering is untouched; `tomorrow_available` is a known slot from the next local midnight. A state pushes on change where the card polled every 15 minutes. Affects D12 §5.16, §9 27; D8 §5.5.
**Rejected:** the separate spot command - a snapshot of the same data.

### D-0622 · The frontend module is a Lovelace resource the integration keeps

`dashboard/resource.py` reads `hass.data[LOVELACE_DATA]`; in storage mode it keeps exactly one `module` item for `/powerplan_frontend/powerplan.js` with the current `?v=`, using the collection's own create, update and delete, otherwise `add_extra_js_url`. `lovelace` joins `after_dependencies`; the item is removed with the last entry. HA 2026.9's dashboard panel loads resources itself, so the strategy's module is fetched by the page waiting for it. It's one row the integration owns and the household can see and delete, not a dashboard created unasked. Affects D12 §5.5, §5.16, §8, §9 26.
**Rejected:** `add_extra_js_url` alone - the page can ask for the strategy before the module arrives.

### D-0623 · The stale-bundle check reads `lovelace/resources`

`version-check.ts` reads the resource item's `v` from `lovelace/resources` and compares with the loader's own; with no item (YAML resources) it does nothing. The version command goes; `module_key` stays to write the key into the resource. Affects D12 §5.15, §5.16.
**Rejected:** a command that repeats a key the store already holds.

### D-0617 · A tariff download is read to its end

`Http` read a body with `StreamReader.read(MAX_BYTES + 1)`, which returns whatever has arrived: fri-nettleie's 405 kB archive came back as 4.8 kB and the flow failed with "Unknown error". The body is now read chunk by chunk to its end, stopping one chunk past 5 MB; a cut archive is a `QualityError`, so the ladder falls to the next tier. The rule schema is read once at import, not in the event loop. Tests served captured documents and never met a real stream. Affects D13 §5.2, §11.
**Rejected:** `read()` and a size check after - buffers any size before the cap applies.

### D-0618 · The grid summary no longer says what the plan does with each rule

The tariff summary drops "Your grid company decides this, and PowerPlan plans by it:" and its lines for every tariff, keeping the rules, the source and the credit. The step is about what the grid company charges. Affects D13 §6, O10.
**Rejected:** keeping a line for the capacity step - the plan's behaviour belongs in the docs.

### D-0624 · A pushed tag publishes the release

`.github/workflows/release.yml` runs on a `v*` tag: hassfest and HACS on the tag, a check that the tag equals `manifest.version`, then `gh release create --generate-notes` (a tag with `-` is a pre-release). The root README gains badges (CI, nightly, release, HACS custom, the HA floor) and a new introduction. Affects D14 §2.2 dec. 13, §5.8.
**Rejected:** a hand-kept changelog - a second record of what the commits already say.

### D-0625 · The loader's key moves to `__ppKey`; `__ppBundle` is the shim's

`bundle.ts` writes the loader's `?v=` to `globalThis.__ppKey`, and `__PP_BUNDLE__` reads it there. `__ppBundle` is left to `strategy-shim.ts`, which detects an older bundle loaded first by comparing it with its own `BUNDLE`; with the key on `__ppBundle`, the new bundle overwrote the old value first and the toast never showed. Affects D12 §5.17.
**Rejected:** the shim reading a "previous" global - the shim stays as delivered.

### D-0626 · The third card set's styling, without its backend

The card files are copied as delivered, except `price-card.ts`, which keeps `spotFromStates` and `button.press`. Its backend pieces (a month-cost sensor, a compatibility command for the deleted websocket, D12 §9 25) aren't taken. Its Now-view layout is applied to `layout.py` as layout only (no peak-warning tile, one heading badge, no price track); its live-card patches go into the window, timeline and period-summary cards. The step fee comes from `level`. Unused `card_*` keys go. Affects D12 §5.17, §5.1, §9 29.
**Rejected:** leaving `layout.py` alone - the removed tiles are laid out there.

### D-0627 · The peak warning counts only what D6 won't hold under the ceiling

A coming window's `expected_kwh` is the uncontrolled term (D10's baseline, else the EMA) plus, for each no-vote demand, `max_w × window_h` bounded by `required_kwh`. Plans don't count: D6 caps every plan-driven grant at the ceiling (INV-1), and only violated comfort floors and running cycles pass it. A warning of 11 kWh against 10 turned out to be 6.3 kWh of an EV plan with no car connected plus the tank's plan. `urgent` plans now count as no-vote. The roast scenario's lead falls to the EMA's (about 33 min to crossing, first seen 3 min before the window); D9 §5.3's ≥ 20 min stands for a confident baseline. A shorter EMA constant would warn on 5-minute bursts. Affects D7 §5.4, §9 12, §11.
**Rejected:** keeping plans in the sum and fixing the planner - plans fill to within 0.95·ε of the warning threshold, so any baseline error trips it nightly.

### D-0628 · A kept plan that no longer fits the room above it is replaced

`plan_all` keeps a previous plan past the hysteresis (INV-32) only while every slot ahead reserves no more than the headroom the higher-priority loads left now, plus ε_w; otherwise the fresh plan is adopted. An EV plan kept from before the water heater re-planned twice left an hour at 10.7 kWh against a 10 kWh target. INV-32 protects against price noise, not against a plan overlapping room its betters took. Affects HLD INV-32; D5 §5.1, §5.9, §9 26, §11.
**Rejected:** clipping the kept plan to today's room - the clipped energy is lost and the next cycle replans anyway.

### D-0629 · A slot reserves what it plans to draw, not the cap it publishes

A planned slot takes from the loads below it its planned mean draw, `(kwh + hold_kwh) / hours`, bounded by `envelope_w`; an envelope of 0 reserves nothing. For `deadline_fill` it's the same number; for `heat_capacitor`'s bank and hold rows it's what the store will actually take. Three banked floors reserved 2.1 kW all night while planning almost nothing, and the EV lost that room. `urgent` is unchanged (D-0255). Affects D5 §5.1, §9 27, §11.
**Rejected:** reserving the cap - the ceiling is energy per window, and D6 serves priority live anyway.

### D-0630 · A load waiting for its run says the run

While `plan_status` is `waiting` or `idle` with a run ahead, `reason`, `reason_key` and `reason_params` describe it: `planned`, `{time, kwh}`, "Planned from 22:00 · 7.6 kWh"; otherwise they stay the gate's `ActionReason`. `planned` is `plan_status`'s own key beside the closed set. The appliances card adds "from 22:00". A tank read "Waiting for cheap power" with "Reason: Already set", which sounded like waiting to cool to its resting setpoint. Affects D8 §5.16, §9 39; D12 §5.6, §9 30.
**Rejected:** a new `planned` state - `waiting` already means that, and the state set is what automations hold.

### D-0631 · A price entity source is built by its row's kind, with its stored options

`runtime._price_source` builds `ActionSource` or `EntitySource` by `formats.entry(format).kind`, each from `formats.build(format, options)`, which decodes stored options through the modifiers' `decode_options` and drops names the schema doesn't have. `EntitySource` takes an optional `second_entity_id` for Octopus's tomorrow entity. `formats.build(key)` without options raised for five of fourteen keys, and action rows would have been wrapped as entities. Affects D1 §2, §6.
**Rejected:** a second `EntitySource` for tomorrow - both would share the class key, and the flow would store two rows for one choice.

### D-0632 · The format select has no default, and an unrecognised entity is refused

The format select is `vol.Optional` with no default on first setup; empty means the detected format. An entity no row claims, with nothing chosen, is refused with `price_format_unknown`. The selector covers `sensor` and `event`, unfiltered by platform. The old default (the first key, `amber`) was submitted as the answer on every setup. Affects D1 §6.
**Rejected:** filtering by platform with a "something else" path - two paths for one question.

### D-0633 · One format-options step for every row; derived answers never asked

`prices_format` is one step rendered from the row's schema, shown only when the row fits any entity, publishes tomorrow on a second entity, or has a required field with no default and nothing derived. `formats.derived(key, EntityFacts)` answers `config_entry`, `currency` (from the unit) and a row's own `from_entity` hook (Tibber names the home only with two price devices). Only 3 of 20 rows show the step on first setup. Affects D1 §6.
**Rejected:** a step per row - 20 steps × 3 language files for repeating fields.

### D-0634 · Six more price rows; `tibber_prices` keeps `tibber_action`'s basis

`epex_spot`, `zonneplan_one`, `frank_energie`, `cz_energy_spot_prices`, `tibber_prices` and `stromligning` are registered, each with a fixture from the integration's own source. `symbol_unit` reads `€`, `£` and `Kč` as codes and nothing else. `generic_list` gains `tomorrow_attribute`, a dotted `value_key` and `scale`. Both Tibber rows read the same `total`, so their basis stays spot alike. Affects D1 §2.
**Rejected:** reading `kr` from the site's currency - a Swedish house with a Danish sensor would be priced wrong silently.

### D-0635 · A vocabulary charger is one `VocabularyCharger`, registered from its own module

`VocabularyCharger` is a frozen dataclass saying where a charger's limit, stop/start, status and reads are (`Find`: domain, name tokens, device class, exclusions), with its status vocabulary and quirks; it implements `match`, `bind`, `provisions` and `quirks` once. `ocpp`, `wallbox`, `peblar`, `v2c` and `goecharger_api2` each register an instance. `DeviceProfile.key` becomes a read-only property. Affects D4 §5.9.
**Rejected:** one class per charger - none has a quirk that isn't data.

### D-0636 · OCPP pauses by its station-wide limit; charge control isn't bound

`ocpp` binds *Maximum Current* (a `ChargePointMaxProfile`, 0 A up) with `limit_pauses`: 0 A holds the car, and it holds with or without a transaction, so nothing is re-sent on plug-in. *Charge Control* sends `RemoteStopTransaction`, ending the session as `Finishing`, which would latch every pause as done (as with Zaptec, D-0372). The per-transaction limit is the separate *Session Current Limit*. Affects D4 §5.9, §10.
**Rejected:** binding *Charge Control* as ENABLE - some chargers need re-authorising to start again.

### D-0637 · ENABLE in the charger's own spelling; V2C's status is its plug, go-e's the API code

`EnableSpec(find, on, off)`: the first value of each is written and every value reads back; an unknown value reads unavailable. V2C's *Pause session* is on while paused (`on=("off",)`); go-e's stop/start is a select (`on=("2", "0")`, `off=("1",)`). V2C publishes no charge-point state, so its status is the plug sensor; go-e's *Car state* is translated into HA's language, so the status is *Car state [CODE]*, which ships disabled. Affects D4 §5.9.
**Rejected:** the mapping in `Quirks.option_names` - changes `BoundDevice` for every profile to serve two.

### D-0638 · KEBA waits for a device

No `keba` profile in v1: the core integration has no config flow and none of its entities sets `device_info`, so the load flow, keyed by device, can't pick it (D4 §5.9's own condition). Affects D4 §5.9, §9 16, §10.
**Rejected:** offering it through the entity picker - the subentry is keyed by a device.

### D-0639 · The day-type add-on names its announcing entity; its events persist beside the slots

`day_type` gains `entity` and `day_offset` (Advanced) fields; the runtime builds an `EntityEventSource` from them (`runtime.EVENT_MODIFIERS`). Rates are named as the sensor writes the type, case-folded, so no mapping is asked. The event store persists as the `prices` section's `events`. D1 §6's day-type entity had no field anywhere, so Tempo priced only its fallback. Affects D1 §6, §7; D7 §5.5.
**Rejected:** a separate event-sources step - the DSO-limit UI is v1.x, and a day type without its entity can't be configured.

### D-0640 · The tick sees events in force; a changed announcement reprices and plans

`Inputs.events` is `EventStore.in_force(now)` in the tick and `all()` in the plan; the planning cycle prunes events ended over an hour ago. A state change on an event entity polls every source, and a changed store rebuilds the curves and plans. Each source is polled once at start. Curves are built after a fetch, so a colour announced between fetches would otherwise wait for the next one. Affects D7 §5.2, §5.3, §5.5, §9 18.
**Rejected:** rebuilding curves on every plan - four full compositions an hour for an input that changes daily.

### D-0641 · Three market houses on one builder; Tempo colours announced into the runner's event store

`fi_linear`, `es_contracted` and `fr_tempo` are `nordic_detached`'s twelve loads under another market, built by one `_market_house`. `fr_tempo` prices energy as a `day_type` add-on over a flat source, and `TempoSim` announces each day's colour at 10:40 the day before; the runner builds an `EventStore` from the announcer and passes what's in force as `Inputs.events`. ES and FR are TT 400 V three phase, since a single-phase supply can't carry the three-phase loads. The FI and SRP shapes are benchmark-only rules. Affects D9 §5.9.
**Rejected:** Tempo prices as a known price regime - tests nothing about acting on an announcement.

### D-0642 · `us_demand` waits for the heat pump's cooling mode

Three market houses ship; `us_demand` and its cooling scenario wait for the cooling mode D4 §5.14 specifies (D4 §9 34). The scenario's first assertion is pre-cooling before 15:00, and `HeatPumpType.comfort` and its store only heat so far; D9 §5.9 specifies the house's climate, tariff and season. A baseline built now would move as soon as cooling lands. Affects D4 §5.14, §9 34; D9 §5.9.
**Rejected:** `us_demand` with only its demand half - a Phoenix summer house whose largest load can't run.

### D-0643 · Cooling is a setting of the appliance, not the unit's live `hvac_mode`

A heat pump whose match offers `cool` is asked *Plan for cooling*; the answer sets `params.direction`, and the profile, room store and setpoint kind are built for it. The household switches it at the season's change. The store, profile and kind are built once from the subentry, so a live flip would leave a heating store under a cooling profile, and the unit's mode also changes for an open window or *dry*. Affects D4 §5.14, §9 34.
**Rejected:** reading `hvac_mode` every tick and rebuilding - drops the plan's store mid-plan.

### D-0644 · `us_demand` holds its air conditioning; pre-cooling is cooling before the window and coasting through it

The heat pump cools at 24 °C with `follow_presence` off; the scenario runs two August weekdays. Pre-cooling: the unit's energy 10:00-14:00 exceeds 14:00-20:00 each day. Demand: every on-peak 30-minute window stays at or under 5 kW. `WeatherSim` takes its climate normals as fields. With the away setback the planner doesn't know when the household returns, so can't cool ahead; with the target held it cools until 14:00 and lets the room coast 24.2 → 24.9 °C through the peak. Affects D9 §5.3, §5.9.
**Rejected:** teaching `heat_capacitor` to bank ahead of a capacity window - a D5 change the demand doesn't need yet; noted as a gap.

### D-0645 · Flow text within budget, the detail on the page; aborts link to troubleshooting

Every non-review step of the home, circuit, group and room flows ends with `[How this works]({docs})`, supplied by `doclinks.step_placeholders`. Step texts are cut to 30 words and 2 sentences, field texts to 15 words and one sentence, in both languages; the rest is on `setup.md` or `circuits-groups-rooms.md`. Aborts whose fix is elsewhere link `troubleshooting.md#<reason>`. D14 decision 7 and §5.4. Affects D14 §5.4.
**Rejected:** raising the budgets - HA renders a field's description under the field, and the budgets come from the review's screenshots.

### D-0646 · The appliance flow links its type's page; a type page lists its own questions

`LoadSubentryFlow.async_show_form` merges `doclinks.step_placeholders("load", step_id, self._type)`: the index before a type is chosen, the type's page after. `tools/docs.py` gains `questions:<type>`, that type's questionnaire in order. The five-word budget for option labels skips the word-bank selectors read through `Text.word`, which are sentence parts, not choices. Over-long dropdown labels are shortened, the detail moved to `setup.md`. The eight types share steps, so a per-step table would list every type's questions on each page. Affects D14 §5.4, §5.6, §9 4.
**Rejected:** a step id per type - multiplies steps and translations by eight for a table.

### D-0647 · Troubleshooting holds the aborts and symptoms; actions carry `{docs}`

`troubleshooting.md` has a section per repair, per linked abort, for three symptoms (`dashboard`, `not_running`, `over_target`) and for diagnostics. `services.py` registers every action with `description_placeholders={"docs": doc_url("actions", name)}`, and descriptions end with the link; the generated `actions` table strips it. Every `docs-*` quality-scale rule is done or exempt. HA 2026.9's `async_register` takes `description_placeholders`, so the action editor shows the link. Affects D14 §3.1, §5.4.
**Rejected:** no link on actions - the action editor is where an automation author meets them first.

### D-0648 · The PV forecast rides the quarter-hour cycle; the preferences listener outlives nothing

`energy_solar` is fetched by `_fetch_production_if_due` before the lock, in `_fetch_then_plan` and `_on_quarter`, at most hourly. The Energy manager's `async_listen_updates` has no unsubscribe, so the site's listener returns at once once the site has stopped. A forecast that didn't answer keeps the last series; only a missing or changed platform API clears it and raises `pv_forecast_unavailable`. The quarter-hour cycle is the planning loop's only wall-clock trigger (D7 §5.2). Affects D10 §5.5; D7 §5.2, §5.3.
**Rejected:** an hourly timer of its own - plans twice at the top of the hour.

### D-0649 · The export limit is asked in kW, suggested, and carried to the planner

The electrical step's Advanced section asks *Export limit* in kW when a production sensor is bound, as a suggestion so it can be cleared; stored as `export_limit_w` and passed through `SiteContext` to every `PlanContext`. D3 §6 asks it only of a home that produces; installers state it in kW; a default couldn't be removed. Affects D3 §4, §6, §9 21.
**Rejected:** a site knob - it's a property of the connection, like the fuse.

### D-0650 · The plan's PV figures are energy per slot

Slot rows carry `production_kwh` (the forecast's energy over the slot) and `surplus_kwh` (that less the offered baseline, floored at 0), not watts. D12 §5.6 names them, the timeline card reads kWh, and ceiling and baseline beside them are kWh per slot. Affects D10 §5.5, D12 §5.6.
**Rejected:** watts converted in the card - the card already reads kWh.

### D-0651 · `Demand.import_w`: a battery takes the grid only where its plan charges; a planned discharge runs

`Demand.import_w` is the most of `max_w` that may come from the grid (`None` is all). A battery wants a charge whenever it has room, with `import_w = 0` outside force, so D6 grants it the measured surplus alone unless its plan slot charges, whose `grid_w` is then the limit. A free slot charges from the sun or holds, as D5 §5.8 always said. A negative envelope for a load that offers discharge is now granted at stage 0, bounded by the inverter and what the house would import without it; step 5 had read every negative envelope as idle, so no planned discharge ever ran. Grid charging stays the household's choice (D-0209). Affects D4 §4, §6.6; D5 §5.8; D6 §5.3.
**Rejected:** a battery exception in the allocator - a device-type conditional that still leaves unplanned slots free.

### D-0652 · The effective curve is bands; two strategies plan on the bands, the rest on the curve at their draw

A slot's surplus is `(watts, price)` bands: above the export limit at `min(0, p_out, p_in)`, the rest at `min(p_out, p_in)`. `deadline_fill` and `surplus` split each candidate into bands then the grid, cap it at `min(max_w, headroom + surplus)`, and run the greedy over `(slot, band)` pairs. `cheapest_hours`, `best_save`, `heat_capacitor` and `run_once` rank on `PlanContext.effective`, the import curve priced at the load's `max_w` through the bands. `plan_all` attributes each slot's surplus share and reserves only its grid part. Capping bands at `p_in` keeps cost rising with watts, which keeps the greedy exact (§9 17). Without surplus, `effective` is the import curve and every plan is identical. Affects D5 §2, §3, §5.8.
**Rejected:** bands in every strategy now - those strategies choose slots, not watts within one.

### D-0653 · `surplus` is offered only where a production sensor is bound

`surplus` is registered for `ev`, `water_heater` and `generic_switch`, and listed in the flow and the strategy select only with a bound production sensor (the export limit's test). Its fields (`grid_top_up`, `min_surplus_w`) are strategy parameters with defaults. A generic switch, which gains a real choice, now shows the strategy select. Without panels a surplus-only appliance never runs. Affects D4 §3, D5 §6.
**Rejected:** offering it everywhere - a choice that silently does nothing.

### D-0654 · The Phase 7 scenarios run on the reference house with 8 kWp, forecast from its own simulator

`house()` gains `pv_kwp`, `battery`, `battery_soc` and `export`; `tests/sim/battery.py` is a signed-setpoint inverter over a 10 kWh LFP store. A house with panels gets `House.pv_forecast`: each hour's mean of the simulator, confidence 0.7 for a day and 0.5 after, as `energy_solar` sets it. `export` builds an export curve. Scenario dates are checked against the household and price simulators (a summer Sunday with the car home, a winter Tuesday after it left, the deepest negative-price weekend). A forecast from the same simulator isolates the planner from forecast error, which the replan trigger handles. Affects D9 §5.3.
**Rejected:** a noisy forecast - every threshold would become a forecast-error threshold.

### D-0655 · A production miss replans once per episode

After each tick the runtime compares measured production with the forecast; an episode starts at 30 % or more off, and after 15 minutes the runtime plans once with trigger `forecast`. It ends when they agree. Night and sites without a production sensor never start one. Too little sun leaves surplus plans short, too much leaves surplus unplanned; once per episode is D5 §9 20's "exactly one replan". Affects D5 §5.9, D7 §5.3.
**Rejected:** comparing in the engine's tick - the series lives in the runtime.

### D-0656 · Surplus in the ledger: attributed at close; the counterfactual's surplus from the grid and the loads

D7's slot close carries the site's production and each load's planned surplus claim (`inf` for `import_w = 0`). D11 gives self-consumed production (`production − export`) to claimants up to `min(claim, drawn)`, pro rata when short, priced at the export price, the rest at import. Without a production reading the pool is `export − import + Σ loads`, an estimate. A discharge while the site exports net is priced at export. The counterfactual house's surplus is `export − import + Σ loads` in every slot, algebraically production minus uncontrolled, so the shadow needs no production sensor. Affects D11 §5.2, §5.3; D7 §5.2.
**Rejected:** pricing every load at import and crediting the sun to the site - the car that waited for noon would show no saving for it.

### D-0657 · `au_solar@1` on a wholesale price; `nl_pv@2` across the net-metering end

`au_solar@1` is the twelve loads in Sydney: single-phase 230 V at 63 A, 6.6 kWp, a 13.5 kWh battery with grid charging, the NEM's duck curve as `SOLAR_GLUT` in AUD exported at spot, a flat 0.12 AUD/kWh network charge (assumed), 60-minute windows. `nl_pv@2` is forecast and exports at the import price until 1 January 2027 and at half spot after. `self_consumption` is recorded only for houses with panels. `au_solar_soak` asserts at least 70 % used at home (75 % measured); `nl_saldering_end` asserts the share rises across 1 January (88.8 % to 94.9 %). The simulated register stays flat while exporting, which folds export-hour backlogs into one window; recorded as a gap. Affects D9 §5.3, §5.9.
**Rejected:** Ausgrid's time-of-use network charge - makes the benchmark about the network's peak window, not the sun.

### D-0658 · Battery hardware: three profile kinds, programs later, the Powerwall not at all

The nine most-installed battery and inverter integrations take one of five shapes: a power command (`huawei_solar`, `solax_modbus`), an operating mode (`goodwe`, `sigen`), an output limit only (`anker_solix`, `ecoflow_cloud`, `zendure_ha`), time-of-use programs only (`solarman`, v1.x), or no power control (`powerwall`, a limitation). A profile is worth building where powerplan can keep re-deciding every tick; rewriting an inverter's day of programs has its own failure modes, since a partial write leaves a wrong day. The three kinds reach 30 604 of 42 697 counted installs. Affects D4 §5.9, §9 35-38, §10.
**Rejected:** one generic profile over a signed W number - only Solax has one.

### D-0659 · A device call may carry follow-ups; an hour is a battery's fail-safe

`DeviceCall.then` is a tuple of calls `writegate.py` sends right after, in order, in the same context, each `blocking=True`; the read-back reads the first call's entity. Solax: the power number, the mode select, the trigger button. Huawei: `forcible_charge` or `forcible_discharge` with 60 minutes, or `stop_forcible_charge` under 50 W. Solax's autorepeat is provisioned to 3600 s. Both return to their own mode on their own if powerplan stops watching (INV-64); a lapse while watching is a read-back mismatch that re-sends. Huawei's read-back is the measured battery power (200 W tolerance), its only witness. Affects D4 §5.9, §5.10, §9 35-36.
**Rejected:** Huawei's 1440-minute maximum - a stopped powerplan would leave a forced discharge for a day.

### D-0660 · `battery_mode`: the grant's sign picks the mode; the allocator counts the whole inverter

A fifth kind writes one `select_option` to `Role.BATTERY_MODE`: a grant of the whole charge power charges, a discharge of 500 W or more discharges, anything else is self-use, which is also the release. `effective_w` is the whole inverter or 0, D6's relay rule. Options are recognised by their words ("PV first" preferred), so a third mode inverter is a row, not a kind change. `goodwe` provisions depth of discharge from the reserve; `sigen` holds its remote EMS switch on. Neither exposes a power number, so powerplan decides only when. Affects D4 §4.2, §5.9, §9 37.
**Rejected:** Sigen as a power command through its kW limits - two numbers to read back, for a battery the plan treats as a mode battery.

### D-0661 · Plug-in batteries: the output number scaled by −1, and no charge ever commanded

`anker_solix`, `ecoflow_cloud` and `zendure_ha` bind `BATTERY_POWER_SET` to the output number with its scale negated, so a discharge writes the output and a charge clamps to 0. The profile says `output_only`, and the type sets `command_charge_w = 0`, removing the charge command instead of teaching the gate to expect a clamp. Vendor cadence is the gate floor: Anker 300 s and a 360 s read-back (its cloud updates every 5 minutes), EcoFlow and Zendure 60 s. Affects D4 §5.9, §9 38.
**Rejected:** Zendure's input limit too - a device-specific mode flip that source-only fixtures can't test.

### D-0662 · Dead code and duplication are CI gates: vulture, jscpd, knip

CI's `hygiene` job runs `vulture` (60 % confidence) and `jscpd` (Python and TypeScript, 60 tokens, fails above 1 %); the `frontend` job runs `knip`. HA hooks and registry decorators are ignored by name in `[tool.vulture]`; 76 hand-checked names live in `tools/vulture_whitelist.py`. `CONTRIBUTING.md` says when to run them and how to triage a hit. The first pass removed 27 dead definitions. Duplication stood at 0.93 %, mostly sibling registry modules the design keeps apart. Affects D9 §5.8.
**Rejected:** skylos - no HA awareness either, and a whitelist is a reviewable record. pylint's `symilar` - Python only.

### D-0663 · No `CHANGELOG.md`: a release's notes are GitHub's own

A release is published with GitHub's generated notes, the diff since the last tag, which HACS shows on update. The user pages link the releases page. D14 decision 13 is replaced. Affects D14 §1, §5.9, §8.
**Rejected:** a changelog in the household's words - one more record to keep in step with the commits.

### D-0665 · A load's register anchor belongs to one entity: a rebound energy role re-anchors

`LoadMeterState.register_source` records the entity the anchor came from; a reading from another entity re-anchors as a reset does, so the slot keeps its energy. A state without the field re-anchors once. A water heater's energy role was rebound from a Z-Wave meter at 2 317 kWh to a Riemann helper at 5 911 kWh, the reload kept the old anchor, and one quarter hour took 3 593 kWh; D3 re-anchored only on a drop. Affects D3 §5.12, §9 18c.
**Rejected:** a jump guard like the window meter's - needs the register's own report time, which the state doesn't hold.

### D-0666 · The dashboard's fit is checked on a harness with real states and HA's own theme

Widths and colours are checked on a static page that mounts the built cards in a copy of HA's sections grid (320-500 px columns, 32/8 px gaps, 12 columns per span, 56 px rows), fed recorded states and statistics and HA's resolved theme variables, light and dark, at 320, 390, 768, 1184 and 1664 px, checking nothing overflows a card and no text is clipped. The fixes (D12 §5.18): badges wrap, the price legend and hour gauge fit, footer collisions are gone, History's summary is `rows: auto`, colours are HA's palette; the month card splits energy from the capacity fee and cuts an outlier day. HA's sections view is the only size contract HA publishes. Affects D12 §5.18, §5.1, §9 31.
**Rejected:** checking only on a running house - one merge and restart per try; kept as the final check.

### D-0667 · The results read from both settled bills and the reference's own prices

`_bill_settled` keeps both bills' metric and step on `SiteMonthRec`. The savings sensors publish step and metric with and without PowerPlan, and the counted loads' price paid against their reference price per kWh, over settled energy. The month card says them one line each: savings by source, the step without PowerPlan, the price paid, deviations only when above zero. Under Norgespris timing is worth 0.14 NOK/kWh, so a household reads the step first; both prices follow from `Σ cf_kWh = Σ kWh` (D11 §5.9.1). Affects D11 §5.10, §9 33-34; D8 §5.5, §9 40; D12 §5.19.
**Rejected:** a savings percentage - mixes a stepped fee with a rate.

### D-0668 · The month's deviations are counted in the tick and published as one sensor

`RuntimeState.deviations` counts per local month: seconds and episodes below comfort per load, deadlines met and missed per load, and windows closed over their ceiling, from the tick's own report, demand and closed ceiling. `sensor.<site>_deviations` sums missed deadlines, comfort episodes and windows over, with rows as attributes. A saving bought with a cold floor isn't one, and a deadline had no "missed" signal: the last `required_kwh` before it is the only fact that says so. Affects D7 §5.10, §9 26; D8 §5.5, §9 40.
**Rejected:** counting events in the frontend - the recorder keeps ten days and an edge can be lost. Counting in D11 - these are the tick's facts (INV-68).

### D-0669 · A month's books can be reset by the household

`powerplan.reset_accounting` (site, admin) restarts the ledger as a new store does, `partial` with `since` at the reset, and sets the open period's counterfactual peak days equal to the actual ones, so the reset claims no capacity savings it can't re-examine. D-0665's bad slot sits in a month's books with a large cost and inflated capacity savings, and the ledger keeps no per-slot history to remove just it. Affects D11 §5.11, §9 35-36; D8 §5.7, §9 41.
**Rejected:** repairing the ledger in place - the slot can't be found after settlement.

### D-0670 · A battery takes four commands; one vocabulary runs every battery row

A battery's plan slot is self-use (`None`), hold (`0`), or charge/discharge (`±w`); INV-30 is read for a battery. One `battery` kind runs a `BatteryVocabulary` row per integration, each listing per command the levers to write (option, number, switch, press, action, expiring), a prerequisite, the vendor's optimiser, a cadence and a witness. The seven built profiles become rows, and rows follow for SolarEdge, Fox ESS, Fronius, Marstek, SAJ, Sofar, Sessy, sonnen, E3/DC, Solis, Tesla, Deye and Sunsynk via Solarman, Growatt, Victron, HomeWizard and Sungrow's YAML package. "Pick entities by hand" is built; a battery with its own self-use gets a `self_use` counterfactual. At 0 W three built profiles sent self-use while D5 counted the slot idle, so a battery held for a capacity window could arrive empty. A survey of 44 integrations found six levers and no seventh. Affects HLD §1.2, §6.4, INV-30, §7.8, §9; D4 §4.2, §5.9, §6.6, §9 39-46, §10, §11; D5 §5.8; D6 §5.3; D8 §5.2, §5.9; D11 §3, §5.3.
**Rejected:** see PLAN §7 dec. 44 and each LLD's §11: 0 as the release, one kind per shape, curtailment in v1.0, an idle counterfactual, Deye's programs deferred, Victron by limits only.

### D-0671 · The battery's four commands in code

**Kind.** `core/loads/kinds/battery.py` replaces `battery_mode.py`. It sends `Role.BATTERY_COMMAND`: `self_use`, `hold`, `charge:W`, `discharge:W`, or bare `charge`/`discharge` where the inverter sets the power; `gate.same` compares the word exactly and the watts within tolerance. `Grant.answer` carries what the plan said about the slot. A planned 0 follows the measured surplus and never discharges; a bare-number battery (no self-use of its own) is balanced by the walk in a free slot.
**Profiles.** `BatteryVocabulary` rows over `Lever`s (option, number, switch, press, action), each value an `Expr` (power, signed, reserve, depth, SoC rounded up, the entity's maximum). A row reads the command back from a status sensor where it has one, else from the first command whose checkable levers all hold; `call_in(write, view)` sends only levers not already at value. The seven built profiles become rows, plus `homewizard`. The type materialises `battery_commands`, `battery_power`, `can_hold` and `self_use` from the row.
**Planner.** D5 simulates a free slot as self-use and holds the cheapest free slots before a discharge the drain would starve. A committed charge slot with nothing left to charge is a hold, never `None`.
**Accounting and tests.** D11 gets `BATTERY_SELF_USE` and `SelfUseShadow`; D9 gets `battery_holds_for_peak` in three variants.
Choices the LLD left: self-use levers write the row's constants, and the command's INV-26 prior is the command read back before the first write (so HomeWizard's `predictive` returns as the row's `vendor` lever). The hold's floor is written once on entry, not re-raised as the sun fills the battery. A battery's floor counts as violated only 1 point below the reserve, since an inverter set to the reserve rests on it; otherwise a grid charge flapped 334 writes a day. `SnapshotSchema` 12. Affects D4 §4.2, §5.9, §6.6; D5 §5.8; D6 §5.3; D9 §5.3; D11 §5.3, §5.9.1.
**Rejected:** three kinds each taught a hold - the hold, prerequisite and optimiser written three times, with more shapes coming.

### D-0672 · Mode then power: six rows, and the repair

Rows `solaredge_modbus_multi`, `foxess_modbus`, `fronius_modbus`, `marstek_modbus`, `saj_h2_modbus` and `solax_modbus_sofar`, and `sigen` with its charge and discharge limits as the power. A row claims a device only when its first control is present, which separates two rows on one platform (`solax_modbus` carries SolaX and Sofar). `Expr.PERMILLE` gives SAJ's power as per mille of the rate; `Bind.plain` binds a unitless number. `battery_control_off` is raised when a row with a prerequisite can't read its command for 15 minutes or the load is unhealthy. From the sources: SolarEdge's charge also sets *AC Charge Policy* to Always Allowed, and its *Storage Default Mode* is provisioned to Maximize Self Consumption beside the one-hour timeout so a lapse lands on self-use (INV-64); Sigen charges Grid First and discharges ESS First; Sofar gets no expiring lever and relies on its own minimum SoC; Marstek's prerequisite is enabling its control entities; Fox ESS's and Marstek's power sensors have an undocumented sign and aren't bound. Affects D4 §5.9, §9 42; D8 §5.9, §9 42.
**Rejected:** Sofar's passive timeout now - two more roles and a second press for one row's housekeeping.

### D-0673 · Power through an action or a number: five rows

Rows `marstek_local_api`, `sessy`, `sonnenbatterie`, `e3dc_rscp` and `solis_modbus`, with `Lever.check_only` (read back, never written: how an action's command is read back from a sensor), `Lever.untargeted` (Solis's dispatch schema refuses a target), `Bind.negate` and `Expr.POWER_TEXT`. From the sources: sonnen's power reads positive discharging, so it's negated; `charge_battery` takes a string and needs local-API write access, its prerequisite; `charge_battery(0)` turns the override off, so the hold is manual mode at 0. E3/DC holds with power mode 1 (idle), one action with a sensor to read back, at the cost of the sun not filling it while held. Sessy's setpoint is positive discharging. Marstek's AI mode, Sessy's Dynamic strategy and sonnen's optimizing are `vendor` levers, restored on release (INV-26). Affects D4 §5.9, §9 43.
**Rejected:** holding E3/DC with a discharge limit of 0 - a second action to undo and a binary sensor to read back.

### D-0674 · The SoC floor: eight rows, and one lever over six entities

Rows `tesla_fleet`, `teslemetry`, `tessie` (one data shape), `tesla_custom`, `solarman` (Deye, Sunsynk), core `fronius`, core `growatt_server` and `solis_cloud_control`: inverter-set power, no discharge command, and core Fronius no charge command either. `RoleBinding.also` writes more entities with the same value, stored in the subentry and sent as one chain; `Bind.family` binds a numbered set. `Expr.TARGET` is the charge target, never below the reserve. From the sources: Tesla charges by raising *Backup reserve* to the target with grid charging on (*Autonomous* is its vendor mode, its power negated); Deye's power is the inverter's and its max charging current is left alone (in amps, voltage unknown); core Fronius clamps to 0-100 %, so it can hold but not force; Growatt uses only the token API, since the classic login locks accounts for a day; Tesla's five-minute cadence is an estimate. D9's `battery_holds_for_peak_floor` runs a floor row. Affects D4 §5.9, §9 44; D9 §5.3.
**Rejected:** `tesla_custom`'s own powerwall-mode select - one integration's trick, where the floor is the same lever everywhere.

### D-0675 · Victron: a setpoint to charge, a limit to discharge

`victron_gx` and `victron_mqtt` share one row shape; `victron` is the Modbus integration. Charge sets the grid setpoint to `grid_for(+W)` (measured grid − measured battery + W); discharge sets the setpoint to 0 and the discharge limit to W; hold sets the limit to 0; self-use sets the setpoint to 0 and the limit to its maximum (−1 reads as no limit, handed back). Each command switches Dynamic ESS off where its select is on the same device. A charge reads back as `grid_for`'s inverse, so a moving house is a deviation and the next tick writes a fresh setpoint (INV-22). Discharge by the limit rather than a setpoint gives the same energy and reads back without the meter. The Hub4 device carries only the overrides, so the flow asks for SoC, battery power and grid from other devices. The Modbus integration exposes the volatile override read-only, so it writes the ESS setting (register 2700) at most once a minute. Tolerance 100 W and cadences are estimates (no house here has one). Affects D4 §5.9, §9 45, §11.
**Rejected:** reading the grid from powerplan's site meter - the provider's write sees only the device's view, and ESS regulates to its own meter.

### D-0676 · Entities on no device: one picker, then the match

The device list's last entry, *Not on a device: choose the entities*, opens one multi-entity picker; `DeviceView.from_entities` builds the view, and the usual match step shows per-role pickers pre-bound by the row. A `BatteryVocabulary` with an empty `platform` matches on shape alone at 0.80, its first bind's `options` the evidence. `sungrow_modbus` covers the mkaiser package's template entities, setting *Battery Min Soc* to the reserve on a discharge. A load with no device stores `device_id` null, its unique id is `load:<first bound entity>`, and it gets the fallback device with no `device_missing` repair. The type has no role list before a row matches, so one picker plus the match step asks the same questions without a second role table. Affects D4 §5.9, §9 46; D8 §5.2, §9 43.
**Rejected:** roles first per type, then match - a second role list beside the rows' binds.

### D-0677 · jscpd measures every file; the threshold ratchets to 0.8 %

`.jscpd.json` gets `maxLines` 10 000, `maxSize` 1 MB and `threshold` 0.8. jscpd's defaults skip files over 1 000 lines or 100 kB entirely, from the clones and the denominator: fifteen modules went unmeasured, `runtime.py` and `core/engine.py` among them, and a growing file dropping out moved the ratio with no new clone. With every file measured the tree is at 0.73 %, and the ceiling moves down to 0.8 %. Affects D9 §5.8.
**Rejected:** splitting large modules under 1 000 lines - splits a module to suit a counting artefact.

### D-0678 · The INV pending list is gone

Every safety invariant in HLD §7.5 has a marked test, so `traceability_pending.txt` held only notes on what covered each group. The ratchet D-0004 set up has done its job: the file goes, and `test_inv_traceability` fails on any safety INV without a marked test, as D9 §5.6 states it. A new safety INV comes with its test in the same PR. Affects D9 §5.6.
**Rejected:** keeping the empty list for a future INV - an allowance nobody should use.

### D-0679 · Fri Nettleie's method is asked with ASCII keys

hassfest takes a selector option key only as `[a-z0-9-_]+`, and `TRE_DØGNMAX_MND` fails that. The question offers `fri_nettleie.ANSWERS`' keys (`tre_dognmax_mnd`, `mnd_max`, `fem_vektet_ar`, `ov_trefase`), lower case with ø → o and å → a, and the parser maps the answer back to the file's method. `METHODS` keeps fri-nettleie's own spelling. Affects D13 §5.6.
**Rejected:** renaming `METHODS` - the codes are the source's, and the parser compares with them.

### D-0680 · A plan replaced because it no longer fits is a forced re-cut

`SitePlan.refit` and `PlanReport.refit` name the loads whose kept plan failed `_fits` (D-0628) this cycle. The scenario runner counts a committed slot those loads drop as a re-cut, not a commitment break: the room their betters left changed, which INV-32 does not protect against. Without it the reference benchmark read three breaks for the EV's evening re-cuts. Affects D5 §5.9; D9 §5.11.
**Rejected:** comparing the headroom in the runner - the engine already knows which plans it replaced for the room.

### D-0681 · The canary reads like the flow, and samples a source too long for a night

`CanaryHttp` is `Http` with its own session, date and threads, so the canary reads a body to its end (`read_whole`) and can POST (ElCom), as the flow does. Each operator is fetched with the product the flow pre-selects: its first, asked of the source where the operator lists none (`cdr_energy`). A country's only source listing more than 500 operators is fetched for 25 of them, evenly spread: ElCom's 2 135 municipalities at 1-10 s each don't fit the job's 30 minutes, and with no second tier there is nothing to compare. A 429 is asked again after 5, 20 and 60 s. A document the canary can't read is a finding, never a crash. Affects D13 §5.7.
**Rejected:** fetching every Swiss municipality in parallel - still over 15 minutes at eight at once, and the regulator's server drops connections.

### D-0682 · Denmark: a household is billed `flex`, and Datahub fills what elpris.dk can't price

elpris.dk lists each charge as `flex` (24 hourly prices) and `fix` (no hours; the flat rate of a meter not settled by the hour). The adapter reads the area's charge code, its `flex` records still in force, and Datahub's rows for the code from the charge's `validFrom`. Where elpris.dk has no usable `flex` hours - 14 areas list only `fix`, whose price is one hour of Datahub's table (Zeanet: the night rate), and Elinord's 43300 is two companies' rows merged - Datahub's rows are the tariff. Datahub is asked by code alone and `owned` picks the company: the code's only owner, else the one named as elpris.dk names it, case and punctuation aside, the area-suffixed one first ("Konstant Net A/S - 151"). 34 of 34 areas fetch on 2026-09-26, against 17. Affects D13 §5.9, §5.11.
**Rejected:** reading `fix` as a flat tariff - Zeanet's would bill 0.0719 DKK/kWh at 18:00 where Datahub says 0.2803. Refusing an area whose elpris.dk rows fail - Datahub, the official register, has them.

### D-0683 · Australia's plans come from Energy Made Easy; a retailer without one says so

The CDR register gives 33 of 84 brands their own host as `publicBaseUri`, and every one answered 404 for `…/energy/plans` on 2026-09-26; the AER publishes the same plans at `cdr.energymadeeasy.gov.au/<slug>`. `cdr_energy.EME_SLUGS` maps 26 of them by brand name, each probed that day for a plan carrying the brand's name - Energy Made Easy answers 200 with no plans for any slug, so only a plan confirms one. The other seven list none there and keep their host. A retailer whose source lists no residential electricity plan gets `tariff_no_plans` in the flow, not the "try again later" of `tariff_source_unreachable`; the canary counts it only when every brand of a source lists none. The canary compares two tiers' copies of a company on products of one kind - dwelling, main fuse, region, a 16 A apartment first - and flags it only when no pair agrees; a source that lists by postcode alone (CWaPE, URDB) is asked for a probe postcode. That probe found CompaCWaPE and BruSim answering JSON-LD collections (`hydra:member`) where the adapter reads a plain list, which broke every Belgian postcode in the flow: the adapter now asks for `Accept: application/json`. Affects D13 §5.5, §5.7.
**Rejected:** falling back to Energy Made Easy on a 404 - two requests per brand for a path that fails a third of the list. Deriving the slug from the host - `authncdr.energyaustralia.com.au` is `energyaustralia`, `public.mydata.cdr.originenergy.com.au` is `origin`.

### D-0684 · The canary keeps one dashboard issue

Every nightly run rewrites the body of one issue, "Tariff test dashboard", with the run's report and a link to it, found or not, and creates it only when no issue has that title; a closed one is edited, not reopened. A run whose canary crashed before it reported still rewrites it, and fails. The canary reports an adapter that raises something other than `SourceError` as a finding (`crashed: …`) and goes on. Affects D9 §5.15, D13 §5.7.
**Rejected:** an issue per day (D-0559's) - 123 findings a night repeat until someone fixes them; the dashboard shows what is broken now, and the history is the run log.

### D-0685 · The ladder projects from the measured total, never a plan or a forecast

`Budget.projected_kwh = used + P_smooth × t_rem` at every baseline confidence; `budget()` loses `controlled_planned_kwh`, `tick()` stops summing plans and `Plan.kwh_between`, its only caller gone, is removed. The baseline keeps its reserve half of D-0319: σ from D10's residual when confident, never under the floor. D-0319 had switched the projection to `used + Σ plan envelopes + ∫ baseline` when the baseline was confident, against INV-38, INV-62 and D6 §5.4's own table, and four consumers - the ladder, `cap_for_projection`, the group's scarcity test, the live warning - still read it as the measured number. On the reference house it counted a banked floor's cap as a draw, the room D-0629 had already handed the EV for it a second time, and a charging plan for a car that wasn't plugged in: fifteen escalations in two nights, stage 3 seven hours in a row with the house at 17–37 % of the ceiling. Every plan-driven grant is capped at the budget (D6 §5.3), the argument D-0627 made for the warning. `sensor.<site>_window_projected` keeps the ladder's number and gains `expected_kwh`, D7 §5.4's current-window expected. Affects HLD §6.6; D6 §1, §2, §3, §4, §5.4, §9 3, 30, §10, §11; D7 §5.1, §5.4, §9 27; D8 §5.5, §9 44; D9 §5.3.
**Rejected:** prorating the planned draw in `kwh_between` and skipping absent loads - the ladder would still read a forecast, and the reference seed's +1.6 kW at 21:00 (D-0687) would shed for it. Projecting what this tick's grants will draw - circular, since the stage feeds the walk.

### D-0686 · An idle on/off thermostat reserves its plan's draw, not a margin

D6 §5.2: an idle on/off thermostat (a `mode` floor, a resistive tank) reserves `_planned_draw_w` for the slot - the standing loss D5 reserves for it (D-0629) - and 0 without a plan; granted or on, it reserves its nameplate as before (D-0169). D-0168's measured-plus-500 W margin is for a modulating thermostatic load only. `LoadView.thermostatic` is true for every `setpoint` and `mode` kind, so on the reference house five idle floors and the tank each held 500 W: Σ reserved 4 424 W against `P_allow` 4 964 W at 4.7 kWh, the entrance floor refused at every hour's start and the EV left nothing. A relay that closes on its own is on the next tick (≤ 10 s) at its nameplate, ≈ 3 Wh of surprise. Affects HLD §6.6; D6 §5.2, §9 31, §11; D-0168.
**Rejected:** a margin per thermostat - they don't start together, and at 4.7 kWh the margins were 74 % of the allowance. One site margin for the largest thermostat able to start - 1 920 W on the reference snapshot, still refusing the entrance, and it needs a per-kind "could start" test.

### D-0687 · One reader places every register statistics row

`providers/meters/recorder.py::async_register_rows` is the one reader of the import register's statistics for D10 and D8 (D2's period seed keeps `async_register_history`, the hourly table alone), the 5-minute table within `RECENT_DAYS` (each row at `S + 5 min − min(c, 5 min)`) as well as the hourly one (D-0352's `S + 1 h − min(c, 1 h)`). D10's seed and D8's fixed-price saving read through it; `recorder_baseline._statistic_rows` keeps only the loads' `mean` rows (D-0483) and `async_site_register_kwh` goes. D10's own reader placed every `sum` at S, where HA's `sum` is the register after the last report inside the period (`sensor/recorder.py`), so on a register reporting every 10 s the meter ran a period early against the loads: the reference baseline held 2 990 W at 21:00 against 1 376 W measured, with two negative bins; re-seeded offline with the core's own code, S-placement gives 2 149 W and six negative bins, correct placement 1 374 W and none. The seed logs and stores `lag_h` - 0 on the reference house once rows are placed right - and `forecasts.seed_version` 3 re-seeds once. D-0352 rejected the 5-minute table for want of a reported case; D10's seed is that case. Affects HLD §6.3; D3 §5.11, §9 22; D10 §5.2, §9 20; D8 §5.16.
**Rejected:** placing the `sum` at the row's end inside `_statistic_rows` - wrong for a latched register, and two readers of one register already diverged once. Letting the 28-day half-life wash the error out - every new install seeds it again.

### D-0688 · A plan that doesn't cover the next hour is replaced; outside a plan is `None`

D5 §5.9 adopts the new plan when `old.slots[-1].end < now + 1 h`, whatever `h` says (INV-32), and `Plan.cap_w` answers `None` for an instant outside every slot (INV-30), the load's reason naming the plan that ran out. D-0253 replaces a spent plan only when the new one has an active slot, which `best_save` never has, and on a flat curve both cost 0: the reference house kept three floors' plans past their last slot for 20 hours and read the instant after as "stand still", the TV room *planned idle* 0.4 K under target. Affects HLD INV-30, INV-32; D5 §4, §5.9, §9 30, §11.
**Rejected:** only the `cap_w` answer - the status and the calendar would keep publishing a plan from three days ago. `0` outside a plan - for a relay or setpoint load it holds the load off until a floor breaks. A TTL - coverage is one, in the plan's own time.

### D-0689 · Three read-back deviations in a row: `not_following`

A run of three read-back deviations on one role makes the load `not_following` on `sensor.<load>_health`, a state beside `ok`, `transient` and `unhealthy` that isn't a failure: the load stays in allocation and its decisions stay against the read-back (INV-22). `GateState.deviations` counts the run and resets on a match, the sensor publishes `deviations`, `last_deviation_at` and the role (the attribute D8 §5.5 already listed), and `device_unhealthy` carries it under `not_following:<load>`. The counter existed and nothing read it: the reference house's heat pump 1 took 2 of 11 setpoint writes over five hours with its health at `ok`. D4 §8's "re-issued next tick" becomes "when the gate next allows" - 900 s for a heat pump. Affects HLD INV-22; D4 §5.10, §8, §9 47, §11; D8 §5.5, §2 notifications, §9 45.
**Rejected:** counting deviations as failures - `unhealthy` takes the load out of allocation. The attribute alone - nobody opens it.

### D-0690 · A step the period has passed isn't defended

D2 §5.4: while a chosen target is below the metric a period whose metric can't fall has already reached (`mean_top_n` or `max` over a month; not `rolling_months`), the ceiling defends `auto`'s answer, the reached step, with reason `unreachable_target` and advice `target_unreachable` dated the period's end; the select keeps the choice, which binds from the next period's first window. `feasible(T)` is 0 there already (§5.6) and the step's fee can't change until the metric passes its bound: the reference house held 4.7 kWh an hour for September's last days with the month at 8.97 kW, for 0 NOK. Affects HLD INV-10; D2 §5.4, §5.11, §9 43, §11; D8 §5.5.
**Rejected:** holding the chosen step - buys 0, costs EV room and comfort. Advice alone - the house still sheds for nothing. Relaxing to the full slack instead of the reached step - inside a `StepTable` step the metric's rise is free, and `auto` already has the rule and its tests.

### D-0691 · A mode floor's reversal waits out its dwell

`ModeCfg` takes `min_on_s`/`min_off_s`, floor heating passes its answers (900 s each by default), and D4 §5.10's row 7 gates the comfort ↔ shed reversal, `urgent` and `blunt` excepted as for every kind. `ModeKind.dwell_s()` returned `(0, 0)` though D4 §6.1 asks the household for both: the reference bathrooms went heat → eco → heat in 10 min 5 s and 10 min 6 s. Affects D4 §5.5, §5.10, §6.1, §9 48, §11.
**Rejected:** hiding the fields for the mode kind - for a floor thermostat the eco flip is the relay decision. Raising the mode's command interval - it limits writes both ways; the dwell is the reversal clock.

### D-0692 · The fixed-price saving's name, and a partial month says so

`SiteFixedPriceSavingsSensor` sets `_attr_translation_key = "site_fixed_price_savings"` after `PowerplanEntity.__init__`, which set the bare key and so matched no translation: HA named it by device class, `sensor.<site>_monetary_balance`. A registry migration renames an entity id still carrying the fallback, once, and a surface test reads every entity's effective key off the instance. `sensor.<site>_cost` carries `partial` and `energy_since`, the month card says "Siden {date} …" (D12 R5), and a load's savings compare `settled_cost` with `counterfactual_cost` - the live cost includes slots the counterfactual doesn't cover yet (bathroom 1: 1.49 against 0.74 NOK). Affects D8 §5.5, §5.16, §9 46, 47; D12 §5.19, §9 33.
**Rejected:** prorating the capacity fee in a partial month - the fee is billed for the whole month (D11 §2), and a prorated number is one no bill shows.

### D-0693 · An answered role binds when its entity is ready; the startup release stays

A role `_bind_answered_roles` (D-0485) couldn't bind because its entity had no unit yet gets a one-shot state listener that binds it when the unit arrives, without a reload; the load's next tick reads it, and one still unbound after 10 min raises `re-bind <role>`. The reference house's 18:12 start ran 2 h 33 min with no EV SoC and no heat-pump outdoor temperature. The owner kept INV-48 as written (26 Sep 2026): netting the startup release against the first tick would leave the unload release (INV-26), so a reload still writes and unwrites, and the change isn't worth a new path at startup, where F-1 came from. Affects D4 §5.9, §9 49; D7 §5.5, §9 28.
**Rejected:** netting the startup release (INV-48 amended) - see above. Netting startup and reload both - an unload not followed by a setup would leave sheds in place, and INV-26 would stop being true.

### D-0694 · One PowerPlan mark on every chart, explained by its tooltip

The owner asked that the charts show, discreetly, where PowerPlan did something. One mark - a 7 px primary dot ringed in the card's colour, a 24 px hit area - sits where it acted: a run it placed or moved, a peak it kept down. A span it held back keeps the lanes' existing hatch. The tooltip's first line says what. Affects D12 §5.20, HLD §6.12.
**Rejected:** a glyph per kind of action - three symbols to learn on a phone, where one and a sentence do.

### D-0695 · The ledger keeps the appliances' settled energy by local hour of day

The day profile (D12 §5.20 V6) needs, per month, the energy with PowerPlan and without it by hour of day. Both already exist per slot at settlement and were summed and dropped; `SiteMonthRec` now keeps 24 + 24 floats and the booked dates, and the savings sensor publishes this month's and last month's, recorder-excluded. The rest of the house isn't in it: the ledger books loads. `Accounting` keeps the zone of the last closed slot so `_settle` can place a slot by local hour. Affects D11 §4, §5.12; D8 §5.5.
**Rejected:** a statistic per hour of day - 48 long-term statistics per site for one chart.

### D-0696 · Every card is tested in Chromium at every sections-view width

D12 §9 31's harness existed only outside the repository. It is now Vitest's browser mode with Playwright's Chromium in `frontend/test/browser/`, run by CI's `frontend` job, over every card at 320, 390, 768, 1024, 1184 and 1664 px in both themes with geometric assertions. 1024 is added for a 1280 px laptop less HA's sidebar, where the sections view has two columns. The harness found two faults in the cards already shipped: the timeline's legend toggles were 16 px high, and its markers were drawn inside ECharts' own flush, which logs an error; both are fixed. Writing it also found that History's peaks card took the month from the browser's zone, so a browser in UTC ranked the last hours of August for an Oslo house; the month is now taken at noon of the period's first day. Affects D9 §5.16, §9 16; D12 §5.20, §9 42.
**Rejected:** screenshot comparison - differs between the box and CI on fonts alone.

### D-0697 · The level chart reads the device's own level source, and today's comfort lines

`plan_status.current` is volatile (a change alone doesn't write a state), so its history can stand still for hours. The level chart reads HA's history of the entity and attribute the type's level role is bound to (`site_layout` via `entity_of` / `attribute_of`: `temp_floor` for a floor with a floor sensor, else `temp`; `soc` for a battery or a car), and draws the comfort and minimum at today's values. Affects D12 §4, §5.20 V7.
**Rejected:** `plan_status`'s own history with attributes - about 0,4 MB a day for one floor on the house, on every open.

### D-0698 · "Held back" is an hour whose control level reached 1

The owner asked for this hour and History to be improved, in the same spirit as §5.20. The one fact every hour chart can carry about PowerPlan is whether its ladder held loads back that hour, and `sensor.<site>_stage` already has long-term statistics: its hourly `max` of 1 or more is that fact, read through HA's own `recorder/statistics_during_period`. The mark goes on the hour gauge's new 12-hour strip, History's usage chart and the carpet. Affects D12 §5.21.
**Rejected:** the loads' `paused_peak` history - one request per appliance for what one statistic says.

### D-0699 · The summary compares with the same time of the period before

A month in progress against the whole of last month reads as a saving every 1st. The previous period is cut to the time elapsed in this one: the calendar month before for a month, the same length just before for anything else. The figure is an arrow and a percent in the secondary text colour. Affects D12 §5.21 H4.
**Rejected:** HA's own energy compare - it lives in the Energy dashboard's collection, which only the Energy dashboard's cards read.

### D-0700 · History's cost table spans two columns beside the events

With the day profile and the energy ring (§5.20), the full-width table left the events log alone on the last row of a wide screen. At span 2 the table keeps its "Flyttet" column from 756 px. Affects D12 §5.1, §5.21 H5.
**Rejected:** dropping the events log - it is the only place History says what happened.

### D-0701 · Australia's plans come from the register's `productBaseUri`

The canary of 27 September 2026 found seven brands answering 404 at their register host (Cooperative Power, ENGIE large business, Indigo Power, Next Business Energy, Pacific Blue Retail, RAA Energy, Snowy Energy). The CDR register at `x-v: 2` gives each energy brand a `productBaseUri` - the AER's `cdr.energymadeeasy.gov.au/<slug>` for 80 of 84 brands that day - which is the host of its product reference data. `cdr_energy` reads that field and drops `EME_SLUGS`. The four brands without one (Indigo Power, Snowy Energy, 1st Energy (EL Retail Energy), ENGIE large business) each share an ABN with a brand that has one - Next Business Energy, Red Energy, Arcline/RAA Energy, ENGIE - and take that host, their own plans picked out by name (D-0702). Cooperative Power's host is its own and answers 404: a plan list's 404 is a brand with no plans, `tariff_no_plans` in the flow, and the canary flags a source only when every brand lists none. Supersedes D-0683's slug table. Affects D13 §5.11, §19 17.
**Rejected:** keeping the table and adding the seven - it went stale in a day.

### D-0702 · A plan list is read whole, and a shared host keeps the chosen brand's plans

AGL, Origin, ENGIE and Red Energy each list 925-1 000 current plans; the one page of 1 000 cut three of them short without a sign. `products` follows `links.next`, 20 pages at most. Next Business Energy's host also serves Indigo Power's plans, and RAA Energy's and Arcline's host serves others' only: a brand's plans are those whose `brandName` is the brand's (case, spaces and punctuation aside), else all of them where every plan carries one name (Amber Electric, CovaU, Sumo), else none. A tariff period whose rate block is `demandCharges` has no energy rate: its energy is 0, its demand charges the price (Origin, 27 Sep). Affects D13 §5.11.
**Rejected:** matching brands by the plan's `brand` slug - it differs from the host's slug (`indigo` under `next-business`) and nothing maps a register brand to it.

### D-0703 · elpris.dk's table priced in hour 0 alone is a flat tariff

Datahub publishes a flat tariff as `Price1` with `Price2`-`Price24` empty; elpris.dk writes the same as hour 0 priced and 0 in the other 23. `elpris_dk` read the zeros: Forsyning Elnet, GEV Net and Hammel Elforsyning were billed their grid energy charge from 00:00 to 01:00 and nothing the rest of the day. A table with hour 0 above 0 and every other hour 0 is now the hour-0 price all day, in the adapter and in the canary. Affects D13 §5.11, §19 18.
**Rejected:** reading Datahub's row for these areas - the table is right once read, and the rule is one line.

### D-0704 · A Swiss municipality merged away isn't offered

ElCom lists Auboranges and Ecublens (FR) after they joined Rue on 1 January 2026, with no tariff for 2026. The list without a postcode keeps the municipalities LINDAS holds an H4 tariff for this year (one SPARQL query, 2 123 of 2 135 on 27 Sep); ElCom's GraphQL times out on 50 in one filter. Affects D13 §5.10, §19 19.
**Rejected:** a merger table - stale every January; the BFS merger list - one more source for what LINDAS already says.

### D-0705 · The canary retries a dropped connection and remembers what it was told

Ei's workbook failed at 03:59 with a dropped connection and fetched at 10:00; a connection error, or a 502/503/504 (ElCom answered 503 during a run on the 27th), is now asked again twice (5 and 30 s) before it is a finding. Eltariff and Ei disagree on E.ON Stockholm's apartment rate (0,6468 against 0,5376) and on Kraftringen's and Skånska Energi's (0,16 against 0,1673): Ei's figure for E.ON is Eltariff's house rate, and Eltariff, the operator's own API, is the copy used. `tools/tariff_canary_known.json` acknowledges a finding by its text, dates aside and figures kept, with a reason and a date; it is left out while unchanged and for 180 days. Affects D13 §5.7, §19 20.
**Rejected:** dropping Ei's check for these companies - a blind spot for good.

### D-0706 · The canary runs each live copy through the flow's own path

Fetching a copy only proved the payload parses: a copy that stores badly, has no version today or prices nonsense passed the canary and broke a household's setup; Denmark's hour-0 tables (D-0703) parsed fine and billed one hour a day. For every copy it fetches, the canary now answers the questions with their defaults and fetches again, builds the stored copy as `_apply_fetched` does (spec, dump, `from_raw`, `version_at`, `summarize`), prices every hour of a Monday and a Sunday, and flags an hour below 0 or above its currency's bound, and a day whose grid energy is priced in four hours or fewer with the rest at 0. A source listing products on demand is fetched for its first, middle and last product. No request more: the documents are the ones the fetch cached. Affects D13 §5.7, §19 21.
**Rejected:** leaving it to the PR suite - its fixtures are frozen, and last night's bugs were all payloads that parsed. Bounds in the integration - a household's real tariff must never be refused for being unusual.

### D-0707 · An area elpris.dk lists no tariff for is billed its owner's "Nettarif C"; a fetch says why it failed

On 4 October 2026 elpris.dk listed Tarm Elværk Net (384, since 1 October) and FLOW Elnet (533) with their subscription and no tariff record, `flex` or `fix`: no charge code, so no Datahub query, and the flow refused both areas ("publishes no hourly tariff"). Datahub had both: Tarm's TEV-NT-01T from 1 October, FLOW's FE1 NT-01 to 1 April 2027. For such an area the adapter asks Datahub for every company's `D03` with `Note` "Nettarif C" from 1 January of last year (211 rows of 31 companies, 166 KB), `owned` picks the area's owner, and the code is that of the newest record not ended on the fetch day - Tarm's TEV-NT-01, 0 in every hour, ends the day TEV-NT-01T begins. A company whose household tariff has another note ("Nettarif C time": 5 companies) is still refused, as before. Ei's workbook failed on 4 of 8 canary nights as `0, message=''`, which is how aiohttp words a redirect loop (`TooManyRedirects`) and an answer its parser can't read alike; from Norway it fetched in 2-3 s six times in a row the same day. `Http` now says which - the redirect's count and last `Location`, or the parser's own error - and a timeout as "no answer in 20 s" (26 September's finding ended in an empty message). Affects D13 §5.7, §5.9, §19 22-23.
**Rejected:** every code of the owner's "Nettarif C" rows, by date - 10 of the 31 companies run two C codes at once (Ikast's IEV-NT-01 and -05, N1 344's two). Asking Datahub by owner - it spells owners its own way (D-0682). Acknowledging Ei's finding - it may be ours until a failure names its cause.

### D-0708 · The root README lists the plans and the devices from their registries

The owner asked for the store page to list the plans and the devices PowerPlan supports out of the box. D14 §5.8 kept the README free of anything a generated table owns, so it never goes stale; a hand-typed list of 10 plans and 42 device profiles would. `tools/docs.py` now treats the root README as a page and writes two blocks into it: `readme_plans` (plan, the appliances it is the default for, the others it is offered for) and `readme_devices` (each appliance and the profiles that steer it, the generic ones in the household's words last). Neither cell carries a link, since `_cell` unwraps them; the prose above each table links to its docs page. Affects D14 §5.6, §5.8.
**Rejected:** brand names for the profiles - the registry has none, and a hand-kept name table is the staleness §5.8 avoids. Reusing the `types`, `strategies` and `profiles` tables - their key columns read as noise on a store page, and `profiles` lists 42 rows.

### D-0709 · A deadline is armed only while the load asks for it

`_count_deviations` arms a deadline on a tick when the demand wants energy or its requirement is met (`required_kwh ≤ 0.1`); a demand that stops wanting with its requirement unmet has withdrawn it, and a withdrawn deadline isn't judged (D7 §5.10). The EV kept its departure and its requirement while no car was connected, so five of its six September–October "misses" at the reference house were nights it wasn't plugged in, and the sixth a session the car ended at 98 %. The tank's `wants` is `level < target − 1 K`, so a tank inside its band arms as met and the tank's four real misses stay misses.
**Rejected:** dropping the EV's deadline from its demand while no car is connected - the plan for an absent car still needs it, and the dashboard shows it; judging by `urgency` - a `none` urgency also means "at target", which is a deadline met.

### D-0710 · A block honours `prefer_late`, and the tank derives it

`_fill_blocks` ties equal blocks to the latest stop and an extension's equal neighbours to the later slot when `prefer_late` is set; before, the parameter reached `_fill_priced` only, so the tank (`min_block_min` 30) always heated at the night's first slot. The water heater derives `prefer_late: true`: its block ends at the deadline, so it is at its target when wanted, loses less heat, and no longer starts with the car's earliest-first fill. A tank derived before keeps its stored parameters (INV-66) until **Change setup** is saved on it; the parameter has no field of its own in the flows.
**Rejected:** a looser deadline band for the tank - the misses were real, the plan coasted six hours; a top-up rule near the deadline - a 30 min block can't fit the last 15 minutes, which is how the four misses happened.

### D-0711 · A device that stops answering is retried, and a repair after 30 min

The gate already retried without limit, paced by the command interval; the surface was the defect. `_unhealthy_notifications` sent a notification on every edge, and the recovery cleared the key, so the 6 h interval never applied, and the category was urgent. Now the engine keeps `device_since:<load>` in the `events` edges while `sensor.<load>_health` reads `unhealthy` or `not_following`; at 30 min unbroken it raises `device_unhealthy_<load>` or `device_not_following_<load>` (a `RepairIssue`, not persistent; two rows, since a placeholder can't be translated) and sends one `device_unhealthy` notification, and the first tick at anything else clears both. `device_unhealthy` leaves `URGENT_CATEGORIES`: quiet hours hold it. The bus event keeps every edge. Thirty minutes is two heat-pump intervals (900 s): one dropped write or a BLE reconnect never raises it. Owner, 4 Oct 2026: "keep retrying til they respond, with a repair in hass".
**Rejected:** a hold in `NotificationPolicy` - the repair and the notification would run on two clocks; switching the category off at the house - a real failure would go unseen.

### D-0712 · No seam cap: every cap at a window's end moves energy into the next

The reference house went to stage 2 or 3 for under a minute at three hh:00 seams, the charger cut from 32 A to 6 A and ramped back, because `P_allow = E_budget / t_rem` lets a window with budget left run a charger to its cap in its last minutes and the 120 s EMA carries that power over the whole next window. D6 §10 named a cap for its last minutes. Three were built and run through the scenario catalogue in the last `4 × projection_tau_s` (480 s): the whole allowance capped where the next window opens in stage 0, `(thresholds[0] × C_next − R_next) / window_h`, cost the car enough that `night_ev_tank_banked_floors_5kw` left at 79.93 % against its 80 %; capped at the stage-2 line, `thresholds[1]`, it shed the tank at hh:52, the tank's 10 min dwell moved 0.3 kWh into the next window and a scripted household burst took `legionella_expensive_week`'s window to 6.12 kWh against 6.0 (5.86 without); the walk's residual for modulating loads only, 6.07 kWh. Every cap at a window's end moves energy into the next window, and a window with a household burst in it then has less room. The seam costs current churn and a sub-minute stage blip, not money or comfort, so the item stays deferred (D6 §10).
**Rejected:** shipping any of the three - a window over its ceiling is the one thing the capacity axis promises not to do; the plan fraction at 0.85 - the sprint isn't the plan's, and at 4.7 kWh it costs the car 0.47 kWh every hour of the night.

### D-0713 · The live warning waits while our own cut settles

A settling load counts at its commanded power in the meter's split (INV-18), so in the seconds after a cut the uncontrolled term holds our own draw: at 1 Oct 23:00:24 UTC the house named 8.44 kWh "uncontrolled" with the EV at 5.4 kW and the tank at 2.9 kW. `_live_warning` returns nothing while any `ControlledView` is `settling` with `commanded_w` under `measured_w` (D7 §5.4).
**Rejected:** counting settling loads at their measured power everywhere - INV-18's square wave would come back into σ; a second-tick confirmation for every live warning - it delays a real oven by a tick for a case we can name.

### D-0714 · `plan_adopted` fires on a change the household can see

Plans are adopted and stored as D5 §5.9 says; the event fires when the adopted plan differs from the last one announced for the load (edge `plan:<load>`) in `mode`, `covered`, start - `now` for a running plan - or `planned_kwh` by more than max(0.5 kWh, 25 %). At the reference house 235 of 2 213 adoptions in eight days were such changes; the rest were a floor's temperature in its digest and a charging car's requirement.
**Rejected:** fewer adoptions - the plan has to follow its inputs; a time-based throttle - it would delay the one change that matters by as much as it drops the ones that don't.

### D-0715 · `extra_bindings` skips the roles a subentry binds

`_bind_answered_roles` called `extra_bindings` for every answered role and filtered afterwards, so a start whose bound SoC sensor hadn't reported a unit yet logged "declares unit None … leaving the role unbound" for a role that stayed bound. `extra_bindings` takes `skip`, the subentry's bound roles, and checks only the rest.
**Rejected:** lowering the log level - the same warning is right for a role that is really unbound (D-0693).

### D-0716 · No `level_changed` on a period's first tick

The edges `level_actual` and `level_projected` carry the period they were seen in; the first level of a new period seeds them without an event. Every month at the reference house began with "5–10 kW → 0–2 kW, metric 0". `period_closed` announces the close.
**Rejected:** suppressing a change to a lower level - a real fall inside a rolling period is news.

### D-0717 · D11 bills a levelled book, and the advice names the step below

Beside the actual and the counterfactual bill, D11 bills the period's days with the steered loads' energy water-filled over each day's windows (D11 §5.13): `window_steered[key]` accrues each settled slot's load energy beside `slot_deltas`, and the levelled `DayRec`s go through the same `tariff.bill`. `SiteMonthRec` gains `levelled_metric_kw`, `levelled_level`, `levelled_capacity_fee`; `sensor.<site>_savings` publishes the first two; a closed month whose levelled fee is under the actual one sets `AccountingStatus.step_below`, and the advice sensor carries `step_below` in the month that follows. The key is in D2's `ADVICE_KEYS` so the enum and the translations carry it, though D2 doesn't compute it.
**Rejected:** a third book in D2's `PeakHistory` - a stored schema change for a figure only D11 reads; an `auto` that aims below the reached step - the book is an upper bound, and D2 §11 keeps that gamble the household's.

### D-0718 · The walk gives a modulating load back its own cut while the device hasn't followed

The live house, 4–12 Oct 2026: at most loaded hours' start the charger went 28 → 19 → 12 → 6 A within ten seconds and climbed back at 4 A a minute (`sensor.garasje_billader_planstatus`: "trim to 19", "trim to 12", "trim to 6", then "inside the settle window" at a 6 440 W grant twenty seconds later). The first cut was the walk's honest answer at the hour's start. The others came from INV-18: the settling charger counts at its commanded watts while the meter still carries its old draw, so `uncontrolled_w` grows by `measured − commanded`, the residual shrinks by it, and the walk cut again. `_Walk._own_cut_in_flight` adds exactly that back to the load's own room, while it settles and only while its measured draw is above the commanded one; never on a blunt stage. Its plan, the surplus it follows and the hard limits still bind through `want`, and a stop stays a stop. INV-18 itself is unchanged: other loads still see the conservative figure. The seam stays deferred (D-0712): the first cut at an hour's start is still there, and this moves no energy between windows. `tests/core/allocation/test_32_settling_hold.py` (D6 §9 32).
**Rejected:** holding a settling load at its commanded watts - the first build; it also held a load whose device had already followed against a legitimate budget cut, and an authorised stop, and `pv_no_battery_ev_waits` charged 0.21 kWh at night; counting a load at its measured draw until the device can have answered - rewrites INV-18 and needs a per-kind response time nobody has measured; freezing `uncontrolled_w` while anything settles - during a ramp the charger settles 60 s out of every 60 s; slowing the way down - a deficit is a deficit (D4 §5.3).

### D-0719 · The tick has an outdoor temperature: the bound sensor, else the forecast hour

`Inputs.outdoor_c` was declared (D7 §3 amended) and read by the zones, every `LoadCtx` and the slot close, but nothing set it, and `weather_entity.py` read `native_temperature` from `weather.get_forecasts`, which the action pops and answers as `temperature` (`WeatherEntity._convert_forecast`). D10 therefore never had a point, the baseline's β stayed 0, and both of the house's zones ranked their heat pumps at the curve's −15 °C anchor (COP 1.8 < `min_cop` 2.0, `cop_below_floor`) at 6 °C. The source now reads `temperature` and converts from the unit system's unit to °C; the runtime hands in the first bound `outdoor_temp` by load id (`_bound_outdoor_c`), and the engine's `_outdoor_c` falls back to the forecast's hour - D10 §5.4's own order ("a physical outdoor sensor overrides the forecast's first point").
**Rejected:** a site-level outdoor-sensor field in the flow - the heat pump already binds one and D10 already auto-detects the weather entity; a per-source outdoor reading in each `ZoneSource` - one house, one outdoor temperature, and the pump's own COP keeps using its own sensor (`heat_pump.outdoor_c`).

### D-0720 · `deadline_at_risk` fires only for a load that asks for its energy

D-0709 kept an absent car's plan and departure and stopped judging that deadline; the event still read the plan alone. A plan for a car that isn't plugged in can't run, falls behind its own requirement and turns uncovered before every departure: four of the house's five `deadline_at_risk` events, 7–11 Oct, were nights with the charger `disconnected`. `Engine.plan` now keeps `uncovered` to loads whose demand wants, so the edge stays `0` while the car is away and fires on plugging in if the plan is still short. `tests/core/engine/test_deadline_at_risk.py` (D7 §9 33).
**Rejected:** dropping the absent car's plan - D-0709's own rejection; marking such a plan `covered` - it would lie on the dashboard about a car that needs 7.7 kWh.

### D-0721 · The ladder leaves a stage 2 % under its threshold

A house running at 85 % of its ceiling flipped 0 ↔ 1 twenty times a night (6 and 12 Oct): the clean-tick test reads `P_total < P_allow − 300 W`, which at 85 % always holds, so the projection decided both ways at the same threshold. `LadderCfg.de_escalate_band` (0.02) lowers the thresholds for the way down only; escalation is unchanged and the two clean ticks still apply. `tests/core/allocation/test_33_de_escalation_band.py` (D6 §9 33).
**Rejected:** a longer projection τ - it slows the way up, which is the half that defends the ceiling; a wall-clock hold - the 120 s hold is what turned 20 s breaches into ten-minute outages (D6 §5.4); 3 % - test 9's 82.5 % would no longer leave, and the house's flips sat between 84 and 85 %.

### D-0722 · A running plan delivering its energy isn't announced

`_announced` (D-0714) compared each adopted plan's energy with the last announced; a charge or tank block in progress has less left every quarter, so each remainder past 25 % was announced (EV 117, tank 77 events in eight days). A plan whose start reads `now` before and after, with the same mode and coverage and less energy left, now updates the stored edge without an event, so a later rise is measured from what was really left.
**Rejected:** raising the 25 % share - it would hide a requirement that really changed; announcing only a plan's first adoption - a moved start or lost coverage is exactly what the household needs to see.

### D-0723 · No production reading and no export: no surplus, on either side

The reference house has no panels and its export register hasn't moved in 22 months, yet every heating appliance read a loss in October: inngang −0.66 NOK at a reference price of 0.811 NOK/kWh, when an even spread of a Norgespris day is 0.831. Without a production sensor the counterfactual's surplus was `max(0, export − import + Σ loads)`, which with nothing exported is the loads' sensors less the grid meter; at 8 kW a 2 % mismatch is 0.16 kWh a slot, and it showed in 6 of 40 slots of 12 Oct. Each shadow took up to that much at the sun price - 0 NOK, the site has no export curve - while the real load paid the import price, and the pool was offered to all nine loads at once. Recomputed from the power sensors and the price curve, inngang's week is +0.01 NOK and heat pump 2's +0.36. Now a slot with no production reading and no export has no surplus: `_counterfactual_surplus` and `_attributed`'s pool are 0. `tests/core/accounting/test_reference.py::test_24d` (D11 §9 24).
**Rejected:** a noise floor on `Σ loads − import` - the right floor depends on every sensor's error; a site flag "has panels" from the flow - a question for every household that the export register already answers slot by slot; sharing the pool between the shadows - the stated §5.3 approximation, and it only shrinks a phantom that shouldn't be there.

### D-0724 · A thermal store's price plan must earn 4 % by its timing, or it is left to its thermostat

The reference house, October 2026, Norgespris: the six floors are `mode` devices, whose comfort option is their own setpoint, so `heat_capacitor`'s bank drew nothing extra and its one act was ≈ 45 min of eco before 22:00 - ≈ 0.07 NOK a day a floor, then a recovery to 24.6 °C. Heat pump 2's plan was a 0.5 K dip. The heating loads used 33–39 % of their energy at night, where 8 of 24 h is 33 %. The owner: "if powerplan can't achieve savings it shouldn't do anything". `plan_all` now judges each price plan of a `paces_by_price` strategy (`heat_capacitor`, `best_save`) for a slab or room store against D11's own `day` yardstick, ex ante: its realisable draw per slot (`hold_kwh`, plus `kwh` unless the device is `mode`) priced at the slots' time-weighted mean against where the plan puts it. Under `SiteContext.worth_share` (0.04 to enter hands-off, 0.06 to leave it) the load gets `PlanMode.NONE` with the share in its reason and its slots kept free, each with what holding the comfort target costs: the device holds its comfort, the loads below still plan around its draw (a slotless plan would have handed the EV the floors' night), and capacity, comfort floors and hard limits still bind it in the allocator. Without any priced energy each hour the plan lets the store draw weighs the same and each it stands still weighs nothing. A tariff with a peak window in the horizon is not judged. On the house's curve a `mode` floor reads 2.1 %, `best_save` 0.3 %; a setpoint store banking the night keeps its plan, and on a volatile NO3 day every plan does. `tests/core/strategies/test_26_worth_it.py` (D5 §9 26).
**Rejected:** an absolute NOK threshold per load and day - it means something else in EUR, and a big floor and a towel rail would be held to the same figure; judging the EV and the tank too - their hands-off is charging at plug-in and reheating at the day price, and both plans pay (+5.49 and +3.81 NOK in October before D-0723); crediting a coast's lower losses - the recovery after it is not modelled either, and the headline will never book them; making a `mode` floor bank by writing its setpoint above comfort - that is a `setpoint` load, and comfort is the household's (INV-27).

### D-0725 · Role tokens are the entity's own name, not the device-prefixed friendly name

Issue #11: an Easee renamed "EV Charger" gave `sensor.*_dynamic_circuit_limit` the friendly name "EV Charger Dynamic circuit limit", so `{dynamic, charger, limit}` matched it beside `*_dynamic_charger_limit`, the tie bound neither, and the flow asked for a `number` the cloud integration doesn't have. Any device name holding a role word does the same on any profile. `EntityView.own_name` now carries the registry's `translation_key` and `original_name`, and `tokens()` reads only those when either is set; a dump, an entity the registry doesn't know and a device's unnamed main entity keep the object id and friendly name. The entity's registry `name` (the household's own rename) is left out for the same reason the device name is. `tests/providers/profiles/test_d9_07_cloud_charger_round_trip.py::test_d9_07e` (D4 §5.9).
**Rejected:** stripping the device name from the friendly name and object id - it needs both the current and the original device name, and an entity id the household renamed by hand still leaks; letting a `translation_key` win a token tie - it fixes Easee and leaves every other profile's tie; keeping the object id beside the own name - "rename entity IDs" on a device rename puts the device's words there too.

### D-0726 · Stored entities are registry ids, resolved on read; a rename reloads the site

Issue #13: every entity a flow picked was stored as its entity id, and nothing followed a rename, so renaming `sensor.x` after setup left the role unavailable until the household reconfigured. `entity_refs.stored` now replaces every registered entity id in what a flow, `_bind_answered_roles` or the migration writes with its entity-registry id, at any depth; `entity_refs.live` resolves them back (`er.async_resolve_entity_id`) where the config is read: `build_site`, `build_loads`, `build_circuits`, a load added or updated in place, the flows' reconfigure steps and diagnostics. A generic walk rather than a list of fields: a string equal to a registered entity id is that entity, a device id has a registry id's shape but no entity's, and `notifications` is skipped because a notify service is spelled like an entity id. Config entry minor version 3 migrates the site and every subentry at start; an entity the registry does not know stays an entity id. The runtime listens to `EVENT_ENTITY_REGISTRY_UPDATED` and reloads the site when an entity it stores is renamed, since every subscription it set up holds the old id. `tests/surface/test_entity_refs.py` (D8 §4).
**Rejected:** rewriting the stored entity id on a rename (HA's `helper_integration` pattern) - the owner chose the registry id, which needs no write when a rename happens; a field list per schema - every new picker would need a line, and a missed one fails silently after a rename; patching the running site in place instead of a reload - every reader, subscription and gate binding holds the id, and a rename is rare. A downgrade to 0.0.9 or earlier cannot read a migrated entry: the registry ids read as unknown entities.

### D-0727 · `heat_capacitor` moves heat in priced pairs, powersaver's Heat Capacitor

D5 §5.7 v1 ranked each slot by its price percentile within its local day: bank in the cheapest 25 %, coast in the dearest 25 %. A bank was never tied to the hour it was meant to cover, so nothing checked that the spread paid for the move and the loss of holding the store raised. D-0254 (flat days) and D-0724 (the worth-it gate) catch that after the fact. Powersaver's Heat Capacitor, the model §5.7 credits, plans *trades*: heat bought at `t` and sold at a later, dearer `t + dt`, kept only if the gain clears a minimum and pruned smallest-gain first. §5.7 v2 does the same with two kinds of pair, a bank (heat early, give it back later) and a pause (skip a dear slot's holding draw, put it back later). Each pair's reach and energy come from the store model: `capacity_kwh_per_unit`, `coast_hours` and the loss coefficient behind `holding_kwh`. So the household is never asked powersaver's `Time ±1C`. The pairs are taken best-gain-first while the level trajectory stays in `[max(target − coast_k, floor), min(target + bank_k, max_level)]`. Gone: `delta_k` (now `bank_k` and `coast_k`), `quantiles`, and `bank_scale_with_cold`, because the cold now raises the holding draw a pause skips and a bank replaces. Kept: the step-up sub-plans, the rate limit with D-0258's ramp, tariff-window banking, the heat pump gate, the cooling sign flip and D-0724's gate. Affects D5 §5.7, §6, §9 8, 32–34, §11; HLD §6.5. The bank half is replaced by D-0732's stretches; the pause pairs stand.
**Rejected:** the v1 quantile rule (the incumbent, §11); dynamic programming over a discretised level (exact, but every move is no longer one sentence the review sensor can show, and it trusts the thermal fit more); asking the household for time per kelvin (the store model already knows it).

### D-0728 · `best_save` leaves the heating types; a migration makes their loads pause-only `heat_capacitor`

With pause pairs inside `heat_capacitor`, `best_save` on a thermal load is `heat_capacitor` with `bank_k = 0`. The difference is that its pause length comes from minutes (`max_off_min`, `recovery_factor`) instead of from the store. `best_save.supports` becomes `generic_switch` alone, which has no store or level to bound a pause by. The radiator and foil floor default to `heat_capacitor`. Config entry minor version 4 rewrites every `floor_heating`, `heat_pump`, `radiator` or `water_heater` subentry on `best_save` to `heat_capacitor` with `bank_k = 0`, so a load the household kept from banking still never banks (INV-66), and moves a stored `threshold_pct` to `min_saving = threshold_pct / 100`. It also materialises `bank_k` on every thermal subentry already on `heat_capacitor`: 0 where the lever can't raise the store above comfort (a `mode` device, whose comfort option is its own setpoint, D-0724; a `switch` radiator, whose own dial regulates), else 1.0, v1's `delta_k` default. Stored plans need no migration: a kept plan's `inputs_hash` differs and D-0688 replaces it at the first cycle. An automation that selects `best_save` on a heating appliance's strategy select now gets "invalid option"; the docs say so in a "Since" note. Affects D5 §5.5, §6, §9 6, 26, 30, 35; D4 §6.1, §6.4, §6.5, §9 52; HLD §6.4.
**Rejected:** keeping `best_save` as an alias key (a conditional on a key where the registry is the extension point); a new key for the merged strategy (it migrates every heating load and breaks every automation, where the incumbent key moves only the `best_save` ones); materialising nothing (the six `mode` floors would plan banks the device can't draw, the D-0724 finding).

### D-0729 · The radiator's `threshold_pct` was read by nothing

`radiator` derives `strategy_params = {threshold_pct: 10, max_off_min: 120, min_on_min: 30}`, while `best_save`'s schema key is `min_saving`, a fraction. `params_of` keeps the extra key, so `threshold_pct` was never read, and the radiator ran on the schema default, which happens to be the same 10 %. Nothing moved, but INV-66's materialised number was not the one in force. D-0728's migration converts it, and the derivation writes `min_saving`. Affects D4 §6.5.
**Rejected:** a check that every stored strategy key is in the schema - `swing_k` and `band_k` sit in `strategy_params` for `accounting_hook` and the profiles, so the check would need its own allow-list.

### D-0730 · A store's coast time constant, fitted on its spread, defaulted per heating type

Planning a coast needs how fast the store falls, not the house's loss in W/K. The W/K fit is refused on a well-insulated slab (D-0216), and it is gated on R² against outdoor, which a mild fortnight can't give. The reference house, 3–13 Oct 2026 (outdoor 1–14 °C): R² ≤ 0 on every loop, though each loop's fall was steady (Bad 1. etasje 0.28 K/h, `τ` 59 h with a middle half of 46–78, n = 39; Bad 2. etasje 0.14 K/h, 117 h, 90–149, n = 22; Inngang 0.29 K/h, 57 h, 39–82, n = 35). Kjøkken, Stua and TV-stua barely heated, so there was nothing to fit. `coast_tau_h` is a field on `SlabStore` and `RoomStore`, fitted by D10 as the median of `(T̄ − T̄_out)/fall` per episode and gated on n ≥ 10, span ≥ 7 days and an interquartile range ≤ 1.0 × the median: the product's own fit on the same recorder (HM.1) put the loops at 0.48–0.81, Inngang the widest, and a scatter of 1.7 is refused. Defaults: cable in screed and water-borne 60 h (the three loops above); foil 10 h, an estimate no house has checked; a room `thermal_mass / heat_loss`. Without a fitted `loss_coeff`, `C·1000/τ` W/K stands in for the slab's loss term. Affects D4 §4.3, §5.7, §6.1; D10 §5.6, §9 21, §11; D5 §5.7.
**Rejected:** R² as for `loss_coeff` (it needs the weather to move); a two-node store model (D-0216's own fix - right for the house's loss, not needed for the slab's fall); asking the household (D-0731).

### D-0731 · The load flow measures what the recorder already knows

The flow runs D10's fits on the bound entities' history once the questions are answered, so the nameplate fit is bounded by the rating the answers gave and the level is the sensor they chose, through the shared recorder helper with a 30 s timeout: `nameplate_w` (p95 while drawing), `coast_tau_h`, heat-up K/h and the holding draw by hour. The results reach the questionnaire as `QCtx.measured`, so the derivation prefers them to the type's tables. They are materialised (INV-66), shown on the review with their source, and editable under **Advanced**. The reference house's loops measured 609, 395 and 909 W at p95 against the 560, 320 and 1 200 W their W/m² × area gave. A sensor with no history gets the table and the review says so. The daily fits then refine through `Learned`, with the materialised value as their `configured` fallback (INV-63). Affects D4 §4.6, §6, §9 53, §11; D10 §5.6.
**Rejected:** waiting for the first daily fit (the load plans on a table value for a day or more that the house could have corrected at setup); a separate setup-only fitter (two implementations of one fit drift apart).

### D-0732 · A stretch to stay off in becomes a deadline sized by the coast

D-0727 banked in pairs with a fixed `bank_k`. That is too much on a mild day, when the house's bathroom coasts a 3 h stretch from comfort with nothing banked (D-0730), and too little on a cold one. §5.7 now finds stretches: runs of dear slots (price), or slots where `PlanContext.headroom` is below the load's holding draw or an eligible peak window falls (capacity). For each it computes the level that coasts the stretch and ends at `lo`, `T0 = T_out + (lo − T_out)·e^(d/τ)`, capped at `hi` (INV-56). Any shortfall is heated inside the stretch, spread evenly, the level never below `lo` (INV-55). Each stretch becomes a `deadline_fill` sub-plan, §5.2's exact greedy, the way a step-up already does. Pause pairs stay for the dear slots no stretch covers. `bank_k` caps the size; it no longer sets it. Affects D5 §5.7, §9 32–34, 36, §11.
**Rejected:** fixed-size bank pairs (D-0727 as first drafted); leaving capacity to D6's live shedding (a `mode` floor's eco step is 2 K at once, at the worst moment; D5 §11).

### D-0733 · HM.1 stores the coast time constant and plans nothing on it yet

`coast_tau_h` reaches `SlabStore` and `RoomStore`, the daily fit applies it (the engine rebuilds a store on it, as on `loss_coeff`), and the flow measures it. `coast_hours` and the loss term still read the loss coefficient as before, so every plan and the reference benchmark's digests are unchanged (PLAN 3.0p's order). HM.2 switches them to `τ` (D4 §5.7) with the stretches that need it. The question renders as a duration (hours and minutes), the flow's form for every number in hours; the review shows it as a number of hours. A panel heater's room gets no default: its loss is unknown until fitted. Affects D4 §5.7; D10 §5.6.
**Rejected:** wiring `τ` into `coast_hours` in HM.1 - it moves deadline sub-plans and the digests in the WP that promises not to.

### D-0734 · HM.2: a slot starts where the store is, capacity stretches pass the gate, a tank has no coast

Three choices the code forced. (1) Each slot carries the level it is expected to start from: the one measured now until the held slots before it, at full power, have had time to bring the store back to target. A floor 2 K under target at 21:00 was planned to pause from 22:00 as if it were at target, and its morning fill was sized from 24 °C while it sat at 22. (2) D-0724's gate skips a plan with a capacity stretch, the same as a tariff with a peak window: on a flat price it read "earns 0 %" and handed the load back to its thermostat for exactly the hours the house had no room. (3) `TankStore` has no `coast_tau_h`: a tank cools to room air, not to outdoors, and its standby loss is a fixed draw rather than a drive. A water heater on `heat_capacitor` therefore plans its step-ups and nothing else, where v1 also banked it in the cheapest quarter; `docs/limitations.md` says so and points at `deadline_fill`, its default. Also: a stretch's fill is the cheapest slots before it (§5.2), and the store is held at the filled level from the last fill slot to the stretch, so a thermostat's own swing leaves it between `T0 − swing` and `T0` when the stretch opens (the slab simulation in §9 8 opens at 24.03 °C on a 25 °C hold). Without a fitted loss or a measured holding draw, a slot's holding is `C·(target − T_out)/τ`. A store with a loss coefficient and no `τ` coasts at `C·1000/UA` hours, the one-node model its loss term already plans step-ups with: the reference benchmark's loops carry a fitted 0.745 W/m²K and no `τ` (frozen at `nordic_detached@2`), which gives 37 h. The planner's outdoor temperature is D10's forecast, else the reading now held flat (`PlanContext.outdoor_now`, the engine's `_outdoor_c`, D-0719): without it the simulations, which wire no D10, and a house with an outdoor sensor but no weather entity could size no coast. Affects D5 §5.7, §5.9a.
**Rejected:** a tank `τ` from its standby loss against a fixed 20 °C room (a guessed ambient, which D4 §5.7 refuses); judging capacity stretches by energy alone (the gate would undo the capacity plan on every flat day).

### D-0735 · The cold-evening scenario shows the engine, not the capacity stretch

PLAN 3.0p asked for a scenario at the 5–10 kW step in which the floors coast 17:00–20:00. The runner wires no D10 (D9 §5.14), so `PlanContext.headroom` carries no baseline and a full house is invisible to the planner in simulation; tightening the target to 5 kW and the sim's other usage to 4.2 kW changed no plan. `floors_coast_the_evening` therefore runs the whole house on spot prices under 10 kW and asserts what the engine does: no hour over the target, no floor through its lowest temperature, and every loop's plan either followed or handed back by D-0724's gate with its reason - on that day moving the loops earns 3 %, under the 4 % the owner set. The capacity stretch itself is D5 §9 36 (a unit test with headroom given) and §9 34 (a tariff window). Affects PLAN 3.0p.
**Rejected:** wiring D10 into the runner for this one scenario (every simulation's cache key and digest would move, the D9 §5.14 cost); lowering the gate for the scenario (it would test a setting no house runs).

### D-0736 · Two phase-3 scenarios relied on v1's quantiles

HM.2 changed what the floors do in two phase-3 scenarios, and both expectations were about something else. (1) `floor_group_rotation` starts five loops at 18 °C, below their lowest temperature. v1 coasted them at 0 W through the dear evening whatever their level, and that held-back time was what fed D6's starvation clock. §5.7 no longer coasts a store under its band (`_dear` refuses it, INV-55), and moving them earns 3 %, so D-0724 leaves them to their thermostats. All five draw, the ladder never tightens under 8 kW, and the group never rations. The scenario exists to exercise D6 §5.6, so its ceiling drops to 6 kW, where the loops reach the 1 800 s clock again. (2) `heat_pump_defrost_evening` asserted `LoadStatus.shed` false inside every defrost run. With HM.2's load pattern the ladder briefly asks for a stage-2 shed at 23:35 inside a run. `LoadStatus.shed` is the allocator's request, and the type refuses it while it defrosts (`KindCtx.shed` forced off, D4 §5.14): no write, and the pump draws its rated 1.5 kW to the run's end. The test now asserts that: no write to the pump inside a run. Affects D9 §5.3.
**Rejected:** holding the loops at 0 W while under their band to keep the old scarcity (the INV-55 bug the scenario would then rely on); asserting nothing in a run because "the ladder decides" (the request is real; only the device-level guarantee is INV-29's).

### D-0737 · HM.2 stops at its gate: more energy, slightly less saved

PLAN 3.0p stops HM.2 if the heating loads' savings on the spot year fall below the old baseline's. The smoke tier, `nordic_detached` × `y2026_27`, same build (`7aeb878`), HM.1 against HM.2: savings 430.41 → 418.73 NOK (October 200.30 → 198.44, January 230.11 → 220.29), energy 832 → 1 001 kWh (October 322 → 411, January 510 → 590), energy cost 534.83 → 666.95 NOK, writes 2 846 → 1 859; comfort violations 0 and 0, over target 0 and 0, fee 818 and 818 NOK, commitment breaks 0 and 0. The likely mechanism, not yet measured per load: v1 coasted every thermal load 1 K below comfort through the dearest quarter of every day, whatever the spread, and a store held 1 K lower loses less; HM.2 coasts only where a move pays `min_saving` and D-0724's gate lets the plan stand, so the loads sit at comfort for longer. The benchmark has no per-load breakdown to confirm it. The owner accepted HM.2 as it stands on 13 Oct 2026 - comfort held, a third fewer device writes, the saving 2.7 % lower - and HM.3 goes ahead on it. Affects PLAN 3.0p.

### D-0738 · `best_save` stays offered for heating; no load is moved off it

The owner, 13 Oct 2026: `best_save` should stay an available strategy for heating. D-0728 had narrowed it to `generic_switch` and migrated every heating load on it to `heat_capacitor` with `bank_k` 0. Now every heating type offers `heat_capacitor` (the default, a foil floor and a panel heater included) and `best_save`; `generic_switch` offers neither, as before. Minor version 5 leaves every load's strategy as it is: it materialises `bank_k` on the loads already on `heat_capacitor` and turns the radiator's unread `threshold_pct` into the `min_saving` both strategies read (D-0729). Supersedes D-0728's narrowing and its strategy move; its `bank_k` rule stands. Affects D5 §5.5, §6, §9 6, 35, §11; D4 §6.1, §6.5, §9 52; HLD §6.5; PLAN 3.0p.
**Rejected:** moving the loads that are on `best_save` anyway (a household's choice, made in the flow or the strategy select, changed by an upgrade); offering `best_save` to `generic_switch` too (no one asked; the heating types reach it).

### D-0739 · The home device sits under a `site` subentry of its own

The owner, 13 Oct 2026: the integration page showed the home device under HA's "devices that don't belong to a sub-entry" group above the appliance rows. Now a `site` subentry with no data holds the home device and the site entities. It is titled "Felles" / "Common" from `device.site_subentry.name` in the system language, because a subentry title is stored, not translated. The type is left out of `async_get_supported_subentry_types`, so it has no add button and no gear, and the site settings stay in `entry.data`. HA has no undeletable subentry: a delete removes the device and its entities, the reload recreates them under the same unique ids, and the entity ids stand. Minor version 6 moves an existing entry's device and entities. On HA from 2026.10, where a device has a single entry and subentry, it moves them with `new_config_subentry_id`; on older versions it uses an add and a remove. The dashboard's layout counts the `site` subentry's entities as the home's. Affects D8 §5.5, §9 51; `docs/entities.md`.
**Rejected:** moving `entry.data` into the subentry (a subentry flow would duplicate the site's whole reconfigure flow, D-0330); a reconfigure flow on the `site` row that forwards to the entry's (HA renders the gear from the subentry type's own flow, and the entry already has one); leaving the group (the owner asked for it gone).

### D-0740 · A table is not a rating: a floor's measured power is bounded per m², a foil's coast by a foil

D10's nameplate fit accepts ×[0.5, 1.5] of the configured rating. For a floor that rating is D4 §6.1's W/m² × the answered area, a table value. The reference house's three foils under laminate (October 2026) drew 620, 1 709 and 467 W against 1 920, 3 600 and 1 200 W, 0.32–0.47 ×, so every measurement was refused, at setup and daily, and the table stood. TV-stua's coast fitted at 383 h (HM.1's run 399 h) passed `TAU_BOUNDS_H` and was materialised: the foil's floor probe, left off for days, followed a room the heat pumps held. Now: a load whose parameters carry `w_per_m2` and `area_m2` is bounded at [10, 250] W/m² × area (the house's foils 39–57, its cables in screed 40–100; a mat under tile is sold up to 200); a foil's `coast_tau_h` at [2, 48] h. `bounds_for(params)` in `core/forecasts/fit` is the one source, read by the setup measurement and the daily fit through `LoadHistory.bounds`. The foil under a floating floor (wood, laminate, vinyl, carpet) derives 60 W/m², what foil for parquet and laminate is sold at (Onninen), instead of the mat's 120; `DERIVATION_VERSION` 4. Config entry minor version 7 gives a foil still on the mat table's rating the foil's and puts a `coast_tau_h` outside [2, 48] h back to the 10 h default, unless the household typed it. Affects D4 §6.1, §9 54; D10 §5.6, §9 22.
**Rejected:** a nameplate answer for floors (the household knows the area, rarely the foil's W/m²); bounds per type key in the fit (a conditional where the parameters already say it); leaving TV-stua's 383 h to the next daily fit (a refused fit keeps the configured value, which *is* the 383 h).

### D-0741 · A tank is measured at setup, and its level is the mean of its probes

The flow measured the floors (D-0731) and asked the tank for D4 §6.3's table: 3 kW, 60 W of standby, persons × 45 L. The reference tank measured ≈ 150 W at 74 °C (0.45 K/h on all three probes, 7 Oct 02:00–06:00, 300 L), and its answered temperature sensor was never bound: `_EXTRA_ROLE_ANSWERS` had no `water_heater` row, so a relay tank with a sensor read no level at all, and the reference tank read its climate entity's own temperature. Now (1) the tank's probe answer binds `TEMP`, and two Advanced answers bind `TEMP_TOP` and `TEMP_BOTTOM`; the flow suggests them from the probe's own device where a temperature sensor's name says top/upper/topp/øvre or bottom/lower/bunn/nedre. (2) The level is the mean of the probes that read: after 6 Oct's 13:00 draw the tank read 69 / 64 / 28 °C, 64 at the centre, 53.7 as the heat it held. (3) At setup the flow runs `TANK_SETUP_FITS` - the element's p95, D10's standby fit and a new `draw_kwh_day` fit: per whole 24 h window `E_in·η − P_standby·24 h − C·η·(T_end − T_start)`, the median, gated on five days. No draw has to be detected, which one probe cannot do. The daily run refines both through `Learned`. (4) The standby fit takes the lower quartile of its episodes instead of their duration-weighted mean: on the simulator a daytime idle run holding a tap read 60 W as 100 W, and a tap only ever makes a fall faster. (5) The flow binds a type's own answers before it measures, so a tank is measured on the probe the household named. An answer beats a measurement, a measurement the table; the standby question becomes a derived default. `draw_off_of` spends `draw_kwh_day` where there is one, so the sensorless model, D11's shadow and the planner read one figure. Affects D4 §6.3, §9 55; D10 §5.6, §9 23.
**Rejected:** measuring the tank's litres from heat-ups (with one probe, energy per kelvin at the probe measures where the thermocline is, not the volume); detecting draws from fast falls (a single centre probe sees a shower only once the cold front reaches it); weighting the probes by the volume each stands for (three probes at thirds are equal weights, and nobody knows where theirs sit).

### D-0742 · A tank that pasteurises itself owes no cycle

The hold was only counted while a cycle was in progress, and a cycle only opened in the 24 h before it was due. The reference tank reached 75–76 °C top to bottom nearly every night (6–13 Oct 2026) and still had a cycle booked for 18 Oct. INV-54 asks that a tank never goes longer than its interval without reaching the temperature, not that a cycle runs. Now the hold is counted whenever the coldest probe (`TEMP_BOTTOM`, else `TEMP`, else the sensorless estimate) is within 1 K of the legionella temperature, and a full hold completes the cycle whether one was open or not; `last_completed` moves and `due_at` with it. The coldest probe because Helsedirektoratet's guidance asks for the band *below the element* too ("også under varmeelementet"), and the bottom of a stratified tank is where *L. pneumophila* is found (EPA, 2024). A natural completion is the same `completed` edge: logbook only, no notification. The default temperature became 70 °C with D-0744. Affects D4 §5.12, §9 56; `docs/events.md`.
**Rejected:** a thermal dose, `Σ dt / D(T)` (lab D-values at 60–70 °C are seconds to minutes, but sediment and biofilm protect the bacteria - Cazals 2022 - so a dose claims precision the guidance doesn't); crediting at the mean or the centre probe (75 °C at the top over 40 °C at the bottom is not a pasteurised tank); a separate `legionella_credited` event (one edge, `completed`, is what an automation already listens to).

### D-0743 · `hot_water` plans a tank's draws ahead, and is offered, not the default

`deadline_fill` gives the tank one deadline, the next ready-by, filled to 75 °C. The reference tank (300 L, 3 kW, five people) was full at 06:00 and on its floor in the evening on 6 and 12 Oct 2026: on 6 Oct a draw at 13:00 took the bottom probe to 28 °C, nothing was planned until 22:00, and the floor reheated at full power at 19:00, in the evening's peak. `hot_water` (D5 §5.13) keeps the tank's level, kWh above its floor from the mean of its probes, at or above `reserve_kwh` plus the next hour's draws at every slot, the draws from D4 §5.7's profile scaled by the measured day (D-0741), and buys each shortfall in the cheapest 30 min block before it with room under the charge level. Ranking is `price × (1 + λ·hours held)`, `λ = standby / (T_charge − 20 °C) / C`; the guessed 20 °C room D-0734 refused for sizing a coast only orders slots here. A slot whose headroom can't carry the element is not offered; a peak window ranks last. Blocks sit on the clock and the plan's deadline and hash leave out the level, so a re-plan a quarter later buys the same half-hours (a first benchmark run had the tank's writes at 254 against 104). The one-hour lead because a shower takes 2 kWh in eight minutes and a 3 kW element puts back 0.4. **The gate (PLAN 3.0q) failed:** on the reference benchmark the tank cost 10–35 % more than on `deadline_fill` - January's span 38.46 against 28.48 NOK, still 31.40 with no reserve, 35.77 with both probes bound; October's 43.01 against 41.92 with no reserve - and no comfort violation either way. The night charge stops at 75 °C, the day takes the tank under the reserve, and the reserve is bought at the day price, where `deadline_fill` lets the tank run to its floor before the night and the simulated household never runs short. So `hot_water` is registered and offered to the water heater, with its reserve derived and written in by config entry minor version 8, and `deadline_fill` stays the default; no tank is moved. Affects D5 §3, §5.13, §6, §9 37–38, §11; D4 §5.12, §6.3; HLD §6 tables; `docs/strategies.md`, `docs/appliances/water_heater.md`.
**Rejected:** making it the default anyway on the reference house's two evenings (the benchmark is the money gate, and comfort was not short there); a second ready-by at 16:00 (fills to 75 °C at the day rate every day); refilling a fixed reserve within a bounded delay (buys by the clock); an LP/DP (exact where the greedy is nearly so, and no sentence per move); learning each household's draw times (weeks of history).

### D-0744 · The legionella temperature defaults to 70 °C, and stays a setting

The owner, 14 Oct 2026: configurable, default 70 °C. FHI names «minst 70 °C» for the heater, Helsedirektoratet «minst 70 °C, også under varmeelementet»; the 65 °C D4 §6.3 shipped was the wider European figure. `legionella_temp_c` defaults to `LEGIONELLA_DEFAULT_C` 70 °C and remains an Advanced setting the household may set anywhere in 60–85 °C. The drive is still `max(ready, temp + 5)` under `max_c` (D-0203): 75 °C on the default tank, the same as before, so the cycle's energy is unchanged; the credit band (D-0742) moves to 69 °C at the coldest probe, which the reference tank's nightly 75 °C reaches. Config entry minor version 8 moves a tank still at the old 65 °C, untyped, to 70 °C and recomputes its drive; a typed temperature stays. `DERIVATION_VERSION` 3. Affects D4 §6.3; D5 §9 38; `docs/appliances/water_heater.md`.
**Rejected:** leaving existing tanks at 65 °C (the default was never the household's choice, and the guidance the owner asked for is 70); a fixed 70 °C (a household with its own reasons, or a heater rated lower, needs the setting).

### D-0745 · A strategy's label is its name, the same in every language

The strategy select and the flow's plan selector read phrases that explained each strategy ("Save where it hurts least", nb «Spar der det svir minst»; "Move heat to cheaper hours", «Flytt varme til billigere timer»). The owner, 14 Oct 2026: they confuse, because the phrase matches neither the key, the docs page in the other language nor what a household reads elsewhere. Now a strategy's label is its key in words, untranslated: Always, Arbitrage, Best save, Cheapest hours, Deadline fill, Heat capacitor, Hot water, Opportunistic, Peak shave, Run once, Schedule, Surplus. What a strategy does is explained on `docs/strategies.md`, under a heading equal to the name. `observe` keeps Trial mode / Prøvemodus: it is the glossary's trial mode, shared with the control select (D-0450). Affects D14 §2.2 dec. 4 and §4's example page; `docs/strategies.md` and the pages that name a plan.
**Rejected:** translated names (the owner's point); keeping the explaining phrase in English only (the same mismatch between key, label and docs).

### D-0746 · An appliance declares the data points it needs; the profile only finds them

On 14 Oct 2026 all six Z-TRM2fx floor loops in the reference house were stored with six roles. Each lacked `floor_min_limit`, `hysteresis`, `temp_floor` and `energy`, and nothing said so. Heat pump 1 lacked `energy` the same way. The flow asked only for what the profile bound, for the profile's `REQUIRED`, and for power and energy. HLD §6.4 had left "role vocabulary per type (required/optional)" open for D4, and D4 never wrote it. The needs were scattered `reads.value(Role.X)` calls in `core/loads/types/`. Now each `DeviceType` declares `needs(kind)`: one `Need(role, tier, key)` per data point. The tier is `required` (cannot run), `recommended` (runs worse, and the need says how) or `optional`. Each `ControlKind` and each `Strategy` adds its own. The flow resolves the union, with the highest tier winning per role, down D-0748's ladder. Entity questions that lived in the questionnaires (`power_entity`, `soc_entity`, `outdoor_entity`, `outlet_entity`, the tank's probes, D-0298, D-0741) become needs, so a data point is asked in one place. HLD INV-76 states the rule. Affects HLD §6.4, §7.9; D4 §4.6, §4.7, §5.9, §6; D5 §4; D8 §5.2.
**Rejected:** needs per type alone (a `MODE` floor needs a mode select and an eco setpoint, a `SETPOINT` floor needs neither, so the kind must add its own); keeping the needs in the profiles (a profile knows a product, not what a strategy reads, and a second profile for the same type would repeat the list).

### D-0747 · The candidate pool: own, disabled and diagnostic entities are not candidates; helpers rank below the device's own

`DeviceView.from_hass` read every entity of the device with `include_disabled_entities=True`, so that a bound role whose entity is gone degrades explicitly (INV-53). Matching then treated a disabled entity as an equal candidate. On the Z-TRM2fx (41 Z-Wave entities, 26 disabled by the integration or the household) that cost four roles: *Floor Maximum Temperature Limit* tied with the minimum, *Temperature Report Hysteresis* with the control hysteresis, *Floor Sensor Type* with *Sensor Mode*, and the disabled kWh meter with the household's Riemann helper. PowerPlan's own load entities sit on the appliance's device (D8 §5.16), and *Tildelt effekt* is a power sensor. Now `providers/profiles/candidates.py` builds the pool every role is matched from:

- drop `platform == powerplan`;
- drop an entity with `disabled_by`, but keep it in `view.disabled` so the flow can say "this device has an energy meter, disabled in Home Assistant";
- drop `entity_category: diagnostic` from the measurement roles (power, energy, the temperatures, current, SoC). `config` stays, because the Z-TRM's limits are config entities;
- mark a helper (`integration`, `utility_meter`, `template`, `statistics`, `derivative`, `filter`, `min_max`, `group`) by its platform, and rank it below the device's own entity.

The meter pre-fill (D3 §6) uses the same pool. The view the tick and INV-53 read is unchanged. Affects D4 §5.9; D3 §6.
**Rejected:** a numeric score across signals (no surveyed project scores, weights nobody can reason about, and a confident wrong answer is still silent); preferring native over helper outright (the household disabled the Z-TRM's own kWh and built the helper for a reason the registry doesn't carry, so native against helper is a question).

### D-0748 · A need resolves down one ladder; it is chosen alone only when one candidate survives

Every need goes down the same rungs and stops at the first that holds. **Found:** exactly one candidate survives the pool and the role's rules, or a cross-check promotes one: it is pre-selected and shown back with its live value. **Tie:** several survive. The household picks from them, the best ranked pre-filled and each labelled with its live value. **Nearby:** nothing on the device, but a helper whose `source` attribute names an entity of the device (HA's `integration` and `utility_meter` helpers carry one), or one entity of the role's class in the device's area. It is suggested, never selected. **Not found:** a picker over the whole house, with what the need is for and what PowerPlan does without it. **Later:** see D-0751. Ranking inside a tie is the device's own before a helper, then a plausible live value before an implausible one (an indoor temperature at exactly 0.0 °C, a power of 0 W while the relay is on), then the entity id. A ranking never chooses alone. The only cross-check that promotes a tie is generic and exact: in floor placement, the temperature sensor that reads the climate entity's `current_temperature` (within 0.1 K, over the last three reports) is the floor sensor. On the Z-TRM2fx that picks *Air temperature (3)* (endpoint 3, 22.9 °C) over *Air temperature* (endpoint 2, the unconnected external sensor, 0.0 °C). Affects D4 §5.9; D8 §5.2; HLD INV-76.
**Rejected:** a per-model endpoint table for Heatit (`…-49-3-…` is the floor on a Z-TRM2fx and `…-49-4-…` on a Z-TRM3/6, per zwave-js's device configs). It is definitive, but the unique_id format is private to zwave_js and has been migrated before, the long tail stays unknown, and the cross-check already settles it generically. Also rejected: choosing the top-ranked candidate (that is a guess, and the household asked for none).

### D-0749 · `generic_climate`'s name rules say what they exclude

`_is_floor_minimum` accepted any `number` with *floor* and one of *min*, *minimum*, *limit*, so *Floor Maximum Temperature Limit* matched. `_is_hysteresis` accepted *Temperature Report Hysteresis*, the report deadband. `_placement` accepted any `select` with *sensor*, so it matched *Floor Sensor Type*. Now FLOOR_MIN excludes *max*, *maximum*, *high*, *hi*; HYSTERESIS excludes *report*; the placement select needs both *sensor* and *mode*. A tie that is left still goes to the household (D-0748). The six-loop fixture is recaptured with the registry (D-0750), so these rules are tested on the entities the flow sees. Affects D4 §5.9.
**Rejected:** matching by the zwave_js parameter number in the unique_id (`112-0-5` is parameter 5 on this firmware and nothing promises it on the next).

### D-0750 · A captured fixture carries the registry

`tools/capture_fixture.py` read `GET /api/states`. That omits disabled entities and carries no platform, unique_id, category or `disabled_by`, so `heatit_z_trm2fx_floor.json` held 15 entities where the flow saw 41 plus a helper, and D4 §5.9's "all six optional roles present" held only in the fixture. Captures now also read `config/entity_registry/list_for_display` and `config/device_registry/list` over the websocket. Each entity carries `platform`, `unique_id`, `entity_category`, `disabled_by`, `translation_key`, `original_name`, and for a helper its `source`, and `DeviceView.from_dump` builds the same pool `from_hass` does. A test builds the reference Z-TRM through both loaders and compares the pools. Affects D9 §9 7; D4 §5.9.
**Rejected:** keeping states-only captures and hand-adding the disabled entities (a fixture written by hand tests the hand).

### D-0751 · Provisioning runs, from the stored bindings

D4 §2 promised provisions "retried every 15 min until it lands, latched per step, re-verified daily and on startup". D7 §5.5 lists them as startup step 6. The runtime has logged `provision` since it was wired to the engine and called nothing, and `DeviceProfile.provisions()` has no caller. On 14 Oct 2026 the six floors' hardware minimum read 19–21 °C against 20–23 °C configured, and the eco setpoints sat 0.5 K under theirs. INV-64's floor in the hardware was never in force. `provisions(view, cfg)` also re-ran detection, so a role the household picked would have been ignored. Now `provisions(view, cfg, bindings)` resolves a role against the subentry's bindings, keeping the view for provisions outside the roles (Easee's Bluetooth mode, a battery row's settings), and `runtime.py` runs each provision at startup step 6, on a subentry add, every 900 s until it lands and every 86 400 s after. Each one goes through the gate as a `release=True` write (D4 §5.9's table), and success is latched in `LoadState.provisioned`. A refused write raises `provision_refused`. Affects D4 §2, §4.5, §5.9; D7 §5.5, §9 7.
**Rejected:** provisioning from a fresh detection at each run (INV-76: a picked role is not overridden); provisioning once at setup only (a thermostat reset to factory, or a household's edit at the panel, would go unnoticed; D4 §2 asks for the daily re-verify).

### D-0752 · Measured before asked, and measured only through a gate

The owner, 14 Oct 2026: as automatic as possible, but no guessing. A parameter now comes from the first source that holds. **Measured:** a D10 §5.6 fit over the bound entities' history passes its gate. **From the device:** an entity says it (a number's `max`, `hvac_modes`, `sensor_mode`). **Answered:** the household typed it. **Typical:** the type's table. A question whose parameter was measured or read from the device is not asked. Its value is shown on the review with its source, editable under **Advanced**. A fit that misses its gate is not applied: the review says why ("4 coasts in 10 days, 10 needed") and the daily refit takes over (D10 §5.6). New at setup, each gated in D10 §5.6:

- every type with a power data point gets its electrical rating (`nameplate_w`, `power_w`, `rated_kw`). Until now only stores did;
- a switch's hours per day comes from its on-time;
- a cycle's energy and duration come from past runs in the power history;
- an EV's phases come from per-phase currents while charging;
- `charge_eff` is measured at setup as well as daily;
- a thermostat's comfort comes from the setpoint the household held, but only for a device PowerPlan has no write record for (INV-27).

Litres, area, covering and battery capacity stay questions: no sensor measures them without assuming another number (D-0741's litres). Affects D4 §6; D10 §5.6, §9; D8 §5.2.
**Rejected:** a best-effort estimate shown as "about" when the gate fails (a number with a word in front is still a guess, and it is materialised, INV-66); asking first and measuring later (a household types a nameplate it half-remembers, and the recorder already knows).

### D-0753 · Stored bindings say where they came from; a need that can be met later is a repair

A binding now carries `source`: `found`, `picked`, `nearby` or `migrated`. A subentry carries `declined`, the recommended and optional needs the household left empty on purpose. Re-detection never replaces a `picked` binding (INV-76). At startup, after a device registry change, and once a day, the runtime resolves every load's declared needs against its device. A recommended need that is unbound, not declined, and now *found* or *tied* raises `needs_review_<load>`, naming the appliance and the data points. Its fix flow is the load's reconfigure, which opens on the data points step pre-filled from the stored bindings. A subentry stored before this has no `source` and reads as `migrated`, so the reference house's six floors and heat pump 1 surface once. No config entry migration is needed: both keys default when absent. Affects D4 §8; D8 §2, §5.2, §5.9; HLD INV-76.
**Rejected:** re-binding existing loads silently on upgrade (a write path to the household's devices that nobody confirmed, and the floor minimum is provisioned the moment it binds); a notification instead of a repair (it is something to fix once, not news).

### D-0754 · A season without data keeps the last good fit

A fit that misses its gate falls back to `configured`, the value at setup (`effective = value if quality.ok else configured`), and the daily run replaces every fit. In summer a floor barely runs. Its coasts fall under the gate's n ≥ 10 and its heat-ups under n ≥ 5, so every fit since setup is dropped for the setup value. In autumn the loop then plans on that value until ten new coasts pass. The physics didn't change: `τ` and `loss_coeff` are defined against the outdoor temperature, and each plan turns them into today's fall rate from the forecast (D4 §5.7), so last winter's value is still this house's. Now `Fit` carries `kept` and `kept_at`, the last value that passed and when. A fit that misses its gate is effective at `kept` when `kept_at` is within `FIT_KEEP_DAYS` = 400, and at `configured` only after that or when nothing ever passed. 400 days carries one heating season over the summer to the next, with a month to spare. A fit that passes replaces `kept`. A value out of bounds is never kept. `kept` and `kept_at` persist in the `forecasts` section, and `sensor.<load>_learned_<key>` says which value is in use and since when. Affects D10 §5.6, §9 28; D8 §5.5.
**Rejected:** a longer window so summer still holds ten coasts (180 days would carry last winter's coasts into this autumn's fit, lagging the season it is trying to follow); freezing fits from May to September by the calendar (seasons are a property of the weather, and the southern hemisphere's run the other way); expiring `kept` after 60 days like the window (exactly the summer it exists for).

### D-0755 · The tank's daily draw is measured for its season before its window changes

`draw_kwh_day` is the median of 60 days' windows (D-0741). In winter the inlet water is colder, so the same litres cost more energy to heat, and a 60-day median trails that change by weeks. Whether a shorter window tracks the season better, or only adds noise (a holiday week, guests), is a question for the reference house's recorder, not for a guess. SF.2 replays the tank's history at 21, 30 and 60 days and keeps the shortest window whose median moves less than 10 % day to day outside a change of season. It records the result here, and leaves 60 days if none does better. The holding draw already uses 14 days (`hold.HourOfDayMean`) and is not changed. Affects D10 §5.6, §9 29.
**Rejected:** modelling the inlet temperature (no sensor in the house reads it, and a seasonal table would be a guess); an exponentially weighted mean instead of a window (a constant nobody can check against the recorder, where a window is a number of days).

**Measured (SF.2, 14 Oct 2026).** The reference tank's long-term statistics, 17 Jun to 13 Oct 2026, give 119 whole days: the element's daily energy, and the three probes' daily means for the change in level. Standby was 150 W (D-0741) and the tank 300 L. The day-to-day movement of the median, outside the windows that hold the 29 Jun to 23 Jul holiday, was at most 37 % for 21 days (5.2 % at p95), 11 % for 30 days and 3 % for 60 days. By the rule above, 60 days stays. The same replay asked which median best predicted the next 14 days' draw. 21 days missed by 8.5 % on average, 30 days by 11.8 % and 60 days by 31 %. The holiday, three weeks of standby only, stayed in the 60-day median for two months: on 1 Sep it read 3.6 kWh against 5–6 drawn. The stability rule rewarded a window for not following the household. **So `draw_kwh_day` is the median of the last 21 days** (`DRAW_WINDOW_DAYS`), and the rule is the next fortnight's error, not the median's movement. The level comes from state history, which the reference recorder keeps for about ten days, so today every fit sees fewer than 21 days; the window governs a recorder that keeps more. Affects D10 §5.6, §9 29; `docs/appliances/water_heater.md`.

**The days away, and the steelman (14 Oct 2026).** The holiday, not the window, was the root of the 60-day figure. The tank's goal is never to run short at the least cost, and the costly miss is an underestimate, since a cold shower costs more than a few kWh bought too early. So each window was replayed again, counting the days it underestimated the next fortnight by more than 10 %, with and without the days away. A day away drew −0.2 to 0.3 kWh (25 days); every day at home drew 0.95 kWh or more. With the days away left in: 21 days 8.5 % (4 of 45 under, worst −13 %), 30 days 11.8 % (9, −27 %), 60 days 31 % (32, −65 %). With them left out: 21 days 8.5 % (4, −13 %), 30 days 12.8 % (7, −27 %), 60 days 10.5 % (11, −24 %), 14 days 14 % (8, −21 %). Back from the holiday the 21-day median read 0.3 kWh on 1 Aug and 1.9 kWh on 5 Aug against 5.6–5.8 drawn, so the tank would have been planned short for a week; with the days away left out it read 3.9 and 4.0. **So both changes:** 21 days, and a day under `AWAY_KWH`, the 0.3 kWh lower bound D10 already gives a draw, is left out while at least five days remain. A household that draws little every day keeps its own small figure, because then no day is dropped. While the household is away, presence and vacation mode already lower what the tank must hold; the draw is the figure for the days it is home.
**Rejected in the steelman:** 60 days with the days away left out (the steadiest, but 11 of 45 fortnights under by more than 10 % against 4, and it trails the inlet's seasonal change by weeks); 14 days (more fortnights under and the larger error: a single guest week moves it); a higher quantile than the median to lean against running short (21 days underestimates by more than 10 % in 4 of 45 fortnights and by 13 % at worst, which the tank's reserve and comfort floor absorb; a p60 would buy that margin every day of the year); the window chosen per house from its own replay (a fit that picks its own window from the data it is then gated on is a second fit with no gate).

### D-0756 · Every planned slot fits `min(max_w, headroom)`: a pause's recovery, a stretch's top-up, a cheapest hour

The reference house, 14 Oct 2026: the plan for 22:00 on the 15th showed ≈ 12.4 kWh against a 10 kWh/h target. Both heat pumps' `heat_capacitor` plans had put all of their pauses' energy into the 22:00–22:15 quarter, 4.71 and 2.50 kWh, ≈ 19 kW and ≈ 10 kW from a heat pump. Step 4 picked each pause's cheapest recovery slot independently and added `hold_s` to it with no cap, though §5.7 already bounded it by `spare_r`. The recovery row's envelope stayed `max_w`, so the loads below saw ordinary room and the EV planned 1.8 kWh into the same quarter. The same audit, a plugin that checked every slot of every plan in the strategy tests and the simulations, found two more: a stretch's top-up spread evenly with `kwh` above `max_w·h` (3.8 kW on a 960 W floor), and `cheapest_hours` planning `max_w` into slots with less headroom (7.4 kW into 3 kW). Now a pause's `hold_s` comes back in the cheapest slots that clear `min_saving`, each up to `spare_r`, and a pause that does not fit is not taken. A top-up is water-filled under `min(max_w, headroom)`: a price stretch whose top-up does not fit is not taken, and a capacity stretch plans what fits, leaving a floor that falls short to D6 (INV-1's exception). `cheapest_hours` treats a slot without room for `max_w` as it treats one above `max_price`. `run_once`'s "start now" when nothing fits stays as §5.6 has it. Affects D5 §5.4, §5.7, §9 39.
**Rejected:** clamping `kwh` in `build_plan` for every strategy (it hides the bug, the energy owed vanishes, and the store's planned level stays wrong); placing a pause's recovery through `plan_one` (§5.2's greedy has no notion of a slot already holding, and step 4's per-pair saving test would have to be rebuilt around it); a partial pause where the room covers part of `hold_s` (a setpoint pause is off, not part-off, so the draw it skips is the whole hold).

### D-0757 · The floor sensor is decided by placement; a dead input leaves the pool; captures read the registry files

Amends D-0748 and D-0750 as DP.3 built them. **The floor sensor.** D-0748's cross-check bound the temperature sensor whose value matched the climate's `current_temperature` in floor placement. That sensor is the climate's own reading, which D-0188 already binds as `TEMP_FLOOR` there, so the check added nothing. In both placement (A2F, an external sensor with a floor limit) the climate's reading is the air (zwave-js's device configuration for the Z-TRM2fx, parameter 2), and D-0188 had bound it as the floor all the same. Now floor placement binds the climate's reading, and both placement makes the device's temperature sensors a tie on `TEMP_FLOOR`. **Dead inputs.** The owner, 14 Oct 2026: of several temperature sensors, find the one with a proper value. A value alone only orders a tie, because two connected sensors both read 21-23 °C. A sensor the recorder shows unchanged for a day while a sibling moved is dead, though, and that is a fact, not a guess. `DeviceView.dead` drops such sensors from the pool. The flow fills it from the recorder (DP.4), since `last_changed` resets at every restart. **Captures.** The REST API has no registry, and a websocket client would end the tool's standard-library rule. So `--storage` reads `core.entity_registry` and `core.device_registry` from the `.storage` directory, read only, beside `GET /api/states`. The `unique_id` is not captured: its format is the integration's own (D-0748), and the Easee's and the ESPHome pump's carry MAC addresses. LAN and hardware addresses in any value are masked. The registry captures sit beside the old states-only fixtures, which still back their golden records. Affects D4 §5.9, §9 59; D9 §9 7; D8 §9 52.
**Rejected:** binding the plausible one of two temperature sensors (two connected sensors are both plausible); dropping a 0.0 °C sensor from the pool on its value (a cold store room reads 0 °C, and a restart has every sensor at its first report).


### D-0758 · The data points step as built: suggested values, hidden answers, the profile step only for a choice

DP.4's choices where D8 §5.2 was silent. **A found data point is a suggested value, not a default.** HA's form drops a cleared field and voluptuous puts a default back, so a found binding the household removes would return on submit. A wrong find (heat pump 1's nanoe-X switch as its relay) must be removable; a required one keeps its default. **The entity answers stay in the questionnaires, never rendered.** `power_entity`, `soc_entity`, `outdoor_entity`, `outlet_entity` and a tank's probes are filled from the bindings before `validate()` (`answers_from_bindings`), so `derive()`, the materialised parameters and every subentry stored before read them as they always did; removing them from eight questionnaires would change `derive()` for no behaviour. **A tank's sibling probes stay.** D-0741's name search still fills `TEMP_TOP` and `TEMP_BOTTOM` when the step left them unbound, as `nearby` bindings; a recommended need the step declined is not filled. **A required data point not found is a required field.** The frontend refuses an empty one before submit; `role_missing` remains for an entity the step cannot read. **A state word is not shown as a reading.** "charging" is the integration's word in its own language, so a found line names the entity and leaves the word out; a number is shown with its unit, scaled where the unit carries a factor ("0.1 °C"). **One nearby text.** `nearby()` returns an entity, not why, so the step says "suggested from outside the device" for both of D8's cases. **The match step is the profile's choice only**, shown when several profiles claim the device, and its sentence moves to the data points step. **Dead sensors** come from the recorder's last day in the flow only (`candidates.async_dead`); the tick's view never fills `dead`. Affects D8 §5.2, §9 52–55; D4 §6.
**Rejected:** dropping the entity questions from the questionnaires (a materialisation change for eight types with nothing to gain); a `vol.Optional` for a required miss so the step names it (the frontend's own refusal comes first and marks the field).

### D-0759 · `needs_review` says where to fix it; it runs on the entity registry too

A repair's fix flow is a `RepairsFlow`, which cannot open a config subentry's reconfigure flow: `device_missing` met the same limit (D-0419). So `needs_review_<load>` is not fixable from Repairs. It is a warning (HA has no info severity for an issue) whose description names the appliance and the data points and says to open the appliance's **Change setup**, which opens at the data points step (D-0753). It clears itself when the review finds nothing left: the data point bound, or declined. The review runs at startup after provisioning, once a day (`NEEDS_REVIEW_S`), and on a registry change touching a bound device. That is a device registry update, and also an entity registry create or update for an entity on that device, since enabling a disabled entity, the reference house's case, changes the entity registry and not the device's. Events that arrive together queue one review. It reads the device as the flow does, without the recorder's dead sensors, so a tie that includes a dead input can raise it. The household then sees the tie and picks. Affects D8 §5.9; D4 §8.
**Rejected:** a confirm-only fix flow that binds the found entity directly (it would bind behind the step that shows what each data point is for, and a tie has no single entity to bind); a persistent notification instead (D-0753's own rejection).

### D-0760 · Measured answers as built: two measurements, the question's own range, a reconfigure keeps its answers

DP.6's choices where D-0752 and D10 §5.6 were silent. **Two measurements.** The fits that answer a question (`hours_per_day`, a cycle's `energy_kwh` and `duration_min`, `phases`, `comfort_c`, and a switch's rating) run after the data points step and before the questions, since they need no answer (`recorder_fits.async_measure_answers`, keyed by question through `ANSWERED`). The fits that need answers, such as the store fits against a tank's litres or a floor's area, still run after the questions as D-0731 built them. A measured answer goes into the questionnaire as the answer, and the question is skipped. **A measured answer is one the question would take.** Each fit's bounds are D10's narrowed by the question's own `min` and `max`, so `validate()` never refuses a measurement. A cycle keeps D10's ±50 % of the question's default. **A switch's rating without an answer.** The nameplate fit takes "on" from the switch's own state history where the history has it, since there is no rating to take a tenth of. The battery stays excluded (EXCLUDED_TYPES, D-0215: its power is signed and its rating is the inverter's), and so does a cycle's `power_w`, which its derivation does not read. **A reconfigure keeps its answers.** A question answered before is not replaced by a measurement; a measurement fills only a gap. **"Written"** for the held setpoint is a record of powerplan's writes or a write context in the load's state (INV-27); a new appliance has neither. **`params_source`** is `measured`, `answered` (a question the form asked) or `typical`. `device` is left for a WP that reads a parameter off an entity. **The review names a missed gate** by the question's label in a translated sentence, not by the fit's English reason. Affects D4 §4.7, §6; D10 §5.6; D8 §5.2.
**Rejected:** measuring every fit after the questions and asking all of them pre-filled (the household would still be asked what the house already answered); the fit's reason string on the review (English in every language, D8 §5.15 R3).

### D-0761 · The outdoor temperature is the home's, and an appliance inherits it

The outdoor temperature was a data point per appliance: a heat pump bound its own, a floor heater found nothing in its room and asked nothing, and the runtime fell back to the weather entity only for history fits. The household setup now asks it once, as `outdoor` in the site's data, between presence and notifications. It is pre-filled by `candidates.outdoor`: the one outdoor sensor the appliances already bind, else the one temperature sensor whose id, name or area says outdoors, else `detect_weather_entity`. Two of a kind fall through to the next. **Inherited, never stored.** `device_from_subentry` adds the home's sensor to a load whose needs read `outdoor_temp` and which binds none, so changing the home's sensor changes it for every appliance; a device's own outdoor sensor (a heat pump's coil, D-0719) is kept. The data points step leaves the row out and lists it as from the home. A `weather.*` or `climate.*` entity is bound by its attribute (`temperature`, `current_temperature`), as the climate profile binds one, for the inherited binding and for a hand pick. **Repair.** A site without `outdoor` and an appliance that would read it raise `outdoor_missing`, fixable with one picker that writes the site's data; the reload binds it. Affects D8 §5.1, §5.9; D4 §4.7.

**Rejected:** binding the home's sensor into each load's subentry (a copy that a change of sensor would leave behind); re-walking the whole household flow from the repair (a dozen steps to answer one question); the weather entity alone (a sensor on the wall beats a forecast grid cell).


### D-0762 · A stored fit meets today's bounds where it is applied

On 14 Oct 2026 the reference house's TV-stua foil floor stood in eco from 12:15 to 22:00. D-0740 had bounded a foil's `coast_tau_h` at [2, 48] h and migrated the subentry back to the 10 h default, but the 03:17 daily fit had run on the old code and stored 382.7 h as passing under (5, 1000). The restart that loaded D-0740 restored that fit, and `_apply_fits` put it on the load: bounds were only checked when a fit was made (`resolve`, `keep`). At 382.7 h the coast from 23.5 to its band floor of 22.5 °C at 10 °C outdoors is 29.5 h; at 10 h it is 0.8 h, and the floor had fallen 1.1 K in 50 minutes that morning. Now `fit.in_force(fit, bounds)` returns the measured value only when the fit is applied *and* inside both its own bounds and the bounds the load's parameters put on it now (`bounds_for`, carried on the `FitSpec`); `Runtime._apply_fits` reads it at restore and after the daily run. A value outside goes back to the configured one. A gate constant changed with no bound still waits for the next 03:17. Affects D10 §5.6, §9 28, §11.

**Rejected:** waiting for the 03:17 run (it heals within a day, but every bound tightened in a release is ignored until then, which is this incident); a migration that deletes the one stored fit (this house only, and the next bound reopens it); refitting at every startup (ten days of history for every load at each restart, for the one case the bounds check misses).

### D-0763 · On `heat_capacitor`, a `mode` thermostat's eco setpoint is the pause's floor

A `mode` floor pauses by selecting its eco option, and its eco setpoint was the materialised `eco_setpoint_c` = comfort − 2 from setup. `heat_capacitor`'s band floor is `max(target − coast_k, floor)`, 1 K under comfort, so between the two only the coast model kept a pause inside INV-55. TV-stua's eco was 20.5 °C against a band floor of 22.5: the household had raised comfort from 22.5 to 23.5, and the copy never followed. Now `heat_capacitor.pause_floor_c(cfg)` = `max(comfort_c − coast_k, floor_c)`, `coast_k` from the schema's default where the subentry has none, and `generic_climate.provisions` writes it as the eco setpoint on that strategy; any other strategy keeps `eco_setpoint_c`. `Runtime._provision` reads the parameters with the knobs' values over the subentry's, and a landed provision whose wanted value has moved is checked again on the next 900 s run instead of after `PROVISION_REVERIFY_S`. A pause sized on a wrong `τ` now ends with the thermostat holding the band's floor: the plan loses its saving, the household keeps its floor. Affects D4 §5.9 (`provisions`), §6.1, §11.

**Rejected:** keeping comfort − 2 (deeper capacity sheds, one write ever; but INV-55 then rests on `τ` alone, which D-0762 showed can be stale); writing the slot's own `lo` at each pause (follows a schedule's lower target exactly, but it is the hot-path setpoint write the `MODE` kind exists to avoid, and comfort − `coast_k` is the highest `lo` the profile produces, so a lower target's pause only stops above its own floor); re-deriving `eco_setpoint_c` in a migration (a copy again, stale at the next comfort change).

### D-0764 · A run of pauses must save `min_saving` on an hour of the element at full power

`min_saving` judges a pause pair per kWh. A floor holding on 14 W clears it on any pause: under Norgespris (0.8779 by day, 0.7379 from 22:00) the house's bathroom and TV-stua floors paused 8 and 10 hours on 14 Oct 2026 to move 0.109 and 0.102 kWh into the night, 1.5 øre each. D-0724's gate passed both plans, since the little they moved moved 16 % cheaper. Now `_plan_pauses` gives back, recovery and all, each maximal run of pauses whose saving (`Σ hold·p` skipped less `Σ recovery·p` paid) is under `min_saving × (the run's time-weighted mean price) × max_w × 1 h` (`_PAUSE_MIN_H`). For those two floors the bar is 3.4 and 5.2 øre. It is priced in the household's currency, scales with the element, and adds no parameter. On the volatile test day (960 W, −5 °C) the 11 øre runs stay and the 0.3–2.6 øre ones go; the rest of that plan then earns 3.5 %, so D-0724 leaves it to its thermostat. Tests: D5 §9 32 and 33 run with D-0724's gate off, since they test one mechanism, and §9 33 at `coast_k` 1 K, since at 0.2 K every run is under 25 minutes. `test_26`'s "setpoint store that banks the night" never banked (its 0.9 % was one 3.5 h pause): it now asserts the pause is given back, and the entry/exit band test uses `min_saving` 1 %. Affects D5 §5.7 step 4, §9 32, §11.

**Rejected:** an absolute amount per pause (a currency default nobody can set for every market, and a knob the household cannot answer); one minimum on-time (900 s) at full power (the bathroom's 1.5 øre clears its 0.9 øre); pricing the kelvin-hours given up (a price for comfort no household has); raising D-0724's 4 % (judges the whole plan, and the pauses' 16 % per kWh is real).

### D-0765 · The home's outdoor temperature may be left empty when the house has none

D-0761 asked for the outdoor temperature as a required picker, pre-filled from what the house has. A home with no outdoor sensor and no weather entity had nothing to pre-fill and could not finish setup, and every flow test walking the household setup stopped there. Now the picker is optional when nothing is found; an empty answer stores no `outdoor`, and `outdoor_missing` asks once an appliance that reads it exists. The repair passes `required` to the same schema, since it exists to set the value. hassfest also requires a fixable issue's text on its fix flow's step, not at the issue's top level, so `outdoor_missing`'s description moved there and `SetOutdoorFlow` passes the issue's `{site}` and `{loads}`. Affects D8 §5.1, §5.9.

**Rejected:** skipping the step when nothing is found (the household never learns it can add one); requiring the weather integration (a dependency the home may not want).

### D-0766 · Heat is moved only across a price change, and a move is worth its timing alone

The shipped `heat_capacitor` (D-0727, D-0732) credited a price stretch with all the holding energy it skipped, and charged neither the re-heat after it nor the fill it could not fit (`_fit` was discarded). Under Norgespris (0.8779 by day, 0.7379 from 22:00) heat pump 1 claimed 3.44 NOK a day for being planned 1 K under target 16 h a day; its timing was worth about 0.36. The paused `heat-moves` branch (`169bf8b`, agreed with the owner on a prototype) set the goal this entry records. A store's energy moves only across a price *change*: it banks before a rise, coasts before a fall and buys back after, and holds comfort through a flat block. A move is valued on timing only, so the heat a store saves while below target earns nothing (D-0724); otherwise sitting at `lo` all day always wins. Heat pumps price a kWh of heat at `p / COP(outdoor of that hour)`. A `mode` lever skips whole slots and never banks. The household's `preheat` answer is read, and a pre-heat is judged at the hour it happens, not at plan time. How the moves are found is D-0767. Affects D5 §5.7, §6, §9 40–43.

**Rejected:** crediting the skipped holding (the 6× overstatement above); crediting the losses saved below target (it makes "sit at `lo`" the answer to every curve, a comfort loss the household did not ask for).

### D-0767 · A level planner finds the moves, exactly, for every store

The moves were found by hand-made searches: stretches and pause pairs on `main`, a greedy over move pairs on `heat-moves`. On 14 Oct 2026 both were measured against the exact optimum of the same one-node store (HiGHS, 13 synthetic 48 h price days, re-planned every 15 min as the runtime does).
- **`main`:** captured 27–55 % of the achievable saving with a 1–2 K bank, −3 to 16 % with pause only, and was up to 50 % dearer than the thermostat on a sawtooth day.
- **`heat-moves`:** captured 44–60 % on the slab but 10–37 % in rooms. It left the band in 73 of 312 runs (by up to 1.5 K; `main` did so once, by 0.1 K), and one plan took up to 2.2 s against D9 §5.1's 500 ms for 20 loads.

The losses came from the searches, not their numbers. A started stretch was forgotten at the next replan, and the bank was sized twice over. A pause was recovered at the next slot's price, not the cheap one it was priced in. Fixing the sizing alone made results worse, because the other rules leaned on the error. A store with linear losses and a price per slot is the textbook case for dynamic programming over its level. `core/strategies/levels.py` searches every reachable level at every slot, backwards from the horizon, in the actions the lever has: power steps for a switch or element, setpoints for a thermostat, comfort/eco for a `mode` device. The route it returns is optimal to the level grid, which costs about 1 % at 200 levels against the LP. It is also time-consistent: re-planned from the level reached, it finds the rest of the same route, so nothing is forgotten. It takes 3–14 ms per load in numpy on an i5-9500 (192 slots, 100–400 levels, 5–21 actions). `heat_capacitor` keeps its key, its parameters and D-0766's goal. `best_save` becomes the same planner with no bank and its `max_off_min` as a limit on the off-run (D5 §5.5). The battery follows in D-0768. Affects HLD §1.1, §1.2, §6.5; D5 §3, §5.5, §5.7, §5.14, §9 40–45, §10, §11; manifest `requirements` (numpy, which Home Assistant ships pinned).

**Rejected:**
- Patching the stretch rules (above: the fixes interact).
- Finishing `heat-moves`' greedy (still a search that guesses; band exits and a 2.2 s tail).
- HiGHS at runtime (most levers are on/off or two-step, which turns the LP into a MILP with a seconds-long tail, and a compiled wheel is then owed for every Python HA moves to).
- Plain Python without numpy (50–330 ms a load; a dozen heating loads break the budget).

### D-0768 · The battery plans on the level planner: trade, peak reserve and self-use in one plan

`arbitrage` paired the K cheapest charge slots with the K dearest discharge slots, regardless of the battery's size, and then executed them in time order. On a double-peak day it picked 81 pairs for a battery that holds 6–8 slots, so it discharged on the shoulders before each peak and not at it. It filled at +0.70 just before a negative night, and it never sold what was left without a cheaper pair. It captured a median 50–65 % of the exact optimum (0–100 %). `peak_shave` forced its reserve's charge into the cheapest slots of the whole horizon, after the peak as readily as before it, and let arbitrage spend the reserve. It left 1.1–8.0 kWh of an 8 kWh capacity deficit uncovered on 7 of 13 days. Now one level-planner route over the state of charge carries the whole battery:
- the import price for the house's import and the export price for its export, from the forecast baseline and surplus (D5 §2);
- the wear cost per kWh discharged (D-0769);
- a slot whose headroom is negative must be covered by discharge (`peak_shave`'s duty), so the reserve's charge lands before the peak by construction;
- the commands the row has (INV-30) as the actions;
- stored energy left at the horizon valued at the mean future import price × discharge efficiency.

`arbitrage` and `peak_shave` stay as keys. `peak_shave` is the same plan with the arbitrage terms switched off *(amended by D-0832: it is the same route with the duty; `arbitrage` has none; and by D-0837: the duty reads `Headroom.deficit_w`, the unclamped shortfall, since the clamped room never goes negative)*. Affects D5 §5.8, §6, §9 46–48, §11.

**Rejected:** repairing the pairing (it would need SoC-cycle-aware pairing, a min-cost-flow by another name); an LP per battery (the same answer at 10 ms, but a solver dependency and a binary per slot at negative prices).

### D-0769 · A battery's wear is a cost per kWh in the plan, from its chemistry and the currency

`threshold`, 0.05 per kWh in the site's currency, stood in for wear. In Norway that is 5 øre. HTW Berlin's warranty data price a cycled kWh at about 0.04 EUR for LFP (6 000 cycles or more) and 0.10–0.20 EUR for 2.4–3 MWh/kWh warranties ([HTW/aquu Stromspeicher-Inspektion 2026](https://solar.htw-berlin.de/wp-content/uploads/HTW-aquu-Stromspeicher-Inspektion-2026.pdf)). A wear cost set wrongly loses 30–50 % of the profit ([Kumtepeli et al. 2024](https://arxiv.org/pdf/2403.10617v1)), and one chosen for lifetime value earns 29 % more than one taken from the system's price ([Collath et al. 2023](https://opus4.kobv.de/opus4-hs-kempten/files/1891/ID1891_Increasing_the_lifetime_profitability.pdf)). `wear_cost` replaces `threshold`. It is a cost per kWh discharged inside D-0768's plan, not a gate after it. The default comes from the chemistry D4 §6.6 already asks: LFP 0.04 EUR, NMC 0.10 EUR per kWh, converted once at setup into the site's currency by a table in D4, and materialised (INV-66). It stays an Advanced override. `round_trip_eff` falls back to 0.80, not 0.85: HTW measured 63–78 % grid-to-load at a 200 W discharge. It is fitted from the battery's own energy counters once a fit passes (D10 §5.6). The charge ceiling stays 100 % for LFP, whose warranties set none, and becomes 90 % for NMC. Time at high charge ages both chemistries ([Zsoldos et al. 2024](https://www.julianehehl.de/voltaik/lfp-studie.pdf) for LFP; Wikner 2018 for NMC), and NMC's warranties are the shorter. Affects D4 §6.6, D5 §5.8, §6, D10 §5.6.

**Rejected:**
- Keeping a fixed margin (wrong by 10× in NOK or SEK, and a gate after the plan can't trade the wear against a better hour).
- Asking the household for the battery's price (a question few can answer, and the warranty already prices it).
- Scaling the wear cost down when the battery cycles far less than its warranty allows (sound, but not until a year of cycles is measured; deferred).

### D-0770 · Every strategy is measured against the best plan on a catalogue of price days

D5 §9 1 and 2 compared `deadline_fill` with brute force. Nothing compared a store's plan with what was possible, which is how D-0767's and D-0768's gaps went unseen through three redesigns. D9 §5.17 adds a catalogue of 13 price days of 48 h each:
- flat, and flat with ±0.1 % noise;
- Norgespris day/night, and a three-step time of use;
- a winter double peak, a solar dip below zero, and a negative night;
- a volatile day, and one spike on a flat day;
- rising and falling, a 15-minute sawtooth, and the repo's NO3 day.

An exact optimiser (HiGHS through `highspy`, a test-only dependency) solves each load's own problem on each day. The test runs each strategy as the runtime does, re-planned every 15 minutes, and asserts per strategy and day:
- never dearer than its hands-off reference;
- never outside its band or deadline;
- at least the captured share recorded in `tests/optimality/baseline.json`, a ratchet like the benchmark's.

The targets for the level planner are ≥ 90 % on every day. The exact strategies (`deadline_fill`, `cheapest_hours`, `run_once`) must match the optimum. Affects D9 §5.14, §5.17, §9 17; `CONTRIBUTING.md`'s path map.

**Rejected:** measuring only on the reference benchmark (one house and one year, whose spot months are one curve shape; and an optimum over its two-node simulators would measure the model's mismatch, not the search); a hand-made LP per test (the catalogue is cheaper to keep honest in one place).

### D-0771 · `deadline_fill` judges a flat day over its own window, and `run_once` prices what it places

`deadline_fill` asked `is_flat` of the local day of `now`. A flat evening with a deadline in tomorrow's structured night filled in time order from now: on the probe, 20 kWh by 07:00 cost 16.00 against the optimum's 9.58 NOK (+67 %). It now asks it of the slots between now and the deadline. `run_once` ranked starts by sampling each of its ten segments at the segment's start, but placed the energy by overlap. When `duration / 10` is not a multiple of the slot, the start it chose was not the cheapest for what it ran: 15 of 234 cases, worst 1.8 %. It now ranks by the energy each slot receives. Affects D5 §5.2, §5.6, §9 49, 50.

**Rejected:** dropping the flat-day rule (INV-32 needs it); a finer segment grid for `run_once` (still sampled).

### D-0772 · Lowering comfort when nobody notices is the household's choice, not a default

`follow_presence` ("save when nobody is home": 3 K below target while away) was on by default for heating. It stays, but is **off** for a new load (owner, 14 Oct 2026). The 3 K is inside the 2–3 K the evidence finds unnoticed in an empty home ([DTU thermostat overrides](https://orbit.dtu.dk/en/publications/a-data-driven-study-of-thermostat-overrides-during-demand-respons/), [EQUINOX](https://octopus.energy/blog/EQUINOX-heat-pump-trial-24-25-FAQs/)). A second opt-in, `night_setback` ("save while asleep"), lowers the target by `night_delta` 1 K during the site's quiet hours, which the household already sets for notifications (D8 §2, default 22:00–07:00), and returns it by their end. The return is an ordinary step-up deadline (D4 §5.8), so the room is back at comfort when the night ends. Both are target moves, clamped to the floor, which never moves (INV-55). A load with `follow_presence` on keeps it: the switch is the household's from setup on (INV-66). Affects D4 §5.8, §6.1, §6.4, §6.5; D8 §5.16; D5 §9 13.

**Rejected:**
- On by default (the owner wants comfort lowered only where asked).
- Migrating existing loads to off (INV-66: an entity's state is the household's).
- Widening the planner's band at night instead of moving the target (a timing-only plan, D-0766, would rarely use it, and the household expects a setback to save the heat).
- A bedtime question (quiet hours already say when the house sleeps).
- 1.5 K at night (the comfort research's upper figure; 1 K is the cautious default, and the household can raise it).

### D-0773 · A heat pump pre-heats when the hour pays for its lost efficiency, and its curve follows the heating type

Pre-heating a heat pump was allowed only at or below 5 °C outdoors (`preheat_max_outdoor_c`, from effektstyring). No source supports it, and frost losses peak inside the band it allows (about −5 to +3 °C). In Norway, price-based heat-pump control saved nothing at the spreads of the time ([Clauß et al. 2019](https://ideas.repec.org/a/eee/appene/v237y2019icp500-518.html)). By Carnot, raising the supply 1–2 K costs 2–6 % of COP, and a pre-heat hour 3–5 K colder costs 8–13 % more. Now the level planner prices heat at `p / COP(outdoor of that hour)`, with COP × 0.85 between −5 and +3 °C for defrost (an estimate from the defrost literature's ≤ 20 % hourly loss; the review names it). A bank is taken only where the route still wins. The household's `preheat` answer stays off by default; where it is on, each hour decides. `preheat_max_outdoor_c` stays as an optional cap, default none. The air-to-water curve is within 6–9 % of the radiator case and understates a floor-heating system by 17–29 % between −7 and +7 °C. D4 derives it from the heating type the questionnaire asks: COP = 0.35 × Carnot at a supply of 28 + 0.25·(20 − T_out) °C for floor heating, and 35 + 0.5·(20 − T_out), capped at 55 °C, for radiators. 0.35 is conservative against a NIBE F2120 data point at 0.42. The air-to-air and ground-source curves stay. Heat pumps are planned in blocks of at least an hour, since they take 0.5–1.5 h to respond. Affects D4 §6.4, D5 §5.7, §9 44.

**Rejected:**
- Keeping the 5 °C cap (unsourced, and it allows exactly the frost band).
- Pre-heat on by default for heat pumps (Clauß 2019 finds no saving at Norwegian spreads; a household on a volatile tariff turns it on, and then each hour decides).
- A measured COP (no heat meter; deferred to a heat-metered pump).

### D-0774 · `min_saving` is the margin above what the plan already counts

`min_saving` (10 %, from node-red-contrib-power-saver) asked each move to beat its price by 10 %. That was right for a screed floor at τ 40–60 h, where a 4 h bank loses about 7 %. It is too little for a heat pump, whose banked kWh also loses COP, or for a light room, which loses 20 % or more at τ 20 h ([Reynders et al. 2017](https://ideas.repec.org/a/eee/appene/v198y2017icp192-202.html): over 90 % storage efficiency for floor-heated dwellings, 66–85 % with radiators). In the level planner, the loss and the COP are in the route itself. `min_saving` is now only the margin a move must clear *beyond* them, against model error. The default is 0.03, and the key and its Advanced override stay. A load stored at 0.10 keeps it (INV-66), which under the new meaning is a stricter margin. *Re-derive* writes 0.03. D-0764's rule (a run of moves must save `min_saving` on an hour of the element at full power) and D-0724's gate (4 % / 6 %, judged ex ante; INV-68 forbids judging it on the ledger's savings) stay. Affects D5 §5.7, §6, §9 41.

**Rejected:** deriving a per-load percentage from `τ` and the COP ratio (right for a rule that does not model the losses; double-counted in a planner that does); keeping 0.10 as the margin (it refuses the 5–10 % moves a screed floor earns on a spot day).

### D-0775 · Comfort and floor limits from the standards

D4 §6.1's defaults came from the reference house and from trade practice. Against the standards:
- **Bedroom floor:** the 17 °C floor is under the WHO's 18 °C cold-season minimum and EN 16798-1's lowest bedroom class ([REHVA](https://www.rehva.eu/rehva-journal/chapter/european-standardisation-on-thermal-environment)). It becomes 18 °C.
- **Floor coverings:**
  - Vinyl and carpet at 28 °C have no source; they become 27 °C, like wood and laminate ([Boen 2025](https://boen.com/media/bo1ctauh/bo_leggeanvisning_2-lags-parkett_n-f_no_2025.pdf)).
  - Tile stays 30 °C in a bathroom, where EN 1264 allows room temperature + 9 K, and becomes 29 °C elsewhere, EN 1264's limit for occupied zones.
- **Setpoint rate:** the limit stays 1 K/h downward (ASHRAE 55 allows 2.2 K/h; depth matters more than rate, Kolarik 2007). It becomes 2 K/h upward, since warmth is judged by where it ends ([Favero et al. 2021](https://www.sintef.no/en/publications/publication/1922431)).
- **Unchanged:** the coast band (1 K, EN 16798-1 Category I), the bank band, eco = comfort − 2 K and the heat pump's 21 °C ± 1 K are supported.

Affects D4 §6.1, D5 §5.7 (`max_rate_k_per_h` is the downward rate), §9 42.

**Rejected:**
- A bank expressed as an absolute ceiling (23–24 °C) rather than a step (supported, but it changes a parameter's meaning for a small gain; v1.x).
- 26–28 °C bathroom comfort on a floor sensor (the house's 24 °C is a measured preference).

### D-0776 · An EV is paused only once it is known to resume

In ElaadNL's lab, 14–17 % of car models failed to resume after a 20-minute pause and 29–33 % after 6 hours ([Brinkel et al. 2024, Nature Communications](https://www.nature.com/articles/s41467-024-48477-w)). A car that does not resume misses its departure, the one failure a household always notices. D4's `ev` type keeps a latch per load, `resumes ∈ {unknown, yes, no}`. After each resume the charger must draw power within 120 s. Once it does, the latch is `yes`. If it does not, the latch is `no`, the load's reason says so, and `deadline_at_risk` fires if the deadline is near. Unless the latch is `yes`:
- D5 plans the session as one run, gaps raised to `min_w`;
- D6's `plan_stop_ok` is false, so the car is held at 6 A instead of stopped.

A budget stop (`blunt`) still stops it (INV-1). A car that resumes is still held to at most 4 planned pauses per session (an inference from the same study's start-stop failures). Charging efficiency is fitted per phase count and current band, since a 1-phase 6 A session loses 13–24 % against 5–13 % at 3-phase 10–16 A ([Reick et al. 2021](https://arbor.bfh.ch/bitstreams/67fb6c67-ed54-4535-a0fb-f43b55a2a3f5/download), ADAC). `deadline_fill` prices each slot's band at `p / η(power)`, so slow charging is chosen only where it is enough cheaper. The 80 % charge-to and 20 % floor stay. D4 §6.2 has no car database, so chemistry is not guessed. Affects D4 §5.11, §6.2; D5 §5.2, §9 51; D6 §5.3, §9 34; D10 §5.6, §9 31.

**Rejected:**
- Pausing freely (the stranded car).
- Never pausing (a car that resumes gives up the price gaps for nothing).
- A per-model list (no car database, and it would go stale).

### D-0777 · A switching budget per device type

The 60 s replan limit (D5 §8) caps replans, not starts. A relay rated for 100 000 resistive switchings ([Finder S40](https://cdn.findernet.com/app/uploads/S40EN.pdf)) at its 900 s minimum on and off can switch 48 times a day, which uses up its rating in 5.7 years. Compressor makers allow 4–12 starts an hour ([Bitzer](https://bitzer.de/shared_media/html/kt-420/en-GB/242642187242698891.html), [Copeland](https://media.copeland.com/0cfb235b-7155-4885-b009-b16b0107a750/AGL_AC_ST_ZRKRE_E_Rev02_FULL.pdf)). The level planner counts planned starts and gives back the least valuable moves past:
- 24 a day for a relay or element (11 years at full rated current);
- one change an hour for a heat pump (D-0773's blocks, inside the 3 an hour the compressor data allows);
- 4 pauses a session for an EV (D-0776).

The device's own minimum on and off times (D4 §6) stay. Affects D4 §6, D5 §5.14, §9 45.

**Rejected:** a cost per start (no evidence prices one); counting the allocator's switchings too (D6's ladder must be free to protect the ceiling, INV-1).

### D-0778 · Fit bounds and fallbacks from the evidence

The fits are kept; their bounds and the values used before a fit passes change.
- **A foil's `coast_tau_h`:** bounded to [2, 48] h (D-0740). A foil room on an *air* sensor coasts on the building's mass, about 44–65 h in a TEK10 house, so good fits were refused. The bound now follows the sensor: [5, 500] h on an air sensor, [0.3, 6] h on a floor sensor over a floating floor.
- **The slab and room upper bound:** tightened from 1 000 h to 500 h.
- **The room-to-outdoor loss coefficient:** bounded to [0.3, 5] W/K per m² of floor. The old floor of 0.5 refused TEK17 and passive houses. D10's two-node rule for slabs stays.
- **`RoomStore`'s fallback mass:** 0.03 kWh/K per m³ was ISO 13790's *heavy* class (260 kJ/m²K at 2.5 m), though D4 called it light timber. It becomes the *light* class, 0.012 kWh/K per m³ (110 kJ/m²K) ([ISO 13790 classes](https://simulationresearch.lbl.gov/modelica/releases/latest/help/Buildings_ThermalZones_ISO13790_Data.html)).
- **A battery's round-trip efficiency:** fitted from its AC energy counters over windows where the state of charge returns to its start (D-0769).

Affects D4 §5.7, D10 §5.6, §9 30, 32.

**Rejected:**
- A two-node fit for floor sensors (needed, but it wants coasts of 6 h or more on a floor sensor the house has; v1.x).
- `τ` per outdoor band (still deferred, D10 §10).

### D-0779 · The water heater's numbers stay

The evidence offered several changes to the water heater:
- a 55 °C floor where the tank holds 45 °C (Helsedirektoratet asks for 55 °C at the heater's outlet);
- 60–65 °C day to day where it charges to 75 °C (about 2.3–3.2 kWh a week saved, with a weekly cycle then owed);
- a reserve from the measured largest hour;
- a lead from the element's power.

The owner keeps the tank's numbers as they are (14 Oct 2026). 75 °C nightly is what lets the tank pasteurise itself (D-0742). The 45 °C floor is a shed level for the capacity axis, not a delivery temperature. The reserve and the lead were measured against the reference house's draws (D-0743). Affects nothing.

**Rejected:** the four changes above, recorded so the next pass need not re-open them.

### D-0780 · What the catalogue runs, and what it calls hands-off

D-0770 left the harness's own choices open; the code forced these (`tests/optimality/harness.py`, D9 §5.17):
- **The site context is the shipped one**, with D-0724's worth-it gate on. The scratch benchmark's headline numbers had it off; its gate-on column is what this baseline reproduces.
- **Hands-off** is the thermostat at the target for a thermal store, the idle battery for `arbitrage`, a battery that charges to full at once and covers a deficit when it comes for `peak_shave` (an idle one costs nothing and would make covering a deficit "dearer"), the first four hours of each day for `cheapest_hours`, charging at once for `deadline_fill` (a 17:00 plug-in), pressing the button at 12:00 for `run_once`, and a tank refilled to 75 °C every slot for `hot_water`.
- **A plan that cannot cover its deadline hands the load to the allocator**, which draws the rest at full power (D5 §8): the block variant's last slot is otherwise left short.
- **`run_once` is costed at the start the plan first asks for**: the machine runs its own programme from there. The plan's later slots for a block under way are the rest of that programme since D-0811; before it they slid a quarter hour at every replan, which is why the harness did not read them.
- **`hot_water`'s optimum is the LP**, not the 30-minute MILP: the loop executes a slot's planned fraction of the element's energy, and the MILP is not a bound on that (shares reached 140 %).
- **Stored energy at the end** is valued at the day's mean price: a kelvin of a thermal store at `C` kWh, a battery's kWh at the discharge efficiency, a tank's level in element kWh.
- **"Saves under 1 %"** has a floor of 0.01 in the site's currency, for hands-off costs of zero (an idle battery).
- **A band breach** is more than 0.1 K outside `[lo, hi]`.

Affects D9 §5.17.

### D-0785 · The night reaches a target profile through the load's parameters, in the site's zone

`TargetProfile.night` is the site's quiet hours (D4 §5.8), but `profile_from_params` sees only a load's parameters, and the engine rebuilds the profile from them when a comfort knob moves (`_apply_load_knobs`). So `Runtime.night_params` puts `night_start`, `night_end` and `night_zone` (the site's zone, `ZoneInfo` key) into each load's parameters when it is built from its subentry, from the site's `quiet_hours` or D8 §2's 22:00–07:00. They are never stored in the subentry (INV-66: a changed quiet hour reaches every load on the next reload). `TargetProfile` gains `zone` (default UTC) because the night is a local clock and `target(t)` takes an aware instant. `deadlines()` adds the night's edges to the schedule's own changes, since a constant schedule never changes; only a step-up is a deadline. `night_delta` is a derived parameter (1.0), not a question or an entity: D4 §4.4 names the field, D-0772 lets the household raise it, and nothing in the surface asks for it yet.

**Rejected:** a `night` argument threaded through `profile_from_params` and the engine (a second path for what the parameters already carry); asking a bedtime (D-0772).

### D-0786 · The radiator and the heat pump share the bedroom floor's 18 °C

`radiator` takes `ROOM_DEFAULTS` from `floor_heating`, so D-0775's bedroom floor (17 → 18 °C) moves a radiator's floor and its vacation level (floor + 1) too. The heat pump does not use the table and is unchanged in its numbers. Every thermal type's `DERIVATION_VERSION` is bumped for the `follow_presence` default; the floor's and the radiator's also for the floor numbers.

### D-0790 · How the resume latch is watched

D-0776 says a charger must draw within 120 s of a resume. The code needed five more choices:
- **A pause is the charger held back after the session has drawn** (`BLOCKED_W` or `status = charging`, with the charger granted). A car that was never started in this session is a first start, not a resume, so a plug-in held for the plan's first slot judges nothing.
- **Only `unknown` is watched.** `yes` stays and `no` waits for the household. Powerplan pauses an unknown car only for a budget stop (D6 §5.3), so `yes` comes from the first of those the car survives.
- **The button clears any value, not only `no`.** A car swapped for another, or updated, has a `yes` that no longer means anything.
- **Judged only while connected, not done and readable.** An unplug, a finished session or a link loss drops the watch without a verdict.
- **At risk means the departure is within 12 hours.** A car latched `no` with its departure inside `RESUME_RISK_WINDOW` sends `deadline_at_risk` once, on the edge. The plan itself is no longer what decides (D6 holds it at 6 A), so the plan's own coverage says nothing.

`LoadView.resumes` is `yes` for a load whose type keeps no latch, so D6's `plan_stop_ok ∧= resumes is yes` never holds one back. Affects D4 §5.11, D6 §5.3, §9 34.

### D-0791 · How a car's efficiency prices a slot

D-0776 prices each slot's band at `p / η(power)`. The plan keeps three simplifications:
- **A slot is ranked at its cap**, `min(max_w, headroom)`, read through the band that power falls in. The slot's reported price stays `p`. A car with no fitted band has one η everywhere, and the ranking is the old one.
- **`required_kwh` keeps the session-wide `charge_eff`.** The sum over bands is not known before the slots are chosen, and the difference is under the fit's own noise.
- **Closing a gap** (no latch `yes`, or more than 4 pauses) raises the cheapest gap, by `rank × min_w` energy, to `min_w`, then gives back the dearest energy to the requirement: a slot inside a run only down to its floor, a run's end to nothing, so no gap reopens. A gap with a slot the car cannot run in (headroom under `min_w`) stays, since the ceiling outranks the plan (INV-1).

The band fits are six `FitKey`s (`charge_efficiency_<1p|3p>_<6_9|10_15|16>`), published like the other fits; the load's parameter is `charge_eff_<phases>p_<band>`, applied only when the fit passed its gate. No storage or entry version changes: both new `LoadState` fields and parameters are optional. Affects D5 §5.2, D10 §5.6, §9 31.

### D-0795 · What "a foil's sensor" and "a room's floor" mean to the fit

D-0778 bounds a foil's `coast_tau_h` by its sensor and a room's loss coefficient per m² of floor. The code needed three choices:
- **The sensor is the series the fit reads, not the `sensor` answer.** `bounds_for(params, reads_floor_probe=…)` takes it from the caller: the setup measurement reads the floor probe when the answer is `floor` and one is bound; the daily fit reads it only for a `SlabStore`. A foil is a `RoomStore`, so its daily fit reads the air and is bounded [5, 500] h; only the setup measurement of a floor-sensor foil meets [0.3, 6] h. Reading the floor probe in the daily fit too is a separate change (the room's mass would then describe the wrong series).
- **A room's floor area is `area_m2`, else `volume_m3 / 2.5`** (the height every room derivation uses). The room's bounds are written per fit through `LoadHistory.bounds`; a slab keeps [0.5, 50] W/K per m² of its own area.
- **Migration 7 keeps D-0740's [2, 48] h as its own constant.** It corrected a stored value on the day; a foil on an air sensor with 52 h is valid now but was a room's number then, and a tau it moved to the default stays there until the next fit.

`DERIVATION_VERSION` rises for the heat pump (3 → 4: its derived `coast_tau_h` follows the mass, 107.1 h → 42.9 h in the golden) and for floor heating (4 → 5: a room-store floor's `kwh_per_k`). Affects D10 §5.6, D4 §5.7.

### D-0796 · The catalogue's room re-recorded for its lighter mass

BP.8 moved `RoomStore`'s fallback mass from 0.03 to 0.012 kWh/K per m³ (D-0778), and the catalogue's 40 m³ room is built on that fallback. Its physics changed under the baseline: the same thermostat costs less, and the stretch-and-pause `heat_capacitor` captures less of a lighter room, which loses a bank faster. 47 room entries of `tests/optimality/baseline.json` moved, all `room40`, none elsewhere, and seven room runs are now dearer than the thermostat and one leaves its band (19.67 °C under a 20 °C floor, `bank1`, +5 °C, solar dip). They join the `xfail` set BP.3 removes. The ratchet moved down only because the model under it changed, not the search. Affects `tests/optimality/`.

**Rejected:** pinning the catalogue's room to the old 0.03 (it would measure a store the product no longer builds).

### D-0800 · The catalogue measures the search on D-0766's objective, with the rate limits, and with D-0724's gate off

BP.1's oracle priced a thermal store in real money from the target back to the target. That optimum "saves" by letting the room stay cold: on the flat day it saved 3–4 % (room40 at −10 °C, slab57 at +5 °C) where D-0766 and D5 §9 3 and 40 say a flat day is all HOLD, and a ratchet of 90 % on it could only be met by sitting at `lo` all day, a comfort the household did not ask for. It also ignored D-0775's setpoint rates (1 K/h down, 2 K/h up), which a 40 m³ room at −10 °C hits every slot, since it cools 2.6 K/h by itself. And D5 §5.9a's gate (4 %/6 %) hands a plan off on a day whose optimum saves 1–4 %, which the catalogue would score as 0. Now:
- the oracle charges back, at each slot's price, the heat saved by sitting under the target (`p · UA · max(0, target − mean T) · h`; a MILP for the slots where the price is negative, since the credit then is concave);
- it keeps the temperature within 0.25 K down and 0.5 K up per quarter hour;
- the harness charges ours and hands-off the same way, and plans with `worth_share = None` (the gate is D5 §9 26);
- `best_save` runs at `min_saving` 0.03, the level planner's margin; its own default of 0.10 gives up the small runs an optimum counts, by design (D-0774).

What the old real-money oracle said, for the record, with this planner (bank 1 K, pre-merge stores, both outdoor temperatures): `heat_capacitor` captured a median 76 % of the real-money optimum and fell under 90 % on 49 of 78 runs (3 stores × 2 temperatures × 13 days), 0 % on every flat day; `best_save` a median 79 %, under 90 % on 48 of 74 runs where the optimum saves 1 %, 0 % on every flat day. On D-0800's objective the same stores score in `tests/optimality/baseline.json`, recorded in the same change. Affects D9 §5.17.

**Rejected:** dropping the charge-back from the planner so it earns the way the old oracle did (it makes sitting at `lo` the answer to every curve, D-0766); leaving the rate limits out of the oracle (a 90 % target that no setpoint route can reach).

### D-0801 · `min_saving` is the margin a run of moves must clear on the heat it moves

D5 §5.7 said a route is kept "where it beats holding the target by `min_saving` of the heating's cost". Read over the horizon that is a bar on the whole plan's heating, and it moves with the horizon: the catalogue's closed loop sees a horizon that shortens by a quarter hour each step, and on day two a true 1.8 % saving was refused as under 3 %. A model errs in proportion to the heat it moves, so the margin is taken of that. A run of moves (consecutive slots where the route's level or draw differs from holding the target) must save `min_saving` × the run's mean price × `max(C · the largest level difference, max_w · 1 h)`: the second term is D-0764's bar, unchanged. A run already under way when the plan is made (the store is off its target at the start) is not judged: its start is sunk, and stopping it recovers at the price it was waiting out, which is the forgetting D-0767 removes. A run that fails is pinned to the reference action and the search is run again, at most 4 times; if a thermostat holding the target would itself leave the band, the route is not optional and nothing is judged. Affects D5 §5.7, §9 41.

**Rejected:** the whole-plan share over the horizon (above); a share of the run's own holding energy (a six-hour hold at the floor dwarfed the heat it moved).

### D-0802 · A bank in progress is not "still above target"

D-0767's "a room still above target at the pre-heat hour is not banked" is for heat that is not the plan's: sun, a fireplace. Applied to a slab the plan itself is banking, it capped the ceiling at the target in the first slot and made the plan flip between bank and hold at every re-plan (the setpoint in force, 24.6, was outside the band, 24.0). The check is skipped when the previous plan has the device above target now. Affects D5 §5.7.

### D-0803 · Capacity, headroom and `best_save`'s limits inside the search

- **A peak window** (D-0732): the store may draw only what brings it back to `lo`, and a kWh drawn there ranks 10 times the dearest price dearer. The search then warms before and coasts through (a store at 24 °C with `lo` 23 °C and a 3 h window at τ 60 h is at 24.3 when the window opens), where a hard cap at the holding draw let it draw all through the window and bank nothing. A slot where the headroom is under the holding draw draws at most the headroom, which makes the same bank by physics.
- **`best_save`** takes `coast_k` 1.0 K (the schema has no such field), and its off-run and on-run limits are met after the search: a slot ending a too-long off-run, or lengthening a too-short on-run, is pinned to *keep* (the holding draw at the level it is at), and the search is run again, at most 4 times; if a limit still breaks, the plan holds. A slot is off where the route draws under half of what holding its level would.
- **Without a coast model or an outdoor temperature** `heat_capacitor` plans its step-ups only (D-0734) and `best_save` keeps its rule.

Affects D5 §5.5, §5.7.

### D-0804 · The actions, the setpoint written, and what the search costs

- **Actions.** A setpoint lever tries the setpoints 0.1 K apart from the level the slot would coast to up to what its rate allows, plus the band's ceiling, the reference (the target), *keep* (hold where it is) and standing still. A `mode` lever tries comfort and eco; a switch tries 0, 25, 50, 75 and 100 % of its power, the reference and *keep*.
- **The setpoint written is the level the slot ends at.** A setpoint that the room does not reach in a slot draws what reaching it takes, which the end level already says. Writing the end level makes the setpoint rate limit and the level rate limit the same, so the forward pass, which keeps the setpoint within its rate of the one in force, loses nothing against the backward pass. Writing the asked-for setpoint lost 1.2 NOK of 114 on the sawtooth day (room40, −10 °C).
- **Speed.** 3–14 ms a load was the first prototype's, a bare store. The heating planner measured about 45 ms a load for 192 slots at first (150 levels, 13 actions) and 0.6 s for 12 heating loads. The forward pass in plain floats (one numpy call is about as dear as 15 float operations at one level), the held route in floats, the setpoint columns built from the coast level, and a pinned slot that takes the reference exactly as the held route does (it did not, so a run was flagged again and again until the plan fell back to holding) brought it to about 25 ms a load: 0.3 s of CPU for twelve, 0.38 s at worst over 33 cycles. A coarser grid (0.03 K, 0.04 K) saves nothing, the cost being per call, and loses 1–3 % of the share, so it stays 0.02 K. The plan runs in an executor (D-0815).

Affects D5 §5.7, §5.14.

### D-0805 · Bands are widened to what the actions can reach

A store measured under its band, a step-up it cannot reach in time, and a target that has just been lowered all make a band no route can satisfy. `relaxed()` widens each slot's band: the floor to what full power reaches from the start, the ceiling to what the highest level the old band allowed falls to by itself in the slot. Without the second, a schedule's 24 → 21 °C step at 09:00 made every level above 22 °C infeasible and the whole plan fell back to holding. Step-ups are lower bounds on the level at the start of their slot, and the slots since the target last was that high may be raised to it (a fill asks for its target outright); the last stretch before it is not a modulation, so the rate limit leaves it out. Affects D5 §5.7, §5.14.

### D-0806 · Equal routes go to the one that moves the level least

D5 §5.14's tie order was the reference, then the lower draw. On a rising night the lower draw was to coast and boost in turn, which writes a setpoint every quarter hour for no saving. Within a tolerance of a tenth of a grid step's worth of heat (the interpolation's own error) ties now go to the reference, then to the action that moves the level least, then to the lower draw. Affects D5 §5.14.

### D-0807 · The site walk is held to the ratchet and not to a promise

R16 asked the catalogue to name what plan-in-priority-order costs against a joint plan. `tests/optimality/test_site.py` walks a 57.5 m² floor, the 300 L tank and a 30 kWh EV under 5, 7 and 10 kW per slot on the 13 days and compares them with one LP for the three. A day it is dearer than hands-off, or leaves a load short, is an `xfail` naming R16; its share is a ratchet like any other. A joint step stays the `optimizer` slot's, and INV-33 the owner's. Measured (15 Oct 2026): the walk captures 0.81, 0.88 and 0.89 of the joint plan at 5, 7 and 10 kW on the worst day, the 15-minute sawtooth, and above 0.92 on the others. Affects D9 §5.17, PLAN R16.

### D-0808 · `numpy` is a dependency, unpinned

`numpy` is in the manifest's `requirements` and the project's dependencies without a version: Home Assistant ships it pinned, and the integration uses `numpy.typing` and plain array arithmetic only. Affects D5 §5.14.

### D-0809 · The switching budget BP.3 keeps is the relay's

D-0777 gives three budgets. BP.3 holds a switch lever's planned starts to 24 a day (`levels.STARTS_PER_DAY`); the heat pump's one setpoint change an hour (`HEAT_PUMP_CHANGES_PER_HOUR`) is BP.4's with its by-the-hour pricing, and the EV's four pauses were BP.7's. The constants are tested together (D4 §9 70). A start is a slot that draws after a planned-idle slot the thermostat would have drawn in; past 24 in a day the least valuable run of moves is pinned to the reference and the search is run again. Affects D4 §6, D5 §5.14.

### D-0810 · `cheapest_hours` reads the hours already run from the plan in force

The strategy ranked "the N cheapest slots of what is left of the day" and had no memory, so every 15-minute replan bought N hours again; a 4 h/day pump ran 16-96 quarter-hours a day closed loop (the catalogue, D-0780). The code forced three choices:
- **The source is the plan in force.** `LoadView` has no measured on-time and the runtime plumbing for one is a WP of its own; the previous plan's slots of today's local day that end before the window starts, and that were on, count as run. A load that was shed in one of them is counted as run all the same; the next day starts from nothing either way.
- **The history is carried.** A plan is built from `now`'s slot, so it prepends the previous plan's slots of today that lie behind the window, and the next replan reads them in turn. They stay in `planned_kwh` and `cost_estimate`: the plan is today's plan. A restart, or a plan from another strategy, forgets them and the day's hours are bought again once.
- **Consecutive is one run a day.** A run under way (the slot just behind the window was on) continues from the first slot of the window for the hours it still owes, and a cheaper run later is not a second one; a run that has ended is the day's. A run the price cap or the headroom cut short is not topped up.

**Rejected:** a measured on-time on `LoadView` (the same answer with more plumbing, and the catalogue could not exercise it); a counter in `LoadState` (a second source of truth for what the plan already says).

Affects D5 §5.4, §9 52.

### D-0811 · A cycle under way keeps its start in the plan

`run_once` read a running cycle's start back from the previous plan's first active slot. A plan begins at `now`'s slot, so after the first replan that slot was no longer the cycle's start and the start slid a quarter hour at every replan, with the planned energy of the running cycle sliding with it (INV-59 says a started block does not move). `Plan.started_at` carries the start: set while a block is under way, read back by the next replan, which keeps it. A plan the hysteresis keeps is the old plan itself and still holds its first slot, so both paths give the same start.

Affects D5 §5.6, §9 53.

### D-0812 · A flat window takes its threshold from its own mean

D-0771 judges flatness over the slots from now to the deadline (or the horizon). `HysteresisPolicy.flat_threshold` is defined per local day, so `deadline_fill` applies the same rule to the window: spread under `max(fraction_of_spread × the window's time-weighted mean, floor_major)`. A window with no slots is flat. The stale doubling does not apply, as for the day form (D1 §5.7).

Affects D5 §5.2, §9 49.

### D-0813 · `run_once` ranks with the energy it plans

`_cost(start)` sums each slot's price over the energy `_energy_by_slot` places in it, the function that builds the plan's slots, so the ranking and the plan cannot disagree (D-0771, §9 50). The slot lookup is a bisect, since a candidate is now costed over the slots it touches and not over ten price points.

Affects D5 §5.6.

### D-0814 · The catalogue runs in the `core` job

D9 §5.17 says the catalogue runs in CI on every PR, but no job named `tests/optimality`: `core` names its directories, `scenarios` runs `tests/scenarios`. A step in `core` runs `pytest tests/optimality -m optimality`; it is the job that already has the dependencies and the fast half of the suite's workers, and the `scenarios` job is the longest on the path. `highspy` is in the dev group and the lock.

Affects D9 §5.17.

### D-0815 · The plan runs in an executor, one at a time, and waiting triggers are one

`Runtime.run_plan` called `Engine.plan` on the event loop. The level planner (D-0767) takes about 30 ms a heating load, and the reference house's twelve loops plan in about 0.3 s of CPU a cycle: HA's loop would stall for that every quarter hour and on every trigger. `Engine.plan` is pure over frozen state and inputs, so it now runs in an executor job on a snapshot, and its result is applied on the loop under the lock. The lock keeps one plan in flight per site; a trigger counts the plans asked for, and a plan that began after a trigger was asked for answers it (D7 §5.2). Four triggers at once are two plans. D9 §5.1's 500 ms now guards the executor job; `tests/perf/plan_budget.py` adds twelve heating loads on `heat_capacitor` over a double-peak day, and `tests/runtime/test_plan_in_executor.py` the thread, the coalescing and the plan that is not swallowed. The search's speed also came from plain-float arithmetic for the forward pass, one scalar step per slot where arrays only added their overhead (a plan with twelve loads fell from 0.6 s to 0.3 s). Affects D7 §5.2, D9 §5.1.

**Rejected:** a worker thread per load (the lock and the result must stay one); dropping a trigger that arrives while a plan runs (a price that landed after the inputs were read would wait for the next quarter hour); a smaller grid to save time (the cost is per call, not per element: 0.04 K was no faster and lost 1–3 % of the share).

### D-0816 · What the catalogue values at the end of the day, and at what margin it plans

Three accounting choices that make the catalogue measure the search, found by running it (BP.3, 15 Oct 2026):
- **The day is followed by its own mean.** The closed loop re-plans through the last hours with a horizon that shrinks to nothing, which the runtime never sees. `curve_of(..., beyond=mean)` appends 48 h at the day's mean price, so the planner always sees a full horizon.
- **Heat left in the store at the end is worth the mean price, above the last target as below it** (D-0778: "a kelvin of a thermal store at `C` kWh"). The loop bills ours and hands-off that way and the oracle's end level is a variable valued the same. The planner's terminal value is the same line, `mean · C · (target − level)`, where D5 §5.14 had it 0 above the last target; with the one-sided value a plan that banked for the days beyond the horizon was billed for the bank. Without the extension and the credit the oracle bought heat at the cheap end of a falling day and was credited for it at the mean, which no strategy that cannot see past the day can do (shares 0.39–0.72 on falling and rising days).
- **The catalogue plans at `min_saving` 0.** The shipped margins, 0.03 and `best_save`'s 0.10, give up small runs on purpose (D-0774), and D-0764's floor, the margin on one hour of the element at full power, is 3 % of 4 kWh for a 4 kW element on a 0.48 kWh/K room, more than most of that room's runs save. At the shipped margins the shares are, for `heat_capacitor`: slabs with a bank 74–100 % (median 99.4), pause only 91–100 %, the light room 0–100 % (0 on the two-level day, whose runs are all under the bar); for `best_save`: 0–100 % (median 95), 0 on days whose runs are under 10 %. Never dearer than the thermostat in any of the 312 runs, at either margin. `POWERPLAN_OPTIMALITY_MARGIN=default` measures them as shipped.

The setpoint is written as the route's level in steps of 0.05 K (0.1 K cost the small days a tenth of their saving), kept inside the band and within the rate of the one in force. A deadband on small rises and merging a run of slots into one write were tried to save writes and both took the plan off its route (a rise held back leaves the next slot's coast without the heat it counted on; the band was left by up to 0.24 K), so neither is in. What keeps a stale plan from leaving the band instead: the inputs digest carries the level to 0.05 K and how far two idle slots stay over the floor, and a coast that ends within 0.1 K of the floor may draw what holds it where a cap of zero would not (INV-55). The spring scenario's check of writes per 10 minutes allows two, because the runner plays the transition hour twice (02:xx+01:00 and 03:xx+02:00 are the same UTC instants) and a loop that writes in it writes in both passes.

The planner's tie tolerance was also cut from a tenth of a grid step's worth of heat to 0.01 % of it: summed over 192 slots the larger one cost 0.19 NOK of 7 on a falling day. The tolerance is for float noise. Affects D5 §5.14, D9 §5.17.

**Rejected:** a one-sided end value in the planner and the oracle (a plan that banks for what follows the horizon is then billed for it); `beyond` = the last price (the sawtooth's last slot is its dearest, and 12 sawtooth runs fell under 90 %); measuring only at the shipped margins (it scores the margin, which tests 32 and 41 already do).

### D-0817 · The route may draw what the unit can, not what D6 reserves

A heat pump's `Demand.max_w` is its reservation: the measured draw plus a margin. A unit idling at 25 W reserves 35 W, and a route that banks within that cap can never bank: after the first coast through a peak window the room sat at the band's edge for the next day (the `us_srp_demand_cooling` scenario, 19 Aug). `plan_route` raises `max_w` to the load's nameplate before it builds the model. The cooling test now compares the mean draw per hour before and in the window and not the energy of four hours against six: the planner banks as late as the price allows and spends the band's one kelvin before the window ends, so the window's last two hours are held (BP.3, 15 Oct 2026).

**Why `heat_pump.demand()` still says the reservation (15 Oct 2026).** Raising `Demand.max_w` to the nameplate at the source was tried and is not safe, because D6 reads that one number for four things and only the first wants the nameplate:
- the grant ceiling of a load whose comfort is violated (`allocator.py`, `min(demand.max_w, cap)`): wants the nameplate;
- `unconstrained_ask_w` (`allocation/report.py`), the figure D11 records its counterfactual against: an idling pump would ask for 3 kW it has not drawn in a year;
- a zone's heat demand in watts (`constraints/zone.py`, `_demand`), which decides whether a source needs a top-up beside it: an idling pump would read as a 3 kW demand to place, and the zone's choice between sources would change;
- what a pump with no vote reserves for the loads below it (`strategies/base.py`, `_reserved_by`) and the window forecast of what it will take (`engine.py`, `_urgent_kwh`): the nameplate for as long as `required_kwh` takes, where the measured draw is what D4 §5.14 specifies.
D4 §9 18i (`test_18i_an_inverter_at_twenty_watts_does_not_reserve_three_kilowatts`) pins the reservation and would fail. D6's own reservation for a thermostatic load (`allocation/reserved.py`) does not read `Demand.max_w` at all (`min(nameplate, measured + grant_margin_w)`), so the pump's number is a grant ask and a forecast, not what D6 holds back. The root fix is a second field on `Demand` for the draw the unit can make (D4's `Demand`, D6's four readers, D5 §4), which is a design change to D4 and D6 and belongs to its own WP; until then the planner reads the nameplate it already has on `LoadView.nameplate_w`, which is what the unit can draw, and nothing else changes.

**Rejected:** `max_w = nameplate` in `heat_pump.demand()` (the four readers above); `max(max_w, nameplate)` in `LoadView` (it moves the allocator's input with the planner's).

### D-0818 · A setpoint is planned and written in the steps the device takes

BP.3 wrote the route's level in steps of 0.05 K, and the route moves a little every slot while it coasts: the smoke tier went from 1 859 writes to 4 604 (January 3 789; each floor loop 85-94 a day, where the planner it replaced wrote 7-10). A thermostat takes its setpoint in whole steps (`target_temp_step`: 0.1 K on a generic thermostat, 0.5 K on the ESPHome pump, none on the Z-TRM, where Home Assistant's own card steps by 0.5 K), so most of those writes asked for a number the device turned into the one it had. Now:
- **The step is the device's.** `SetpointCfg.step_k` (0.05 K for a kind with none, the tank's); a floor, a radiator and a heat pump read `setpoint_step_k` from the load, which `runtime.load_from_subentry` fills from the SETPOINT binding's `step` in powerplan's unit (`step × scale`), else 0.5 K (`DEFAULT_STEP_K`). `Setpoint.quantise` rounds the plan's delta to it, so a setpoint finer than the device's is never written.
- **The search plans in it** (D5 §5.7). The actions of a `SETPOINT` lever are the target and whole steps from it, from the nearest one above the coast level up to the band's ceiling and what full power reaches; the band's edges are moved in to the step below and above; the rate limit is in whole steps and at least one (a 0.5 K thermostat moves a step a slot: 0.25 K a slot is not a move it has). A view built without a step plans in 0.05 K, which keeps the catalogue's rates exact.
- **The writing follows the route** (`_setpoints`). A slot that heats writes the step at or above the level it ends at, which the search chose from the same steps. A run of slots that stand still writes one step at or below the lowest level the room reaches in it, and the setpoint in force is kept while it is up to 0.2 K under that or within half a step over it (a thermostat holding a step the room dips a quarter kelvin under draws the same energy and is told nothing). Before this a store coasting a kelvin was written at every 0.05 K it fell.
- **A floor is told at most every 20 minutes** (`command_interval_s` 600 → 1 200 s; derivation 5 → 6): a slab's time constant is hours, the plan still re-cuts every quarter hour, and what the gate holds back is mostly dither at the band's edge (the simulated thermostat's swing is a full kelvin below the setpoint, so the measured floor dips under `lo` while it waits, the planner orders a recovery, and the next plan reverses it). Urgent writes (a shed, a restore) are not held. 30 minutes held back a plan-driven lowering long enough that `phase3_cold_evening` went over its target once (a window of 6.6 kWh against 5.8); 15 and 20 minutes do not.

Smoke tier, writes per device per day over the fortnight (January alone in brackets), first cut → now: floor loops 45-58 (85-94) → 12-14 (21-24); bedroom radiators 16-18 (23-26) → 17-18 (24-25); heat pump 5.0 (8.9) → 4.0 (6.0); the EV, sauna, tank and dishwasher are other strategies' and do not move (the planner before BP.3 wrote 6-9 (7-9) a day on a floor loop). Total 4 604 → 1 898 against 1 859 before the level planner (+2.1 %). The 20-minute interval alone is 375 of January's writes (1 790 → 1 415) for 1.2 NOK of the week's savings (223.0 → 221.8); at 30 minutes it was 585 for 0.4 NOK, and the scenario above. January's savings are 221.8 NOK against 217.9 before BP.3's planner and 225.8 for the first cut.

**Rejected:** a deadband on small rises and merging runs of slots into one write (D-0816: both took the plan off its route); a 0.5 K step for every device with no entity step in the kind itself (the tank's setpoint is its own business, D-0203); holding the setpoint at the target while the room coasts above it (D-0802: a setpoint above target is how the next plan knows a bank is in progress); a write limiter in the gate for every kind (a thermostat's 10 minutes is right for a panel heater). Affects D4 §5.4, §6.1, §9 71; D5 §5.7, §5.14, §9 54.

### D-0819 · Comfort is judged against the target: the store coasts half a kelvin by default

The level planner uses all of the band it is given. The first January run after BP.3 (smoke tier, time-weighted floor-sensor temperature against the comfort target; `comfort_violation_min` counts only the floor and read 0 throughout) put the reference house colder than the planner it replaced:

| January | main | before BP.3 | BP.3 as first cut | now |
|---|---|---|---|---|
| heat pump, mean K under target | +0.45 | -0.23 | -0.63 | -0.23 |
| heat pump, minutes under target - 0.5 K | 619 | 276 | 5 946 | 130 |
| floor loops (5), mean K under target | -0.08 to -0.18 | -0.10 to -0.15 | -0.23 to -0.33 | +0.08 to -0.02 |
| floor loops, minutes under target - 0.5 K | 3 750-3 878 | 3 573-3 788 | 4 854-5 168 | 3 776-3 908 |
| savings, NOK (week) | 219.1 | 217.9 | 225.8 | 221.8 |

(October is unchanged: the rooms never come near the band.) The cause is design, not a defect: D5 §5.7's band lets a store coast `coast_k` = 1 K below its target, and D-0766 charges the heat that saves back so that sitting low earns nothing by itself; but a route that pays for a long coast through an evening peak still spends the whole kelvin there - with a floor thermostat's swing that is 1 to 1.9 K under what the household asked for through the evening, and for the pump 59 % of the time at least half a kelvin under. The old pause was short. The owner asked for no noticeable loss against the target, so the default band is half of EN 16798-1 Category I: `coast_k` 0.5 K (`heat_capacitor.COAST_K`), the heat pump's derived `coast_k` is the band or 0.5 K, whichever is less (derivation 4 → 5), and the eco setpoint provisioned on a thermostat, which is comfort - `coast_k`, is 23.5 °C for a 24 °C comfort. `bank_k` is unchanged, so the store still warms a kelvin ahead of a rise. A household can raise `coast_k` and get the deeper coast; an appliance already set up with `coast_k` 1 (the pump) keeps it until **Re-derive**, a floor or radiator reads the default live. `best_save` keeps its 1 K: its pause is bounded by `max_off_min`. The catalogue plans at `coast_k` 1.0 as before. Affects D4 §6.1, D5 §6, §9 56.

**Rejected:** a price on every kelvin under target inside the search (the oracle would have to carry the same term, and its number has no source: what a kelvin is worth depends on the store's size, and a single price either never lets a big store coast or always does); a lower floor only for the pump (the floors showed the same on the evening peak); judging the comfort by `comfort_violation_min` (it reads the floor, which no plan went under).

### D-0820 · The search grid is laid on the setpoint lattice

`room40/bank1/-10/tou3` captured 0.872 closed loop with its open-loop plan at the optimum. On a flat 1.20 peak every route from the band's floor to the floor costs the same (a level below target costs `Σ q·C·ΔL`, which telescopes), and the planner chose a boost-and-coast sawtooth, 20.2 → 20.7 → 20.2 over three slots, over the straight descent, 0.005 NOK dearer in the model. The cause is the interpolation: the value function is piecewise linear with bends at the band's floor and at each price change, linear interpolation is exact between grid points where it is linear and wrong by the bend where it is not, and the actions ended at `coast + 0.1·j`, which are off the grid whatever its step: an action that ends off the grid looked cheaper than one that ends on it, by the bend. Re-planned from the level the boost reached, the next plan inherited it as a setpoint in force and committed slots, and rate-limited its way down. Now the grid is laid with the target as one of its points and a step that divides the lever's (`solve(anchor=…)`, `_grid_step`), so the levels a thermostat's setpoints reach are grid points. The same case captures 0.985 (the test `test_a_room_at_minus_ten_does_not_boost_and_coast_through_a_flat_peak` holds 0.97); the other 311 runs are re-recorded below. A larger tie tolerance (a tenth of a grid step's worth of heat, D-0806) also removes the sawtooth and costs 0.19 NOK of 7 on a falling day; the alignment costs nothing.

### D-0821 · A cycle committed to keeps its start while the room holds what its programme draws

17 Jan in the smoke tier: the dishwasher's committed 02:45 slot flipped under unchanged inputs (`commitment_breaks` 0 → 1, zero tolerance). Its ready-by (16 Jan 07:00) was already behind it, so D5 §5.9's first rule (an expired plan is replaced) took every new plan, and `run_once` searched for the cheapest start from scratch at every replan; with no start that fits the 2 kW nameplate before the deadline it takes the earliest one that does, and that start moved by a quarter hour whenever the room the loads above it left moved by a few watts. The loops are planned above the dishwasher (INV-33 plans the highest priority number first) and a level planner's loop re-plans its draw from the measured level at every cycle, where the planner it replaced held a level for hours: the dishwasher's room wiggled, and the engine's own `unfit` check, which asks only whether the room holds the watts the plan reserves (the programme's 0.3 kW), did not call it a re-cut. Now `run_once` keeps a start that begins within `COMMIT_MIN` of now while the room still holds the programme's draw in each slot it touches (the engine's test, not the nameplate); when it does not, the engine replaces the plan and counts it as forced (`refit`). A start further ahead is free to move. INV-59's half for a cycle under way is D-0811. The break is 0 in the fortnight; before the change the same run had 1. Affects D5 §5.6, §9 55.

### D-0822 · October's energy fell by a quarter because a sauna stopped running

BP.3's smoke run read 916.3 kWh against 1 000.8, October 308.6 against 411.08. Per load (`nordic_detached`, 5-11 Oct, kWh): the sauna 105.4 → 3.0; the EV 52.5 → 55.5; the heat pump 21.7 → 21.9; the five floor loops 67.9 → 67.3; the bedroom radiators 12.1 → 12.3; the tank 56.8 → 56.7. Nothing else moved, and the rooms were not colder (October mean K under target, against the build before BP.3: pump -0.10 both, loops +0.13 to +0.22 against +0.15 to +0.19). The sauna is `on call`: the household lights it and the controller only sheds and restores it (D4 §6.7), and `GenericSwitch.demand` keeps wanting it while `shed_active`. The Saturday session (19:00-20:30 on the 10th) is shed by the capacity ladder at the top of the hour, and a shed that is still active when the household ends the session is restored: the controller closes the relay again, and the sim's stove draws 3-4 kWh an hour until the span ends (28 hours, 102 kWh) in the baseline and in the build before BP.3. Whether that restore happens depends on whether the ladder shed it in the minutes before the session ended; the new loops' draws moved that, and the sauna was not restored. With the changes of D-0818 to D-0821 the same restore happens again (sauna 105.2 kWh, October 409.2 against 411.08 in the baseline) - the October figure is a coin the sauna tosses, not a property of the planner. It is a defect of its own (a sauna that comes on by itself after the household switched it off), and it is left to its own work package; the baseline is re-recorded at 409.2 with the sauna in it, not at 308.6. D-0817's `max_w` is unchanged.

### D-0825 · The heating type is an Advanced answer of the heat pump, and radiators are its default

D-0773 derives the air-to-water curve from the heating type, and the heat pump's questionnaire asked none. The house has no answer to borrow: the floor and radiator types are appliances of their own, and a room's emitters are not linked to the pump (D4 §5.15 is v1.x). So the pump gets one question, *Heating system* (`heating`: radiators · floor heating), under Advanced, read only by an air-to-water pump and left at its default for the other two.
- **Default radiators.** It gives the lower curve (2.03 at −7 °C against 2.58), within 6–9 % of the table it replaces, so a household that never opens Advanced loses nothing it had; a floor answered as radiators plans on a cautious COP, and radiators answered as a floor would plan on one that is not there.
- **Materialised.** `stores/cop.py` `a2w_curve(heating)` draws 0.35 × Carnot at the supply of D-0773 at −20, −15, −10, −7, −5, 0, 2, 7, 10 and 15 °C, EN 14511's rating points among them, so the curve at −7, +2 and +7 is the formula's to the second decimal and linear between. `DEFAULT_COP_CURVES["a2w"]` is the radiator curve. The curve stays an Advanced answer the household can edit (INV-65), and a typed one wins over the derived.
- **Stored pumps.** `DERIVATION_VERSION` 5 → 6; a pump already set up keeps the curve in its subentry (INV-66). No migration: the old table is within 6–9 % of the radiator case, and a household that wants the new curve re-derives.
- **Defrost.** The strategy gets `defrost` with the curve: true for air-to-air and air-to-water, false for ground-source, which has no outdoor coil. A pump stored without it is read as true (every stored pump has a coil but the ground-source ones, which are the smallest part). The × 0.85 is `stores/cop.py` `defrost_factor`, applied in `heat_capacitor._hour_cop`, from −5 to +3 °C inclusive.

**Rejected:** asking nothing and reading the type from the pump's flow temperature (not every pump reports it); a first-class question outside Advanced (a question most households answer "I don't know"); floor heating as the default (an overestimate of COP is the failure that costs money). Affects D4 §6.4, §9 66; D5 §5.7.

### D-0826 · A heat pump is planned in clock-hour blocks, and the route is written one setpoint to a block

D-0777's "one change an hour" was pinned in the first attempt by giving the least valuable run of moves back to the thermostat wherever two changes were less than an hour apart. It cannot work: a route over quarter-hour slots changes its setpoint every slot or two (a bank is a ramp, a coast a descent), and each pin took a whole run, so after four rounds the plan fell back to holding the target and the catalogue captured 0 % on every day it was tried on (the one day measured without the limit captured 99 %). The limit is a property of the lever, not a defect of a route to repair.

Now `heat_capacitor` cuts a heat pump's route in blocks (`_in_blocks`):
- **Price.** Every quarter hour of a clock hour is priced at the hour's mean (`_price_by_block`; the slots left of it, for the hour under way). A pump takes 0.5–1.5 h to respond and cannot follow a price inside an hour, and a search that is shown the quarters finds ties inside the hour and breaks them arbitrarily (a heat-up in the last quarter, then a descent) which no one setpoint can follow.
- **Setpoint.** The search runs as for any store. Each block is then written with the one setpoint, a step from the target, that costs least as the thermostat will run the block, plus what the search values the level it ends at (`Route.values`, the backward pass's own value function; `Route.value_at`). A tie keeps the setpoint in force, then takes the highest. The block is costed in the same arithmetic as `_hold` (`_slot_cost`, `_thermostat`), so what the plan says is what the pump will do.
- **Tried first: track the level the route ends the block at, then the area between the two levels.** Both lose. The first holds a room 0.4 K warm all hour because the route heats in the hour's last quarter (dearer than the thermostat on a rising day); the second follows the arbitrary shape inside the hour and captured 46–58 % on three days. Valuing the end level with the search's own value function is the one that is right by construction.
- **A block under way** keeps the setpoint it began with (it was changed at the block's start); one that begins at the first slot is free. A step-up's fill and a block whose target moves are free of the rate limit and of the one-block rule's hold, since a deadline outranks a budget. The rate limit is judged over the block's hours.
- **Not a repair.** `_repairs` is unchanged; the committed slots, the pins and the run bar work on the quarter-hour route as before.

**Rejected:** pinning runs (above); a solver over blocks with the setpoint as the action (exact, but every consumer of the route is slot-indexed: pins, runs, committed slots, the fill windows; the block cut reuses all of them); a minimum dwell in the gate (the gate would then refuse a move the plan counted on). Affects D5 §5.7, §9 44; D4 §6.4.

### D-0827 · `preheat_max_outdoor_c` has no default

The 5 °C cap had no source and allowed exactly the frost band (D-0773). The question is a number with an empty default: a new pump has no cap, `derive()` writes `None` into the subentry and into the strategy's parameters, and an empty answer is none. `preheat` stays off, so a new pump banks nothing until the household turns it on, and then each hour decides by the price against the COP it loses. A pump stored with 5.0 keeps it (INV-66); its cap is the household's to clear. The question is marked `derived_default` only so that D4 §9 15b's rule (every question has a default, or is derived, or is optional by nature) lets an empty number through; the flow shows nothing for it. Affects D4 §6.4, §9 66.

### D-0828 · The catalogue's heat pump cases are billed by the hour, and what they capture

`tests/optimality/test_heat_pump.py`: a 100 m³ room that gives 4 kW of heat (100 W/K, τ 12 h), banking 1 K and coasting 0.5 K with `preheat` on, air-to-air and air-to-water under floor heating, at +5 and −10 °C, on the 13 days. The strategy gets the pump's curve and `defrost`; the bill is `price / (COP(T_out) × defrost)`, for ours, for hands-off and for the optimum alike.
- **Hourly prices.** A pump changes its setpoint once an hour, so the bill and the optimum use each hour's mean price (`ThermalCase.bill`). With the quarter-hour price the optimum, an LP over the level, saves 9 % on the 15-minute sawtooth by switching every quarter, which D-0777 forbids; the best plan *for a pump* is the best plan over hours. The strategy still sees the quarters and averages them itself.
- **The two curves give the same shares.** The outdoor temperature is constant over a run, so the COP scales every price by the same number and the share does not move; the cases differ only in the bill. What the COP changes between hours is tested in D5 §9 44, with a day and a night at different temperatures.
- **Captured** (30 of the 52 runs are days where the optimum saves 1 %): at least 93.4 % on all 30 (a2a and a2w, +5 and −10 °C); never dearer than the thermostat; never out of band. The ratchets are in `baseline.json` (52 entries, `heat_pump/…`).
- **`min_saving`** is 0 here, as for every thermal case (D-0816). At the shipped 0.03 the catalogue captures 41–98 % at +5 °C and 83–99 % at −10 °C: the margin gives up the runs a 1 K bank on a 4 kW pump cannot clear (D-0764's one hour of the element at full power).

Affects D9 §5.17.

### D-0829 · What the route draws is heat watts, and the first block of a plan is held

Two things BP.4 found and left.
- **Heat watts against electric watts.** The level planner's `cap` and `draw` are the heat the store receives; `heat_price` is `p / COP`, so a kWh of heat costs the right money, but `Demand.max_w` (the nameplate, D-0817) caps the heat, and the `envelope_w` and `kwh` a plan publishes are the route's heat draw, where D6 reads electric watts. A pump at COP 3 can deliver 3 × its nameplate in heat and draws 1/3 of the route's figure; the plan is therefore conservative about what a bank can reach and generous about what the envelope allows. It is the same for the floor loops at COP 1 and wrong only for a pump; the correction (heat cap = electric cap × COP of the hour; envelope and `kwh` ÷ COP) is a change to what D6 reserves and to the benchmark's pump rows, and is left to a work package of its own.
- **The first block of a plan.** A plan made inside a block keeps the setpoint in force until the block ends (D-0826), so a bank the new inputs ask for starts at the next hour, up to 45 minutes late. The runtime does not tell the planner when the last change was written, and a second change inside the hour is what the budget forbids; the cost is the lateness, not a wear.

Affects D5 §5.7, D6 §5.3 (the reservation).

### D-0830 · The wear cost is converted by a table of rates in the battery type, and written to every stored battery at minor 9

D-0769 converts 0.04 / 0.10 EUR "at the country module's rate", and no country module has a rate. `core/loads/types/battery.py` now carries `WEAR_EUR_PER_KWH` and `PER_EUR`, the units of each currency one euro buys, rounded from the ECB reference rates for the thirteen currencies the country modules price in (NOK 11.5, SEK 11.0, DKK 7.46, GBP 0.87, USD 1.15 ...). `wear_cost_in(chemistry, currency)` rounds to the third decimal: LFP 0.46 NOK, NMC 1.15 NOK (D5 §9 48 said 0.45; with one rate the two cannot both round as written, and 11.5 gives NMC's exactly). It is read once at setup (`QCtx.currency`, the site's price currency, else Home Assistant's) and materialised (INV-66): a rate that moves later changes no battery. A currency not in the table keeps the euro figure; the household can set it under Advanced. `wear_cost` and `max_soc` are `derived_default` questions (blank takes the chemistry's: 0.04 / 0.10 EUR, 100 / 90 %), `DERIVATION_VERSION` 3, and `can_charge` joins the strategy parameters.

Config entry minor 9 (`ENTRY_MINOR_BATTERY_WEAR`, next free: BP.4, BP.6, BP.7, BP.8 and `bp/integration` are all at 8) runs `migrate_battery_wear` on every battery subentry: a `threshold` still at 0.05 is dropped and replaced by the chemistry's wear cost in the site's currency; any other `threshold` is kept as `wear_cost`; a battery with no `threshold` gets the chemistry's. A battery keeps its `max_soc`: only a new NMC battery gets the 90 % ceiling. Affects D4 §6.6, §9 67.

**Rejected:** a `rate` field on every `CountryModule` (thirteen modules touched for one number that is not a tax); the live rate (a battery whose wear cost changes with the krone breaks INV-66).

### D-0831 · The battery's route as built

`core/strategies/battery.py` is one `levels.solve` over the stored kWh between `reserve_soc` and `max_soc`, on a grid of 0.5 % of the usable capacity.
- **Actions per slot:** self-use (`None`, the reference), a hold (not with `can_hold = False`), the explicit charge powers (not without `can_charge`, and up to the surplus alone without `allow_grid_charge`) and the explicit discharge powers (not without `can_discharge`), in the 100 W step of the inverter, thinned to at most 20 a side (300 W on 5 kW) plus the limit, the surplus left, in a duty slot the exact deficit and, for a row without self-use, the house's own load. A command asks for up to its watts; a battery full or at its reserve delivers less.
- **Efficiency:** `η_c = η_d = √round_trip_eff` (0.80 until fitted, D-0834), not the store's 0.95s, which D6 and D11 go on using.
- **The house:** a slot with surplus left is a house exporting it; one without is a house importing D10's baseline, and where none is offered (0, which D10 answers while the profile warms up) it imports more than the battery can deliver, and with no forecasts at all a discharge is priced the same but nothing is modelled to move. Self-use serves that load, so a discharge displaces `p_in` and, on a site with forecasts, a `None` slot **drains the battery** in the plan: the plan has to hold (`0`) whatever it means to keep for a dearer hour, as the inverter would otherwise spend it (D5 §9 28). With a baseline, what the battery delivers beyond it is exported at `p_out`, never above `p_in`, and only up to `export_limit_w`. A hold lets only the sun in. A row without the inverter's self-use (`self_use` false, a bare number) has nothing in a `None` slot: every charge and discharge is a command, and the house's own load is one.
- **Cost of a slot:** import at `p_in` less export at `p_out`, plus `wear_cost` per kWh delivered, plus `GRID_RANK` per kWh of the duty (negative headroom, up to the inverter, `peak_shave` only) not covered **by a command**: self-use serves the house, and nothing guarantees it will serve a peak.
- **The end:** a stored kWh is worth `max(0, mean future p_in - wear_cost) × η_d`. D-0768 said the mean times `η_d`, which makes a flat day a tie between self-use and a hold only before wear; a kWh kept is delivered later and wears then, so with the wear taken off a flat day is a tie and self-use wins it (D5 §9 29).
- **What is published:** each command as the battery will deliver it from the level the route reaches (a charge into a full battery is a hold, or `None` without `HOLD`), and `None` for self-use, except the sun that self-use banks, which is published as the charge it is when a later command depends on it or when it earns more than the export it forgoes (a stored kWh worth more than `p_out`): the loads below then see that surplus taken (INV-33; D5 §9 19, 21, 29). A plan costs 35-40 ms on 192 slots.

**Rejected:** the hold as the reference (a flat day would never self-use); publishing every self-use charge as a charge (D5 §9 29: a flat plan is all `None`); counting self-use as covering the duty (a peak is not left to the inverter's goodwill).

### D-0832 · `peak_shave` keeps the ceiling, `arbitrage` does not, and neither flattens its prices

D-0768 flattens the price terms of `peak_shave` to their mean. It was built that way first, in two forms, and removed:
- **Flattening both ways** leaves nothing to charge for at the cheapest hour.
- **Flattening only what a discharge displaces** (charge at the slot's price) leaked: the route sold at the mean and bought back at 0.45 through the cheap hours, a discharge and a charge in alternate slots (`double_peak/eff95`: ours 2.82 against hands-off 1.90, share -0.09; `rising` -0.09). Commanding a discharge only in the duty slots stopped the cycling, and the catalogue read 0.96-1.00 on its own optimum. It also left a default battery (`peak_shave` is the type's default) that **never discharges**: no price peak is worth keeping a charge for, and the duty is dormant in the field (D-0835). `pv_battery_self_consumption` (2 kWh discharged expected, 0.06 given), `pv_battery_peak_shave_winter` and the four `battery_holds_for_peak` runs, all passing on `bp/integration`, failed on that.

So the two strategies are one route and differ in one term, as they did before D-0768: `peak_shave` has the duty (D5 §5.8: negative headroom is covered by commanded discharge, charged for before) and `arbitrage` does not. D5 §9 47's "trades nothing outside the duty" does not hold and is rewritten: `peak_shave` covers the duty, and trades as `arbitrage` does with what is left. The owner accepted this reasoning: flattening is a change to `_stage`'s `money` for the discharge side and to the end value, and is not made. D5 §5.8 and §9 47 say what the code does. Affects D5 §5.8, §9 47.

### D-0833 · How the battery oracle changed

The oracle priced no wear and valued the end at the mean: against a route that pays `wear_cost`, `arbitrage` was measured dearer than doing nothing on `eff80/sawtooth`. Now:
- the MILP pays `model.wear` on every kWh delivered (0.45 NOK, an LFP battery on a NOK site) and values the energy kept at `max(0, mean - wear) × η_d` (D-0831); the harness bills ours and hands-off the same wear and the same end value;
- the harness hands the strategy the battery's own `round_trip_eff` (η²) as a fit would, and plans on the day followed by its own mean (`curve_of(..., beyond=mean)`, D-0816), so the end value is the one the loop is billed, not that of a horizon shrinking to nothing (with the shrinking horizon `arbitrage` read 0.09 on `falling` and 0.0 on `two_level` for that reason alone).

The BP.5 xfails (`UNCOVERED`, `DEARER`) are removed. Affects D9 §5.17.

### D-0834 · D10's round-trip fit is built; the recorder side waits for two counter roles

`core/forecasts/fit/battery.py` (`FitKey.ROUND_TRIP_EFF`, `round_trip_eff`): Σ discharged / Σ charged over the windows in which the state of charge moves 10 points and returns within 2, gated on five windows over seven days, bounded to [0.55, 0.97], not fitted unless the history says its counters are AC (`LoadHistory.counters_ac`). D10 §9 32 passes on it. Not built: reading the counters. A battery has one `ENERGY` role, and the fit needs a charged and a discharged register, which no profile row binds yet; the provider, `Runtime._apply_fits` and the load's `round_trip_eff` parameter follow the day a row exposes them. Until then the strategy's 0.80 stands for every battery.

### D-0835 · A negative headroom never reaches a strategy in the running system *(resolved by D-0837)*

`Headroom.build` and `Headroom.reserve` clamp each slot at 0 W (`max(0.0, ...)`), so the "negative headroom" `peak_shave` covers (D5 §5.8, as before D-0768) arrived only from a test or a replay that set it: in the running system a slot over the ceiling read 0, and the duty was dormant, as the old `_shave_reservation` was. D-0837 gives the battery the unclamped figure beside the clamped room.

### D-0836 · The battery's ratchets re-recorded

`tests/optimality/baseline.json`, the 48 non-null battery entries (closed loop, 13 days, `eff80` and `eff95`; the flat days assert "never dearer"). Before -> after, min / median / max: `arbitrage` `eff80` -24.70 / 0.42 / 0.98 -> 0.999 / 1.00 / 1.00 and `eff95` 0.0 / 0.55 / 1.0 -> 0.999 / 1.00 / 1.00; `peak_shave` `eff80` -1.46 / 0.66 / 1.19 -> 0.957 / 0.99 / 1.00 and `eff95` -0.0 / 0.58 / 0.90 -> 0.961 / 1.00 / 1.00 (the oracle of D-0833). Every 8 kWh deficit is covered on all 26 `peak_shave` runs and none is dearer than hands-off.

### D-0837 · `Headroom` carries the shortfall below the ceiling, and only the battery reads it

D-0835: `Headroom.build` and `reserve` floor each slot at 0, so `peak_shave`'s duty (a slot the ceiling is short in is covered by commanded discharge, charged for before) never fired in the field. The clamp is right for every load that draws: a full window offers it nothing, and a negative cap would be a second way to say "stand still" (INV-30). The battery is the one load that can *answer* a shortfall, so it needs the figure the clamp discards.

- **The field.** `Headroom.short[slot]`, read through `deficit_w(slot)`, is the unclamped remainder: `max(0, baseline_w + Σ reserved − (target − ε) × fraction)`. `build` sets it from the baseline alone. `reserve` takes `w_at − deficit_w − watts` as the new unclamped room and splits it into the floored room and the deficit, so what the loads above the battery take in a slot already short adds to it. `closed` leaves it alone.
- **Who reads it.** `battery._rows` takes `duty_w = min(max_discharge_w, deficit_w)` for `peak_shave`. `by_slot`, `w_at`, `tier`, `closed` and every other strategy are unchanged.
- **Considered: unclamped `by_slot`.** One field fewer, but every strategy then reads a negative cap, and `min(max_w, headroom)` in `deadline_fill` and the others would each need a clamp: the change INV-31 argues against.
- **Harness.** The catalogue and the unit tests that set `by_slot` negative now set `short` (`tests/optimality/harness.py`, `test_16`, `test_19`, `test_46`); their numbers are the same.
- **End to end.** `battery_covers_the_evening`: the dark January day, a 5 kW target, a planner baseline of 7 kW from 17:00 to 19:00 (the runner's new `plan_baseline_w`; it wired none, D9 §5.14). The plan built at 16:45 discharges 2.25-2.7 kW in all eight deficit quarters, 4.8 kWh. Affects D5 §5.1, §5.8, §9 47, 57; D9 §5.3.

### D-0838 · The saldering scenario's "before" share was the old coast dither's, not net metering's

`test_nl_saldering_end_self_consumption_rises_from_1_january` passed on `main` (57c9336) and failed on `bp/integration`. Bisect over `57c9336..bp/integration` (`POWERPLAN_SIM_CACHE=off`, 5 steps): good `e3ed6b9`, `6217400`; bad `e114fb8`, `f4b31f6`, `03ec153` `feat(strategies): plan setpoints in the device's steps` (D-0818), the first bad commit. Shares: 88.8 % / 94.9 % before, 97.4 % / 96.2 % after the commit (9.3 and 9.5 kWh of production).

The cause is in the 29 December afternoon, the only day of the first three that exports (0.76 kWh before the commit, 0.24 after). Per half hour on that day the heat pump drew 25 W at 10:30 and 11:00 and 252 W at 12:00 while the roof exported 190-410 W; since D-0818 it draws 350-730 W through 09:30-13:00 and the export falls to 5-120 W. The old route moved its setpoint a few hundredths of a kelvin a slot and so idled whenever the level was above the coast line; the lattice holds one setpoint for a run. Under net metering the sun is worth the import price, so neither pattern is dearer; the 88.8 % was never a consequence of net metering, only the dither's incidental timing. After 1 January nothing moved (94.9 -> 96.2 %, the 2 January export 114 -> 129 Wh-units; midday export 0.2 kW at most).

The assertion `after > before` therefore compared two near-saturated shares on 0.2-0.8 kWh. It is replaced by what the scenario can show: both shares above 90 %; their order is not asserted. On the merged `bp5-battery` it reads 99.1 % before and 95.9 % after, the opposite order from `main`'s, on the same 0.1-0.8 kWh. The mechanism itself (the sun priced at the export price after the switch) is covered by `negative_price_soak` and the surplus-band unit tests of D5 §2. Affects D9 §5.3.

### D-0839 · The cooling scenario's pump says yes to pre-cooling

`test_us_srp_the_heat_pump_cools_before_the_window_and_coasts_through_it` passed on `main` (57c9336) and on `bp/integration` after D-0817, and failed from `54813a7` (BP.4, `feat(strategies): plan a heat pump by the hour`; `POWERPLAN_SIM_CACHE=off`, bisect `448e43e` pass, `54813a7` fail). The cause is not the hourly blocks or the sign of `_in_blocks`/`_thermostat`, which handle `direction = cool` through the model's flipped levels. It is `preheat`: a heat pump's answer is off by default (D-0773, D-0827), `_may_bank` then returns false, and every slot of the plan has `hi = target`. The `us_demand` house (`tests/builders/houses.py`) never answered it, so the pump held 24 °C through the window at 190-250 W an hour (892 Wh over 10-14 against 1 430 Wh over 14-20 on 18 August) instead of banking before it.

The premise of the scenario is that the household asked for pre-cooling, so the cooling pump of the house is built with `preheat = True`. With it the pump banks in 11:00-13:00 local (844 + 327 Wh on 18 August, 1 230 Wh on the 19th), coasts through 13:00-15:00 at standby, and the test's mean-power assertion holds on both days. No code changed; the default stays off. Affects D9 §5.3 `us_demand`.

### D-0840 · The cheap hours are the lowest quarter of the known prices, not of the price range

On 15 Oct 2026 the owner moved the site from Norgespris to spot NO3 and the price card drew no cheap hours. Replaying the live curve at 11:38 (spot with VAT, Tensio's grid energy and levies; min 1.3035, max 1.8722, mean 1.6369, now 1.739, all four as the sensor read them): the card's rule, a slot at or under `min + 25 % of (max - min)`, gave a threshold of 1.4457, and one quarter hour, 06:45-07:00 at 1.3035, was under it. That slot was an outlier 0.17 under the next cheapest (07:00 at 1.4719), in the past, and 15 minutes wide. The cheapest slot still to come, 23:45 at 1.4499, missed the line by 0.004. Tomorrow was not published yet and its flat estimate (1.60-1.74) sat in the window.

The threshold is now the 25th percentile of the window's known slots: 1.5317 on that day, which draws 01:45-05:00 and 06:00-08:00 (past) and 22:15-24:00 (to come). An estimated slot is neither ranked nor drawn, so the flat estimate of an unpublished day moves nothing. One helper, `cheapLimit` in `r3-util.ts`, serves the four places that had their own copy of the range rule: the price card, the forecast chart and its cheap share, the appliances card, the appliance dialog. A flat window still draws nothing. The fixed-price view is unchanged (no bands, the gap instead, V3).

**Rejected:** a percentile over every slot, estimates too (on 15 Oct it marks 00:15-08:30 and 22:00-06:00, and tomorrow's whole night from a forecast); a margin around the minimum (a second number for the same fragility); changing the price card alone (the Plan card's green columns and the cheap share would then disagree with it, and the appliances card keys its bands "once, in Strømpris"). Affects D12 §5.12 R4, `docs/dashboard.md`.

### D-0841 · A load left to its thermostat shows today's reason, not the one it was first handed back with

The 15 Oct replay of the owner's live site reproduced the sensor exactly: eight heating loads hands-off, each with the "moving it would earn x %" of the Norgespris day (3.0, 2.6, 1.7, 3.9, 1.2, 1.2, 1.2 and -1.0 %), one of them under `best_save`, the strategy a migration had moved it off. The spot day's figures were 0.8, -0.7, 0.6, 0.7, 0.4, 0.7, 0.2 and 2.4 %. A kept plan is the old plan with new holding energy (`with_hold_of`), and `should_adopt` has no rule for two hands-off plans: the mode is the same, the digest of a hands-off plan is empty, and a plan that moves nothing cannot beat the old one by a threshold. So the first hands-off plan stood until something changed the mode.

`plan_all` now takes the new plan when the old and the new are both `PlanMode.NONE`. It is not an adoption (`adopted`, the plan-adopted event and the dirty flag are untouched), so nothing churns; the sensor, the slots' prices and the reserved holding draw are today's. A hands-off plan holds nothing the hysteresis (INV-32) exists to keep, and the decisions it protects (a run, a coast) are all in plans that are not `NONE`. Affects D5 §5.9a.

**Rejected:** adopting it (each cycle would mark the plans section dirty and fire `plan_adopted` for a plan that says nothing); forcing a replan on a price-source change (the EV's kept plan was right: 15.89 NOK on the spot curve against 16.20 for the plan the planner finds now).

### D-0850 · A kept plan is priced on today's curve and judged on the same energy

On 15 Oct 2026 tomorrow's prices arrived at 13:07 and the Billader (deadline_fill, no car) and the Varmtvannsbereder (hot_water) kept plans built before them: the car 19:30-00:00 (18.08 NOK, 11.52 kWh), the tank 22:30-23:45 (7.08 kWh, built on tomorrow's estimate of 1.60). The requirement had grown 8 %, under D5 §5.9's 10 %, so the question was "unchanged", and `should_adopt` compared 18.08 for 11.52 kWh with 18.30 for 12.48 kWh at a lower price per kWh (1.47 against 1.57): the old plan looked cheaper because it bought less. The tank was the same: 10.88 for 7.08 kWh against 11.21 for 7.35. `should_adopt` now scales the old plan's cost to the new plan's energy when the new one buys more. A plan kept through the hysteresis is re-priced on the current curve, slots and energy untouched, when that moves its cost by more than the threshold: the car showed 7.79 NOK where the spot cost was 15.89. A move under the threshold leaves the plan the same object, so D5 §9 3 holds. Affects D5 §5.9, §9 52.

**Rejected:** tightening `REQUIREMENT_TOLERANCE` (every SoC step would re-decide a flat night); re-pricing on every cycle (noise would rewrite the plans section each quarter).

### D-0851 · A site's price set-up is part of every plan's inputs hash

The hash leaves prices out so a re-fetch is not a changed input (`inputs_digest`), and a restart keeps plans whose hash matches (D5 §7). A site that moved from a fixed price to spot kept every plan the old set-up had made. `SiteConfig.setup` is a blake2s digest of the entry's data (price sources and modifiers, tariff, currency, meter), and `plan_all` folds it into each plan's hash. Any site change is a changed question for every load. Affects D5 §5.9, §7.

**Rejected:** not restoring plans when the set-up changed (the hash does it without a second path); hashing the prices (churn, INV-32).

### D-0852 · Any event that touches a strategy's inputs replans, as one rule

Before, only an EV's plug edge raised a `demand` replan, and every other change waited for the next quarter hour. After each tick the runtime fingerprints every load's demand (`wants`, deadline, urgency, mode, and the requirement past 10 %) and creates `run_plan("demand")` when one moved, at most once a minute. Audit against what the strategies read: prices (all paths call `run_plan("prices")`), knobs and selects (`_tick_and_plan`), presence, forecasts, the quarter hour, startup were already triggers; the gaps were a ready-by or departure moved by a calendar event, a tank's requirement crossing 10 %, and a non-EV device attaching, each waiting up to 15 minutes. No strategy skips a load whose demand says "nothing wanted" (`plan_all` plans every load not `off` or `delegated`, and a dropped load's plan is dropped). D-0841's rejection of "forcing a replan on a price-source change" stands: a site change reaches the plan through the hash (D-0851). Affects D5 §5.9; D7 §5.2.

### D-0853 · An EV with no car keeps being planned; the one-run rule stays

A car not plugged in is planned like any load (D-0709, D-0444 parks the charger, not the plan). On the live curve at 14:00 with `resumes` unknown the plan is 23:45-05:30 at 18.30 NOK for 12.48 kWh, the gaps at 6 A; with `resumes = yes` it is 22:45-05:45 at 18.10 NOK. The rule costs 0.20 NOK (1.1 %) and moves the start by an hour, on a night whose spread is 8 øre. Not a defect. The 19:30 start on the dashboard was the kept plan of D-0850. Affects D4 §5.11; D5 §5.2.

### D-0854 · `hot_water` bought at 22:30 because tomorrow was an estimate

At 13:00 local the horizon's tomorrow was the estimated tail, flat at 1.60 NOK, and tonight's known 22:30-23:45 at 1.45-1.49 ranked cheapest for the first shortfall (tank at 71.0 °C, 9.3 kWh above its floor, reserve 4.4 kWh plus the next hour's draws, short at about 08:15 on 16 Oct). The block took all it had room for, 7.08 kWh, because each later shortfall is also served by the cheapest block before it, and the same block is the cheapest for them. With real prices (13:07) the cheapest block is 04:30-05:45 at 1.43-1.45 and the plan buys there: `prefer_late` and the λ ranking behave as D5 §5.13 designs. The stale plan was kept by D-0850's arithmetic. The tank's numbers are unchanged (D-0779). Affects D5 §5.13.

### D-0855 · A store's holding draw is `hold_kwh`, whatever the route draws in a slot that moves nothing

The 15 Oct live site: the kitchen floor, a `mode` device on a plan that held its temperature all day with one pause, published 0.10-0.15 kWh in `kwh` in every quarter and 0.000-0.004 in `hold_kwh`. `_rows` took `hold` from `holding.py` (the measured draw, 12 W) and put what the one-node route draws (loss × drive, 375 W) above it into `kwh`, so a hold carried "moved" energy: the dashboard drew the floor running all day, "Flyttet i tid" counted it, and the gate's weights were a catch-up and a few watts. Only a fill, a bank and a recovery move energy, now: `kwh` is the draw above `hold_kwh` there. A hold, a raised or a lowered slot has `kwh` 0 and `hold_kwh = max(measured holding, the route's draw)`; a coast still carries what it draws. `kwh + hold_kwh` is the same total in every slot, so D-0629's reservation and the plan's cost are unchanged. A hold-only plan's gate share is 0.0 %, and one with a few recoveries is judged on a holding that is now as large as the draw it is. Replay of the reference site, the kitchen floor: `kwh` 17.82 → 2.46, `hold_kwh` 0.21 → 15.57, gate share 0.7 → 0.3 %. Affects D5 §5.7, §9 58; D-0501, D-0724.

**Rejected:** dropping the route's excess over the measured holding (the reservation would shrink, and the loads below would see room the store then draws); making the measured and the modelled holding one number (the 30 W/K the coast time constant implies against 12 W measured is a fit question, not this one).

### D-0856 · A store whose coast fit has not passed is calibrated from its measured holding draw (BO.8)

The live kitchen floor ("Gulvvarme kjøkken", a foil on a `mode` thermostat in a room a heat pump and the stove keep warm) had 2 coasts in 10 days and no passed fit, so it ran on the table: a loss of ~30 W/K against outdoor and a τ of 10 h. Its route held at 375 W where the meter shows 5-12 W (the 14-day mean is 4.7 W; its evening hours 12-14 W). That one wrong model inflated the holding energy and D6's reservation all day and made pauses and pre-heats look worthless. Owner decision: when neither the loss nor the τ fit is applied and the recorder has at least 7 days of the load's power, `UA_eff = draw / (T_level − T_out)` and `τ = C / UA_eff`, so the holding energy and the dynamics read one measured number.

What was chosen where the decision left it open:

| point | choice |
|---|---|
| where | `calibrate_loss` in `core/forecasts/fit/thermal.py`, run by `Runtime._refresh_fits` after `keep`, so a fit kept from an earlier season (D-0754) still wins. Output is two `Fit`s (`loss_coeff_w_per_k`, `coast_tau_h`) with `calibrated = true`: the existing `_apply_fits` puts them on the load, so D4, D5 and D11 see them with no change in `holding.py` or the strategies |
| when | for a history that asks for the loss fit, has a capacity, and where neither `loss_coeff_w_per_k` nor `coast_tau_h` is `applied`. One passing leaves both alone: a fitted τ with a calibrated loss would be two models |
| the draw | the time-weighted mean of the load's power rows over the last 14 days (`hold.LOOKBACK`), each row holding until the next, negatives as 0; at least 7 days of rows. The mean of `Forecasts.hold_w`'s 24 bins, without the bins too thin to offer |
| the drive | mean level minus mean outdoor over the same 14 days, at least 1 K. The level the thermostat held stands for `T_target` (INV-27 keeps the target out of the device, and the level is what holding is paid to hold); no level or outdoor series, no calibration |
| UA bounds | [0.1 W/K, the load's physical ceiling]: the ceiling is `bounds_for`'s (a room: 5 W/K·m² of floor) else 50 W/K·m² of the store's area. The floor is below D10's outdoor-referenced 0.3 / 0.5 W/K·m² on purpose; 0.1 W/K keeps τ finite |
| τ bounds | the load's own band, `history.bounds[COAST_TAU]` else [5, 500] h; a foil read on its floor probe [0.3, 6] h (D-0778). τ is clamped, not refused, and UA is not re-derived from the clamped τ: the holding energy stays the measured one |
| standing | `in_force` checks a calibrated `Fit` against its own bounds only (the load's physical bounds are what it deliberately goes below); `_last_pass` ignores it, so `keep` never carries a calibration past the day's data; a restart restores it with the other fits |
| shown | on the existing `learned_*` diagnostic sensors, `applied` true, `calibrated` true, reason "measured: holds on 12 W at a 12.5 K drive over 14 days - the room is kept warm by other heat" |
| heat pumps | the same, on the electric draw: D4's stores count kWh of the load's own draw throughout (a heat pump's `RoomStore` included), so UA here is electric W/K and no COP enters |

On the live kitchen at 15 Oct 11:38, replayed from the recorder copy: 4.7 W over 10 days at a 15.4 K drive gives UA 0.30 W/K (route hold 375 W to 7.5 W) and τ 1 011 h, clamped to the room's 500 h.

**Rejected** (steelmanned in D10 §11): replacing only the holding energy (a model 30× off for the dynamics); the minimum of model and measured (the same contradiction, and it never corrects a low model); waiting for winter fits (an assisted floor may never pass); zones and inter-room flow (v1.x); asking the household (the meter answers it, INV-76). Also rejected here: calibrating each parameter on its own (a fitted τ beside a calibrated loss).

### D-0858 · A charge on the sun alone is not capped by the window's import budget

`negative_price_soak` failed on `main` from `10e487a` (`POWERPLAN_SIM_CACHE=off`, bisect over `a349bd7..1cddab2`): 2.232 kWh exported in the negative hours against 1.538 allowed, 1.397 before. It was not the floors' holding (reverting `holding.py` to the forecast-only outdoor reading gave the same 2.288), and not the floors' plans (the loops on `always`: 2.604, on `deadline_fill`: 1.920). The export came in 10-minute bursts at the top of each window, 1.6 of the 2.29 kWh in four of them: at 12:00:27 the tank, a relay, is refused (`budget`: its 3 kW nameplate against the 1.2 kW the budget chain allows with nothing yet used, D6 §5.1) and goes to its floor, and the battery, in a free slot with `import_w = 0`, follows the 2.2 kW exported only after the 60 s start delay and then is *shed for `budget`* by `_admit`, which caps a modulating grant at `ceiling − reserved`. A grant with a grid limit of 0 imports nothing, the ceiling counts import (INV-19), and the hold branch of `_decide_battery` has always granted such a charge without the room; the free slot did not. Until `10e487a` the tank stayed a comfort violator through these hours (served first, whatever the budget), which hid it; the same plan now hands the tank back to the walk once it is above its floor.

`_admit` now takes `room = max(room, want)` for a modulating load that follows the sun with a grid limit of 0 (`_SURPLUS` in `capped_by`). Its reservation is unchanged. The soak exports 0.98 kWh; D6 §9 35 pins the grant at 0 W and at 8 kW of room. Affects D6 §5.3, §9 35.

**Rejected:** a relay that rides on the live sun (nameplate less measured export in `_admit`'s relay test): it is the larger fix (the tank would not be refused at all, and a grant would reserve its import share only), it moves every scenario with a relay on panels, and it is a change to D6 §5.2's table the owner should make; netting the surplus in the urgent tank's reservation in `plan_all` (`_reserved_by`): tried, the plan changed (no false duty for the battery) and the export did not; loosening the test's 10 %.

### D-0859 · The car in `pv_no_battery_ev_waits` takes the sun first, and the rest at the night's price

The scenario asserted that the car takes nothing between 22:00 and 07:00. It failed from `cf3f006` (bisect over `a349bd7..1cddab2`; `332302a` green), and the assertion that failed is the night's 0.05 kWh, not the deadline: 8.73 kWh were charged at night, `deadline_misses` 0, SoC at departure 0.8001. The car cannot take its 30 kWh from the sun: the ceiling (1.9 kW) plus the surplus caps it at 2.4 kW in the morning and 4.1 kW at noon, so what the sun does not carry is bought. Before `cf3f006` the remainder was bought at 16:00-20:00 (2.39, 2.39, 2.39, 1.22 and 0.39 kWh at 0.53-0.55 NOK/kWh); from it, at 22:00-23:59 and 04:00-05:59 at 0.36-0.41. At the 16:00 re-plan both runs see the same room (4 750 W in every night slot) and the same prices; the surplus forecast for 19:00 is the one input that differs (0.55 kW at the 12:00 plan before, 0.12 kW after: the floors' draws moved with D-0762...D-0764). Over the day the car imports 27.5 kWh for 13.17 NOK at the import curve against 14.51 NOK before. D9 §5.3's row only says "charges from the midday surplus whenever the export price is below the night import price", and the new run does. The assertion is now the row: the sun first (`by_day` > 10 kWh, 08:00-17:00), nothing in the dear evening (17:00-22:00, 0.05 kWh), the night's share smaller than the day's. Affects D9 §5.3, D6 §9 32.

**Rejected:** forcing the remainder into the evening again (it costs more); a floor reservation that keeps the night's room busy (the room is 4 750 W in both runs); finding why the old plan passed over 22:00-01:00 (the planner is the same in both runs, only its input differs).

### D-0860 · `savings_vs_twin`'s capacity checks test the reference's guarantee, not a fee on a tariff step

`test_the_counterfactual_lands_within_ten_percent_of_the_twins_bill` and `test_capacity_savings_are_the_twins_fee_minus_the_controlled_fee` fail since `1c13d8d` (`feat(loads): default the legionella temperature to 70 C`, twin run only: `7bc7ebf`..`6537d56` gave 702.24-703.34 NOK and a 15.55 kW peak, `1c13d8d` 703.63 NOK and 16.22 kW). The controlled month is unchanged from `275f03e` to `7aeb878` (cf 1 300.70 NOK, capacity savings 199 NOK) and 1 319.16 NOK at `1cddab2`. The counterfactual is the settled reference (D11 §5.9, `day` spread evenly, `session` at full rate), and its busiest days run 12-14 % under the twin's in kW on both sides of the commit:

| | twin's three highest days, kW | mean | cf's three highest, kW | mean | gap | Tensio fee, twin / cf |
|---|---|---|---|---|---|---|
| before (twin `6537d56`, controlled `275f03e`; green on CI) | 14.23 14.96 15.55 | 14.91 | 12.77 12.84 13.58 | 13.06 | -12.4 % | 620 / 620 |
| after (twin `1c13d8d`, controlled `1cddab2`) | 14.95 15.55 16.22 | 15.57 | 12.82 13.59 13.85 | 13.42 | -13.8 % | 822 / 620 |

Tensio's steps are 10-15 kW and 15-20 kW, so the legionella peak that moved the twin's mean from 14.92 to 15.57 kW moved its fee by 202 NOK and the cf's not, and the gap in cost went from 0.3 % to 13.5 %. Energy is not the problem: cf energy 699.15 NOK against the twin's 703.63 (0.6 %). The pair passed on a 0.08 kW margin to a tariff step, not on the reference's accuracy; D11 §5.9.3 says it states "capacity isn't timing-neutral per load" and the reference cannot place the coincident peak of a tank, floors and a car that the twin lands on one day (15 Jan: twin 16.22 kW, cf 3.14 kW; 9 Jan the other way, 5.58 against 8.15). Neither side is wrong in code. Options: (1) keep the reference and state its guarantee: the check becomes energy within 10 % and the cf's busiest-day mean within 15 % of the twin's in kW, capacity savings = the evaluator's difference over the recorded books (INV-52), not the twin's fee; (2) a capacity-only cf from the shadows (`model_cf`, calibrated on the observe days, D11 §5.5) for the windows while the headline energy stays on the reference: closer on a thermostat day, drifts with the fit D11 §5.9 removed; (3) a twin whose legionella day is moved off the peak. **Decided (owner, option 1):** the reference is kept and the scenario states what it promises. `test_accounting.py` now checks (a) the cf's energy cost (`cf_cost` less its capacity fee) within 10 % of the twin's actual energy cost (INV-69; 699.15 against 703.63 NOK, 0.6 %), (b) the cf's busiest-day mean (`Bill.metric_kw` of the recorded counterfactual days) within 15 % of the twin's in kW (13.42 against 15.57 kW, 13.8 %, above the 12.4 % of the green run, so the 15 % has 1.2 points of room), and (c) `capacity_savings` equal to the evaluator's fee on the recorded counterfactual days minus the controlled fee, exactly (INV-52, D11 §5.4; no longer the twin's 822 NOK fee, which flips on the 15 kW step). D9 §5.3's row says the same. Options 2 and 3 not taken.

### D-0861 · A tie at the cheap-hours limit marks the cheaper level, and a fixed price ranks estimates

On 16 Oct 2026 at 07:30, under Norgespris (0.8779 from 06:00 to 22:00, 0.7379 from 22:00 to 06:00), the known window to midnight was 58 quarters at 0.8779 and 8 at 0.7379. D-0840's 25th percentile is 0.8779, every slot is at or under it, and the Plan card shaded 07:30-24:00. Tomorrow's slots are `estimated` (the spot is unpublished), though under a fixed price the household's price does not depend on the spot.

`cheapLimit(rows, fixed)`: when the slots equal to the percentile are more than a quarter of the ranked slots, the limit is the highest price strictly under it (callers keep their `<=`). Nothing under it means the tied level is the lowest one, and it stays the limit: the night rate of a two-level price seen over a whole day (the price card from midnight) is the band, not nothing. A flat window is still `null`. The tie is counted on slots equal to the limit, not at or under it: 25 of 96 at or under on 15 Oct is not a tie (D-0840's bands stand). With `fixed` (`price_forecast.fixed_price` set) an estimate ranks and draws like a known slot; the price card, the Plan card and its cheap share, the appliances card and the dialog pass the flag. Result on 16 Oct at 07:30: 22:00-24:00 today, and with the fixed price 00:00-06:00 tomorrow too.

The price card now draws the bands under a fixed price as well, under the gap fill (the 3 px `--pp-cheap-line` stays readable) and with the legend entry "Billige timer"; V3 had dropped them because the grid tariff's step showed the cheap hours, which a flat-grid fixed price does not. Affects D12 §5.12 R4, §5.20 V3, `docs/dashboard.md`.

**Rejected:** a strict "none cheaper means no band" (the price card from midnight would show no night under Norgespris); a second helper for fixed prices (one `fixed` argument does it).

### D-0862 · A foil's thermostat in floor-sensor mode reports the probe as its room: its coast is bounded as a probe's

On 16–17 Oct 2026 the kitchen and TV-stua foils (600 W under laminate, `mode` thermostats, Heatit in `F-Mode, floor sensor mode`) switched between Heating and eco 54 and 79 times in 36 h; the stue foil 21. The thermostat's own cycle drives it: it fires at 22.9 °C, overshoots to 24.3 °C, and is back at 23.0 °C in 20 minutes. Each reading was a new plan. At 22.9 °C, under the band's 23.0 °C floor, `heat_capacitor` recovered now and D-0724's gate read 0.2 % (hands-off, comfort option); at 23.0 °C or above it eased off for sixteen dear hours on no draw and read 5.6–6 % (a price move, eco option). Replayed with the live fits, 0.1 K moved the verdict, and the gate's 4/6 % hysteresis could not hold it.

The model under it was the error. D-0856 calibrated the foils' τ as `C / UA` with the room's mass (391 h and 367 h), bounded [5, 500] h, because `_fit_spec` reads `Role.TEMP` for every `RoomStore` and passed `reads_floor_probe` only for a slab. On a thermostat in floor-sensor mode `Role.TEMP` and `Role.TEMP_FLOOR` are the same `current_temperature`: the series the fit read was the probe, which D-0778 bounds [0.3, 6] h, and which the planner plans the foil on (`sensor: floor`). `reads_floor_probe` is now true when the level series is the `TEMP_FLOOR` binding's entity and attribute, as D10 §5.6 already defines it. Replayed with τ at 6 h, both foils read 0.0 % at every level from 22.9 to 24.3 °C, every hour of the day: hands-off, no writes in 27 h, D-0724's verdict for a `mode` floor under Norgespris. The calibrated loss is unchanged, so the holding draw stays the measured 12 and 20 W. Takes effect at the next daily fit (03:17:30): a calibration is never kept past its data. `tests/runtime/test_fits_wired.py::test_30_*`.

**Rejected:** reading a level within half the thermostat's swing under the band as the band's floor (tried: mode flips 79 → 10 in a replayed 27 h, but the price move's own lever still followed the swing, 61 writes, because a 24.3 °C peak is "coast on what is banked" on the comfort option and 23.0 °C is "ease off" on eco); a dwell on the gate's verdict (hides a model that is wrong by 65×); the two-node floor model (D-0778's deferral, v1.x).

### D-0863 · A restored calibration's τ is clamped into the band the load's parameters set now

D-0862 bounded the TV-stua and kitchen foils' τ at [0.3, 6] h, yet on 18 Oct 2026 TV-stua still ran on 279 h and switched Heating ↔ eco about 90 times in 48 h. The integration reload at 21:39 on 17 Oct took 2 s and re-imported nothing, so the 03:17:30 run still ran the old code: 28 W at a 16.1 K drive, UA 1.72 W/K, τ 279 h under a room's (5, 500). The 06:59 restart loaded D-0862 and restored that τ. D-0762 exists for exactly this, and on this load (D-0740's 382.7 h), but D-0856 let a calibrated `Fit` meet its own bounds only. That exemption is right for the loss, which goes below the load's physical floor on purpose, and wrong for τ, which D-0856 itself clamps into the load's band. The plan built at 08:03:40 on a 24.0 °C reading, the top of a 4-minute 610 W burst, and coasted in eco to 22:30. The probe read 23.1 °C at 08:17. `in_force` now clamps a calibrated τ into today's band, the value the next daily run makes from the same draw; the calibrated loss still meets its own bounds only. The `learned_coast_tau_h` sensor shows the stored record until that run, as a refused fit's does under D-0762. `tests/core/forecasts/test_33_calibrated_loss.py`, `tests/runtime/test_fits_wired.py::test_33_a_restored_calibration_runs_on_the_foils_band`. Affects D10 §5.6, §9 33, §11.

**Rejected:** refusing it, as D-0762 does a fit (the table's 10 h would run beside the measured loss, two models, which D-0856 rejected; and the plan would change again at 03:17 when 6 h arrives); re-running the fits at a restart (a 14-day recorder read per load on every restart of a shared box, to recompute a value only the band changed); leaving it to the next 03:17 run (D10 §11 rejected that for D-0762 on this load, and today it cost about 90 mode writes).

### D-0864 · The appliances card leads with the appliance lowered longest and folds the ones that only hold

Owner's request, 18 Oct 2026: the row held back the most goes first, and rows that only hold their temperature wait behind **Vis alle** with the idle ones. The order is the time a row's lane is hatched from now to its end, longest first, then D12 R1's kind, next start and name as before. A row folds when its status is `holding` or idle and its lane has no hatch. A floor holding now and lowered at 17:00 stays up, since a hatch is what the household opens the card to see. The footer reads "N holder eller uten behov" ("N holding or idle"). This reverses R8's "never folded into no need", which kept a holding floor visible so it would not read as doing nothing; the folded count now says it holds. `frontend/test/appliance-order.test.ts`. Affects D12 §5.12 R1, R6, R8, C3, W5; `docs/dashboard.md`.

**Rejected:** ranking by lowered kWh (a hatch carries no energy: a coast or an eco slot plans 0 kWh, so every lowered row ties); ranking a throttled-now row first (it is first among the unhatched by R1's kind already, and a peak pause lasts minutes, where a hatch lasts hours); folding a holding row that is lowered later (it would hide the hatch).

### D-0865 · A row says Holder while the plan only holds, and follows the plan's own kinds at once

On 18 Oct 2026 the appliances card said "Går" for four floors whose lanes were empty tracks. Their `plan_status` was `running_plan`: a thermostat granted its holding draw (TV-stua: 595 W granted, 0 kWh planned, eco on the dial) reads that too, and `rawStatus` tested the state before the slot's hold. The same morning the owner's tab said "Ingen behov neste 24 t" for the charger beside its 22:00 run. A fresh browser said "Planlagt" on the same entities, and nothing tried made the 90 s hold stick: a replay of the plan coming back without the run and gaining it (the word flipped at 90 s), and two minutes of the live plan entity (it did not change). The word and the lane come from one plan in one frame, and only the hold lets them disagree. Now the plan's own run is "Går"; a slot that holds is "Holder" unless the load is `waiting`; and a change between `planned`, `holding` and idle shows at once. The hold stays for the states `plan_status` flaps between (R5). `frontend/test/iteration4.test.ts`. Affects D12 §5.12 R5, R8.

**Rejected:** a backend `holding` state on `plan_status` (a closed vocabulary automations hold, D-0630, for a distinction the card already reads off `hold_kwh`); keeping the hold on plan kinds and re-rendering on a timer (the timer exists, and the stuck word was not reproduced, so a second timer would fix nothing provable).

### D-0866 · A stay in the legionella band is one credit, and a breach's excess counts a measured deficit

On 24 Oct 2026 the reference tank sent `legionella: completed` 42 times in four days, about ten a morning. D-0742 credits any hour the coldest water holds the band, and the hold restarted after each credit, so a tank at 75 °C from 04:00 to 14:00 completed every hour. A credit now holds for the rest of that stay in the band: the hold keeps counting, and a second credit inside one stay comes only when the cycle comes due, so a tank held hot past its interval still moves its due date. The same week's five window `breach` events carried `excess_w: 0`. They were measured deficits (`deficit_w` 120 to 1 900 W) with no comfort grant over the allowance, and `excess_w` read only `breach_w`. It is now the larger of the two, which is what D8 §5.6 and `docs/events.md` say it is. `tests/core/loads/test_56_natural_pasteurisation.py` 56d, 56e; `tests/core/engine/test_breach_event.py`. Affects D4 §5.12.

**Rejected:** dropping the event for a credit outside a cycle (D4 §5.12 names it the same event, and an automation counting cycles would lose them); de-duplicating in the engine's edge (the state would still move `last_completed` every hour, which no reader expects).

### D-0867 · A car's cheapest hours stop at its requirement, and `cheapest_hours` and `schedule` give a demand with no vote no envelope

`cheapest_hours` counted hours and never read the demand. On 2026-10-25 the reference house's car read 100 % (target 100 %) and its plan held 73.6 kWh: ten hours at 7.36 kW over the coming nights. D6 granted 0 W, because the car did not want, so nothing charged. The plan, the calendar and the planned consumption all showed the energy. For a load whose store is an `EnergyStore` the chosen slots are now taken in time order until `demand.required_kwh` is covered, and a full car plans none. A tank's or a slab's requirement is now's and bounds nothing, so their hours stand. The plan carries no `required_kwh`, since a car the hours cannot fill is not a deadline at risk. Its digest carries whether the car is full, so filling up is adopted whatever the prices.

The same audit found `cheapest_hours` and `schedule` without D-0138's guard. D6 serves a comfort violator ahead of every plan, but a car under its minimum SoC and a mandatory legionella cycle go through the walk, where a plan's `0` holds them. A car on `cheapest_hours` that arrived at 15 % waited for the night. Both strategies now return `URGENT`. D5 §9 59 and 60 cover every strategy a car may have, and the whole registry but `run_once` and the battery's two. Affects D5 §5.4, §8, §9, §11.

**Rejected:** a gate in `plan_all` for a car that does not want, which would also drop an absent car's plan (D-0709, D-0720); bounding every store by its requirement, which leaves a tank on 4 h a day cold by evening; enforcing D-0138 in D6, where `_reserved_by` would still read a `PRICE` plan for an urgent demand (D-0255); taking a car's hours cheapest-first across the horizon, which can move tonight's charge past the morning's departure.


### D-0868 · A modulating load plans what the room holds and opens to `max_w`; D6 grants the live room

The reference house, night of 25–26 Oct 2026, target 9.7 kWh/h. The car (`cheapest_hours`, 4 h/day, 7.36 kW) charged 01:00–03:30. At 03:30 the water heater, a higher priority, planned its 3 kW element into 03:30–06:00, which left the car about 4.7 kW of planned room. D-0756 had made `cheapest_hours` treat a slot without room for `max_w` like one above `max_price`, so all ten quarters dropped out, the plan said 0 and D6 switched the charger off ("stop authorised"). The hours closed at 4.65, 5.00 and 4.34 kWh. The car took its fourth hour at 06:00, the day's dearest price, and left at 90 % against 100 %. A second rule would have held it back even with the hour kept: `deadline_fill` and `threshold`'s fill publish the room they planned as the envelope. D6 caps a grant at the envelope, so the car could not take room the forecast did not see, such as an element its plan has turned off or a quieter house.

For a load whose draw follows its grant (`LoadView.modulating`, the `modulate` and `battery` kinds, the set D6 already charged by grant):
- `cheapest_hours` excludes only a slot whose room is below `min_w`. A chosen slot plans `min(max_w, room) × h` and keeps `max_w` as its envelope.
- `deadline_fill` publishes `max_w` in a slot it takes whole at a cap the room set (`cap_w < max_w`, no surplus or priced-limit bands). A slot cut to the requirement keeps `kwh / h`, because more there would be bought where the greedy chose not to buy. More in a slot taken whole only displaces dearer energy.
- `threshold`'s fill keeps `max_w` as the envelope and plans the room.

What a slot reserves for the loads below is its planned draw, which is unchanged (D-0629). D-0756's bug, energy planned beyond the room, stays fixed: `kwh` never exceeds `min(max_w, room) × h`. The ceiling stays D6's to defend live (INV-1). Relays, setpoints, modes and cycles keep their rules: they draw their nameplate or nothing. `MODULATING_KINDS` moves from `allocation/reserved.py` to `strategies/context.py`, which `allocation` already depends on. Affects D5 §5.1, §5.2, §5.4, §5.11, §9 39 and 61.
**Rejected:** lifting every positive plan cap in D6 for a modulating load. This also lifts a slot cut to the requirement and an envelope a surplus or priced-limit band set, so the car would charge into the dearest chosen slot or import what the plan priced as sun. Only the strategy knows why it cut a slot. Keeping D-0756 and pointing the household at `deadline_fill`: that leaves the same cap under the room the forecast saw, so it does not fix the night.


### D-0869 · A car on `cheapest_hours` plans its requirement over one window to its departure, in cheap slots only

The reference house, 2026-10-28. The grid has a night rate from 22:00 to 06:00 and the supplier price is flat, so the night costs 0.7379 kr and the day 0.8779 kr. The car (`cheapest_hours`, 4 h/day, 7.36 kW, leaving at 06:00) lacked 26.9 kWh at 72 %, and its plan charged 00:00-03:45. `cheapest_hours` counted hours per local day from midnight, and D-0810 read the hours already run from the plan in force. That plan held 00:00-04:00 of the 28th at 7 360 W, a night the car spent unplugged (status `disconnected`, 0 A, SoC unchanged), so the 28th had its four hours and 22:00-24:00 was never a candidate. Four hours a night is also 29 kWh, so a car at 15 % (81.6 kWh short) would have left at about 49 %.

A car with a known requirement and no `window` is now planned on `deadline_fill`'s `plan_one`. The window runs from now to the next departure, or to the end of the curve without one, and has no day boundary in it. `hours_per_day` does not apply. The candidates are the slots at or under `max_price`, or else at or under the window's time-weighted mean: the night rate against the day around it, and every slot of a flat window. A requirement those slots cannot hold leaves the plan short and raises `deadline_at_risk`; no dearer slot is bought. That soft departure is all that sets it apart from `deadline_fill`. `plan_one` and `_candidates` take a `max_price` for it, and `eta_of`, `pause_cap` and `flat_window` lose their underscore so `cheapest_hours` can share them. `consecutive` maps to `max_pauses = 0`. A car with a `window` keeps the hours and D-0867's bound, since `plan_one` has no `TimeFilter`. A car without SoC keeps the hours, on days that start at its departure's local time, so the morning's hours belong to the night before. Affects D5 §5.4, §9 62, §11.

A slot that passed while the car was unplugged still counts as run for a car without SoC. The planning context carries no measured energy per slot, and within one departure-to-departure day only that night's own hours are affected. With a SoC there is no count to get wrong: the SoC is the measure.

**Rejected:** a rolling 24 h day from now, which moves the hours every quarter hour (INV-32) and keeps counting last night's hours until mid-afternoon; midnight days with only D-0810 fixed to count delivered energy, which still splits the night and caps a car at four hours; spreading a tied night evenly (D5 §11); taking dear slots as `deadline_fill` does, which makes the two strategies one.

### D-0870 · `hot_water` keeps a margin at any price and buys the reserve only where nothing later is cheaper

The owner, 28 Oct 2026: the tank should lean harder into cheap hours unless it is running low. From 22 to 28 Oct the reference tank bought 14 kWh at the day rate while its top probe read 58–70 °C, because D-0743 holds `reserve_kwh` (4.4) in every slot and buys a shortfall in the cheapest block *before* it, which after the night is a day block. Now two levels: `need_k = margin_kwh + the next hour's draws` is bought as before, at any price; `want_k = reserve_kwh + the next hour's draws` is bought only in a block priced no higher than the cheapest block that starts after `k`. `margin_kwh` defaults to 0.5 (Advanced, ≤ the reserve), reaches every tank through `params_of` with no migration, and `margin_kwh = reserve_kwh` is D-0743's behaviour. A ready-by still needs the reserve. Under Norgespris the spot component is replaced, so the only price the tank sees move is the grid's night rate; the cap's switch back to spot is already in the curve (D1 §5.4).

Benched closed loop on the owner's recorder, 10 Dec 2025 – 27 Oct 2026, under Norgespris and under spot (D5 §5.13's table): 0.5 kWh cost 1 608 against 1 665 NOK under Norgespris (−3 %) and 2 719 against 2 935 NOK on spot (−7 %). The mean probe was under 40 °C 8.5 h against 5.5 h, and 12.0 h against 6.5 h. 0.5 is the cheapest margin whose cold hours stay near 1 kWh's: 0 saves 3–18 NOK more and doubles the floor's reheats on spot. The bench's draws are the probes' energy balance, 4.7 kWh/day, against the 2.4 kWh/day the tank's fit measured (D-0741); with the profile at 4.7 the order and the savings hold. The best-plan catalogue (D9 §5.17) now holds every slot to the margin, not the reserve, and the optimum it solves has no reserve to buy; so the share `hot_water` captures falls where its reserve is dear, `rising` 0.967 → 0.716 and `negative_night` 0.971 → 0.948, and `site` on `two_level` (all three ceilings), `5kW/negative_night` and `5kW/no3` by under 0.02. `baseline.json` is re-recorded for `hot_water/*` and `site/*`. Affects D5 §5.13, §6, §9 37; `tests/optimality/test_hot_water.py`, `baseline.json`; `docs/strategies.md`, `docs/appliances/water_heater.md`.
**Rejected:** lowering `reserve_kwh` (2 kWh saves 79 NOK under Norgespris but 155 NOK on spot, against 57 and 216, and has 21 cold hours against 8.5–12); making `hot_water` the default (no new evidence about the households `deadline_fill` serves, D-0743); spot as a tie-break under Norgespris (it saves no money on the bill); a fixed "cheap hours" threshold such as the bottom third of the day (a flat day has none and a spread day too many; "nothing later is cheaper" needs no number).


### D-0871 · A tank buys in quarter-hours, a battery plans on a 0.1 % grid, and the best plan keeps what ours kept

Measured on the best-plan catalogue (D9 §5.17), 14 Nov 2026. Three findings, each with its own fix.

| finding | measured | fix |
|---|---|---|
| The tank and site optima ended the tank on its margin and were credited nothing for the heat ours left in it | `hot_water` scored over the optimum on 8 of 13 days and `site` on 24 of 39; `rising` read 72 % where the same-end optimum is 0.3 % cheaper | the optimum must end the tank no emptier than ours did |
| `hot_water`'s 30-minute blocks bought a dear quarter next to a cheap one | same-end gap: sawtooth 7.1 %, volatile 5.0 %, double peak 3.4 %; against the best 30-minute schedule ours was already optimal on every day | `min_block_min` 15 for the tank, derived as `max(15, min_on_s / 60)`. Planned starts stay inside D-0777's 24 a day: at most 36 in the 48-hour catalogue, though a flat day doubles its starts (18 → 36) for no saving |
| A battery's level grid of 0.5 % of capacity ended each peak at 23.5 % against the reserve's 20 % | `peak_shave` 95.7–97.7 % of the optimum | 0.1 %, up to 1 001 levels: every case ≥ 99.2 %; about 1.7× the battery's planning time |

The ratchet in `tests/optimality/baseline.json` moves down for 32 entries, all `hot_water/tank300/*` and `site/*`: their yardstick moved, not the strategies. On it `hot_water` captures 93–100 % and `site` 87–100 %, no share is over 1, and the three `site/*/falling` days now fill the car. A tank derived before keeps its stored 30 (INV-66) until **Change setup** is saved. Affects D4 §6.3, D5 §5.13, §5.14, §6.
**Rejected:** a finer grid for `heat_capacitor` (`_RESOLUTION_K` 0.04 → 0.01 changed none of its six weakest cases, whose step is the thermostat's); 15-minute blocks only where prices change inside the hour (a rule on the curve's shape for a gain the planner already finds itself); a joint plan for the site (R16, INV-33, the owner's call).

### D-0872 · The canary asks Datahub once a minute

Since 2026-11-04 Energi Data Service answers a second `DatahubPricelist` request within 60 s with a 429 (`Retry-After` counts down from 60; `Elspotprices` allows one in 300 s). Measured 16 Nov 2026. The canary asks it once per Danish area, 33 distinct queries for 34 areas, so its 5/20/60 s backoff ran out on most of them and the nightly `tariff-sources` job hit its 30-minute limit every night from 4 Nov.

| change | why |
|---|---|
| `CanaryHttp` waits 61 s between two `DatahubPricelist` requests (`PACED`) | the server's own window; the 429 backoff stays for a stray one |
| the job's limit 30 → 60 min | Denmark alone now takes about 34 min; the other ten countries about 8 |
| `_rounded` rounds Datahub half up, not half even | Aal El-net's 0.11625 is 0.1163 on elpris.dk; half even made 0.1162 and a finding every night since 2 Nov |

A household's renewal asks Datahub once and is untouched (D-0571).
**Rejected:** one query for every code at once, served to each area by the canary (it would replay the API's `start` and `limit` rules, not test them); checking a sample of areas a night (a changed tariff would go unseen for days).

### D-0873 · Eltariff calendar patterns of dates

Falu Elnät (556002-8473) answered with two date-list patterns on 16 Nov 2026, and every one of its tariffs was refused, since a pattern with `dates` was refused wherever used. Its peak window is weekdays 07–19, November to March, excluding both.

| pattern | dates | read as |
|---|---|---|
| `holidays` | 90, 2025–2030: Sweden's public holidays plus 24 and 31 Dec | the country's holidays (`HolidayMode.EXCLUDE`); our SE calendar lacks the two eves, which are then read as peak days, the cautious side |
| `peak_exemptions` | 23, 24 Dec 2025 – 15 Jan 2026, after storm Johannes | ignored: every date is before the fetch |

Any other date list, or one with a date still to come, is refused as before, since `TimeFilter` holds weekdays and holidays, not dates. A past-only pattern that a period includes is refused too: it prices nothing. Affects D13 §5.11's `eltariff` row and `docs/tariffs.md`.
**Rejected:** matching a dated pattern to the country's holidays by its dates rather than its reference (the eves already differ, so a match would need a tolerance to tune); dropping a future exemption (the copy would state a window that is wrong on those days, with nothing to show it).

### D-0874 · The route holds on the store's own loss where τ's band put `C/τ` above it

On 21 Nov 2026 the live living-room foil ("Gulvvarme stua", 30 m², 1.74 kW, floor probe) was planned at 0.435 kWh every quarter-hour, 74 kWh over the horizon, while the meter showed 0.1-1.3 kWh a day. Its calibration had passed (D-0856): 59 W at a 22.6 K drive, so UA 2.6 W/K and `τ = 0.9 kWh/K / 2.6 W/K = 345 h`, clamped to the floor probe's 6 h (D-0778, D-0863). `holding.py` held on the 2.6 W/K. The route did not: `_model` set `loss = C·1000/τ` = 150 W/K, 57× the measured one, and held the target at the nameplate. The plan showed it whenever the worth gate let the route run, as the first plan after that day's restart did.

| point | choice |
|---|---|
| loss | `C·1000/τ` as before, unless the store's own coefficient (fitted, calibrated or answered: `_loss`, the one `holding.py` reads) is lower. A τ clamped from above is exactly that case |
| capacity | `loss·τ/1000`, so the route stays one node: holding at the measured draw, coasting at the clamped τ. Unclamped, it is the store's `C` again |
| unchanged | a loss above `C/τ` (the optimality catalogue's `room40` answers 100 W/K beside a 40 W/K `C/τ` and is simulated on `C` and τ), `_tau`'s precedence, `holding.py`, the fits and their bounds |

On the live foil the route now holds at 2.6 × 26 K = 68 W against 1 739 W (`test_08_a_clamped_tau_keeps_the_measured_loss`).

**Rejected:** the store's own loss always (43 optimality cases fell under 0.97 of the best plan, `room40` to 0.92: its configured loss is not what its simulator loses); keeping the store's 0.9 kWh/K beside the lower loss (a fall of 1 K would be priced at 57× what the dynamics charge to recover it, so the route would sit at `lo`); lifting the clamp for calibrated fits (D-0863: TV-stua at 279 h planned eco for 14 h on a probe that falls 1 K in 45 minutes); a two-node floor model (v1.x, D-0778).

### D-0875 · A price source is dead when a day it owes is 24 h late, and the repairs watch reconciles after a restart

Found on the house, 22 Nov 2026: `price_source_dead` for `nordpool_action` raised 20 Nov 12:08:34 UTC and still up two days later, while every day's prices had arrived.

| finding | measured | fix |
|---|---|---|
| The dead rule took the age of the newest slot's `fetched_at`. A source asked once a day is then 24 h old every day just before its next fetch | the fetches of 19 and 20 Nov landed at 12:07:58 and 12:16:42 UTC; the 12:08:34 attempt saw 24 h 0 min 36 s | `overdue_since`: a day falls due at the source's publication the day before, or its local midnight without one; dead when a due day is missing for 24 h |
| `RepairsWatch.active` lives in memory and HA persists the issue, so an issue raised before a restart was never cleared after it | the issue outlived the recovery and every restart since | the watch's first evaluation reports every row, raising or clearing it |

**Rejected:** raising `SOURCE_DEAD_H` to 25 or 26 h (moves the edge, a late publication still crosses it); counting from the first failure since the last success (in memory, so a restart restarts the clock; the store already holds what was owed).

### D-0876 · A publication carries its zone loaded, not its key

Found in the HACS review (hacs/default#16574): `ZoneInfo(publication.tz)` ran in the event loop at every schedule, fetch and overdue check. With a market zone other than the house's, the first call reads tzdata from disk in the loop, and a typo in `publication_tz` raised there.

| point | choice |
|---|---|
| type | `Publication.tz` is a `tzinfo`; `core/pricing/schedule.py` and `providers/prices/base.py` load nothing |
| where | the source's constructor, through `MarketClock.publication`. `build_site` builds every source in the executor, as it does the site's own zone |
| unknown override | the market's own zone and a logged warning; prices keep arriving |

**Rejected:** `await dt_util.async_get_time_zone` in `async_setup_entry` (the zones would be resolved apart from the sources that own them and threaded through `build_site`, for the same single off-loop load); refusing the entry on a typo (a wrong Advanced field would stop the whole site).

### D-0877 · A copy past its end is not compared, Ei's last figures stand until the new ones, and an ending copy renews weekly

The dashboard (issue 6) listed five Swedish companies on 28 and 30 December 2026: Eltariff's 2027 prices on Sunday 3 January against Ei's 2026 figures, which end on 31 December. Reading them showed four faults of ours around the new year.

| fault | now |
|---|---|
| the canary priced a copy after its `valid_to` | only days both copies cover are compared |
| `ei_household` listed only companies with figures for the calendar year: on 1 January, none, until Ei publishes | last year's figures stand while the file has none for this year; a file two years old still lists nobody |
| `renew_at` stayed at a week before the end, so a renewal in the last week or later came back an hour later, every hour | once a week from then on |
| `se` had no energiskatt for 2027 | 36.2 öre, 26.6 in the north ([Skatteverket](https://www.skatteverket.se/foretag/skatterochavdrag/punktskatter/energiskatter/skattpael.4.15532c7b1442f256bae5e4c.html)) |

Cooperative Power's own server has answered 403 since 22 December, from GitHub and from Norway; it answered 404 before. That is acknowledged in `tools/tariff_canary_known.json`, not fixed. Affects D13 §5.7, §5.11, §9.1, §19 14, 24, 25.
**Rejected:** acknowledging the five rows - the next year's would be new figures again. Raising `tariff_stale` while Ei has not published - the household can do nothing about it, and it would show every January.

### D-0878 · New year's prices apply in January, not a month later

Every country module, source adapter and template read for 1 January 2027.

| fault | now |
|---|---|
| a copy fetched in December was asked for again up to a month later: 2026's grid prices well into January | no renewal is later than 2 January, and through January it is weekly; a later day already stored is brought forward |
| NO had no forbruksavgift or strømstøtte threshold for 2027 | 7.32 øre ([Storting](https://lovdata.no/dokument/STV/forskrift/2026-12-14-2941)), 79 øre ([forskrift](https://lovdata.no/dokument/SF/forskrift/2026-12-15-2909)); innsatssonen still pays none (særavgiftsloven § 17-4) |
| Norgespris stayed at the 40 øre typed at setup | `CountryModule.fixed_price` holds the state's figures, 40 øre and from 2027 45 ([forskrift](https://lovdata.no/dokument/LTI/forskrift/2026-12-15-2868)); a stored price equal to one of them follows them, any other stays |
| PL had no 2027 fees | OZE 6.40, cogeneration 3.41 PLN/MWh ([URE](https://www.ure.gov.pl/pl/urzad/informacje-ogolne/aktualnosci/13572,Prezes-Urzedu-Regulacji-Energetyki-zatwierdzila-taryfy-na-sprzedaz-przesyl-i-dys.html)) |
| RO's cogeneration contribution was September's | 0.0157 from November, 0.0122 from January, as reported; ANRE's comparator states 0.0122 |
| GB went back to 5 % on 1 April | 0 % to 30 June 2027, extended at Budget 2026 ([Notice 701/19](https://www.gov.uk/guidance/vat-on-fuel-and-power-notice-70119)) |
| `esios` read a holiday's file as a working day's, every hour at P3, and stored a flat tariff | national holidays are skipped, a one-price file is refused, and the version is dated by the file's year |

Unchanged for 2027: VAT in every EU module (TEDB asked for 2027-01-01; France's budget dropped the voted 5.5 %), CH's 8.1 % and netzzuschlag, RO's excise, DK's elafgift, SE as D-0877. The rates decided a year at a time carry `until`, so `tools/preset_age.py` lists them from the summer before.

Norgespris ends with its price period and is ordered again, by 20 January for the year from the 1st. PowerPlan cannot see whether it was; the user page says so. Affects D1 §5.4, D13 §9, §10, §19 26-29.
**Rejected:** migrating the stored 0.40 to 0.45 - the last days of 2026 and January's look back at December would be priced wrong. Dropping to spot on 1 January until the household confirms - wrong for everyone who orders again.

### D-0879 · A room's limits are distances from the household's setpoint

Issue #42: a cabin's heating mode sets the thermostat from 23 to 12 °C on Away. PowerPlan adopted 12 as the target, clamped it to its fixed minimum and wrote 22 back.

| point | choice |
|---|---|
| what is stored | `colder_k` and `warmer_k` for floors, panel heaters and heat pumps, in place of the fixed minimum and maximum. A tank keeps those |
| where they become temperatures | one pure function, `core/loads/limits.py::with_limits`, wherever `comfort_c` can move; the engine rebuilds kind and store on that tick |
| absolute still | 5 °C and the covering's maximum, now stored as `cover_max_c` |
| INV-55 | holds: the household's setpoint is configuration. Schedule, night and presence still move the target only |
| the two numbers | written to the subentry. Restored values would have fought the gear flow and this migration, which had to read the old ones from the restore state |
| `eco_k` | the energy-saving setpoint follows too: it stayed 20 °C with the target at 12, so a pause would have heated the room |
| the floor's `warmer_k` | 2 K. The plan banks at most 1 (`bank_k`), so a new floor is steered as before |

Affects D4 §5.8, §5.17, §6.1, §6.4, §6.5, §9 73-74, D8 §5.5, §5.16, HLD INV-55.
**Rejected:** see D4 §11: distances next to the fixed limits, a fixed guard under them, and not counting a raised setpoint as a violated floor. Also recalculating only when the dial is adopted: the comfort number and the gear flow move the target too.
