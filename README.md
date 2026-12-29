![PowerPlan](https://raw.githubusercontent.com/jkaberg/hass-powerplan/main/docs/images/brand/logo.png)

[![CI](https://github.com/jkaberg/hass-powerplan/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jkaberg/hass-powerplan/actions/workflows/ci.yml)
[![Nightly](https://github.com/jkaberg/hass-powerplan/actions/workflows/nightly.yml/badge.svg)](https://github.com/jkaberg/hass-powerplan/actions/workflows/nightly.yml)
[![Release](https://img.shields.io/github/v/release/jkaberg/hass-powerplan?include_prereleases&sort=semver)](https://github.com/jkaberg/hass-powerplan/releases)
[![Home Assistant Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![Home Assistant 2026.3 or newer](https://img.shields.io/badge/Home%20Assistant-2026.3%2B-18BCF2.svg)](https://www.home-assistant.io/)
[![Discussions](https://img.shields.io/github/discussions/jkaberg/hass-powerplan)](https://github.com/jkaberg/hass-powerplan/discussions)
[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/jkaberg)

PowerPlan decides when your home's big appliances run. It moves the car charger, water heater, floor heating, heat pump and home battery into the cheapest hours. It also keeps every hour under the capacity step on your grid bill, and the home under its main fuse.

I built it for my own house in Norway, where the grid fee follows the highest hours each month. It runs there every day, and the dashboard shows what it plans and why.

![PowerPlan dashboard](https://raw.githubusercontent.com/jkaberg/hass-powerplan/main/docs/images/dashboard-stack.png)

## What it does

- **Plans up to two days ahead.** Each appliance gets the cheapest hours that still have it ready in time. Tomorrow's prices are used as soon as they are published.
- **Keeps each hour under your capacity step.** The meter is read every few seconds, and when the hour heads over your target, the least important appliance pauses first.
- **Protects your fuses.** The main fuse and each circuit's fuse come before any price or plan.
- **Keeps your home comfortable.** No room, floor or water tank drops below its lowest temperature, and the car is charged by the time it leaves.
- **Fetches your grid tariff** from the regulator or the grid companies in many countries, with VAT and taxes by date and region. Where no source covers yours, you type it in from your bill.
- **Reads your electricity price** from Nord Pool, ENTSO-e, Tibber, Octopus Energy, Energi Data Service and other integrations, and adds what your supplier charges on top.
- **Uses your solar panels and home battery.** Solar power you would otherwise sell can charge the car or heat water, and the battery can shave peaks or buy low and sell high.
- **Saves only where you ask.** Heating never lowers the temperature unless you turn on saving while nobody is home, or while you sleep, for that appliance.
- **Counts cost and savings.** The month's cost is split by grid company, supplier and state, and each appliance's savings are measured against running without PowerPlan.
- **Works with your automations.** Entities, actions, events and a calendar of planned runs, so a button or a script can start or pause an appliance.

It starts in trial mode, where it only shows what it would do. Nothing is switched until you turn on **Automatic control**.

## Plans

Each appliance follows a plan, the way PowerPlan chooses its hours. Every kind of appliance starts on its default plan, and you can change it on the appliance. [Plans](https://github.com/jkaberg/hass-powerplan/blob/main/docs/strategies.md) explains each one.

<!-- generated:begin readme_plans · tools/docs.py writes this block; change the strategy registry, not this table -->
| Plan | Default for | Also offered for |
|---|---|---|
| Always | – | Dishwasher, washer or dryer, Home battery, Car charger, Floor heating, Something else on a switch, Heat pump, Panel heater, Water heater |
| Arbitrage | – | Home battery |
| Best save | – | Floor heating, Something else on a switch, Heat pump, Panel heater, Water heater |
| Cheapest hours | Something else on a switch | Car charger, Heat pump, Panel heater, Water heater |
| Deadline fill | Car charger, Water heater | Dishwasher, washer or dryer, Home battery, Floor heating, Something else on a switch, Heat pump, Panel heater |
| Heat capacitor | Floor heating, Heat pump, Panel heater | Water heater |
| Hot water | – | Water heater |
| Peak shave | Home battery | – |
| Run once | Dishwasher, washer or dryer | – |
| Schedule | – | Floor heating, Something else on a switch, Heat pump, Panel heater, Water heater |
| Surplus | – | Car charger, Something else on a switch, Water heater |
<!-- generated:end readme_plans -->

## Devices

PowerPlan recognizes these devices when you add an appliance, and steers each through its own Home Assistant integration. Anything else it steers through a thermostat, a switch or a power setting Home Assistant already has. [Devices](https://github.com/jkaberg/hass-powerplan/blob/main/docs/devices.md) says what each one needs.

<!-- generated:begin readme_devices · tools/docs.py writes this block; change the profile registry, not this table -->
| Appliance | Devices |
|---|---|
| Dishwasher, washer or dryer | any switch |
| Home battery | `anker_solix`, `e3dc_rscp`, `ecoflow_cloud`, `foxess_modbus`, `fronius`, `fronius_modbus`, `goodwe`, `growatt_server`, `homewizard`, `huawei_solar`, `marstek_local_api`, `marstek_modbus`, `saj_h2_modbus`, `sessy`, `sigen`, `solaredge_modbus_multi`, `solarman`, `solax_modbus`, `solax_modbus_sofar`, `solis_cloud_control`, `solis_modbus`, `sonnenbatterie`, `sungrow_modbus`, `tesla_custom`, `tesla_fleet`, `teslemetry`, `tessie`, `victron`, `victron_gx`, `victron_mqtt`, `zendure_ha`, any power or current setting |
| Car charger | `easee_ble`, `easee_cloud`, `goecharger_api2`, `ocpp`, `peblar`, `v2c`, `wallbox`, `zaptec`, any power or current setting |
| Floor heating | any thermostat |
| Something else on a switch | any power or current setting, any switch |
| Heat pump | any thermostat |
| Panel heater | any thermostat, any switch |
| Water heater | any thermostat, any switch |
<!-- generated:end readme_devices -->

## Requirements

- Home Assistant 2026.3 or newer.
- A power reading from your electricity meter, for example a HAN or P1 reader.
- Electricity prices in Home Assistant, for example the Nord Pool integration.
- Appliances Home Assistant can already switch or set.

## Installation

### Marketplace

For Home Assistant 2026.11 or newer, where HACS is built in as the Marketplace.

[![Open your Home Assistant instance and open PowerPlan in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=jkaberg&repository=hass-powerplan&category=integration)

1. Select the button above. Or go to **Settings** > **Marketplace** and search for **PowerPlan**.
2. Select **Install**, and confirm.
3. Restart Home Assistant if it asks you to.

### HACS

For Home Assistant 2026.10 or older.

[![Open your Home Assistant instance and open PowerPlan in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jkaberg&repository=hass-powerplan&category=integration)

1. Select the button above. Or open **HACS** and search for **PowerPlan**.
2. Select **PowerPlan**, then **Download**.
3. Restart Home Assistant.

### Manual

1. Download the source code (zip) from the latest [release](https://github.com/jkaberg/hass-powerplan/releases) and unpack it.
2. Copy `custom_components/powerplan/` into the `custom_components/` folder of your Home Assistant configuration. Create the folder if it's missing.
3. Restart Home Assistant.

A manual install doesn't update itself, repeat this for every release.

## Setup

[![Open your Home Assistant instance and start setting up PowerPlan.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=powerplan)

1. Select the button above. Or go to **Settings** > **Devices & services**, select **Add integration**, and search for **PowerPlan**.
2. Answer the questions about your home. Each one links to where you find the answer.
3. Leave **Start in trial mode** on at the last screen.

Most questions have **Don't know** or a default, and **Reconfigure** on the home changes any answer later. [Set up a home](https://github.com/jkaberg/hass-powerplan/blob/main/docs/setup.md) explains every question.

## After setup

1. Open PowerPlan under **Settings** > **Devices & services**, and select **Add appliance** on your home. Start with what draws the most: the car charger, the water heater, the floors and the heat pump.
2. Add the dashboard: go to **Settings** > **Dashboards**, select **Add dashboard**, and choose **PowerPlan**. Home Assistant 2026.3 and 2026.4 need one extra step, see [Dashboard](https://github.com/jkaberg/hass-powerplan/blob/main/docs/dashboard.md).
3. Watch the plans for a day or two, trial mode changes nothing.
4. When the plans look right, switch on **Automatic control** on your home.

## Documentation

- [Get started](https://github.com/jkaberg/hass-powerplan/blob/main/docs/get-started.md): from installed to the first plan
- [Set up a home](https://github.com/jkaberg/hass-powerplan/blob/main/docs/setup.md): every setup question and where to find the answer
- [Appliances](https://github.com/jkaberg/hass-powerplan/blob/main/docs/appliances/README.md) and [Devices](https://github.com/jkaberg/hass-powerplan/blob/main/docs/devices.md): what PowerPlan can steer
- [Dashboard](https://github.com/jkaberg/hass-powerplan/blob/main/docs/dashboard.md): what each card shows
- [Troubleshooting](https://github.com/jkaberg/hass-powerplan/blob/main/docs/troubleshooting.md): repairs and problems
- [All documentation](https://github.com/jkaberg/hass-powerplan/blob/main/docs/README.md)

## Help and feedback

- **Questions, setup help and ideas:** [Discussions](https://github.com/jkaberg/hass-powerplan/discussions). Check [Troubleshooting](https://github.com/jkaberg/hass-powerplan/blob/main/docs/troubleshooting.md) first.
- **Bugs and feature requests:** [Issues](https://github.com/jkaberg/hass-powerplan/issues). A bug report without a debug log and the diagnostics gets closed, see [Diagnostics and reporting a problem](https://github.com/jkaberg/hass-powerplan/blob/main/docs/troubleshooting.md#diagnostics) for how to get them.

PowerPlan is a spare time project. PRs are the best way to help, see [CONTRIBUTING.md](https://github.com/jkaberg/hass-powerplan/blob/main/CONTRIBUTING.md). If you want to [buy me a coffee](https://buymeacoffee.com/jkaberg) that's appreciated aswell :-)
