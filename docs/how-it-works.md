<!-- kind: understand -->
[PowerPlan docs](README.md) › Understand › How it works

# How PowerPlan works

What PowerPlan decides, in which order, and how often. Read this to understand why an appliance ran, waited or was paused.

<a name="priorities"></a>
## The order of priorities

When PowerPlan decides what each appliance may use, it asks five questions, always in this order:

1. **Limits.** The main fuse and each circuit's fuse are never exceeded. This comes before everything, whatever the price or the plan.
2. **The target.** The hour stays under the capacity step you chose, by pausing what can wait.
3. **Comfort.** No room falls below its lowest temperature, no tank below its lowest, and no car misses its departure if it can be avoided.
4. **The plan.** Within that, each appliance runs in the hours its plan chose, the cheapest ones.
5. **Your wishes.** **Run now**, priorities and presence decide the rest.

So a cheap hour never pushes the home over its fuse, and a plan never pauses a room below its lowest temperature.

<a name="plan"></a>
## The plan and the moment

PowerPlan works on two clocks.

- **The plan** is made every quarter of an hour, and when prices, presence, a setting, an appliance or your price set-up change, whether or not a car is plugged in. A plan that stays because the new one is not clearly better is shown with today's prices. It looks up to two days ahead and picks, for each appliance, the hours it should run in. It uses tomorrow's prices as soon as they are published, and estimates them until then.
- **The moment** is checked every few seconds, from the meter. If the hour is heading over the target, PowerPlan pauses appliances now, starting with the lowest priority, and lets them run again when there is room.

Heating is planned as a route through the temperature, not hour by hour. For a floor, a room or a heat pump PowerPlan looks at every temperature the appliance may have in every quarter of the next two days, and takes the cheapest way through. It warms ahead of a price rise, coasts through it and heats again after, but only inside the highest and lowest temperature you allow, and it holds comfort through hours where the price does not change. Every quarter of an hour it starts again from the measured temperature, so a plan under way is carried on, not forgotten.

A heat pump takes up to an hour and a half to respond, so it is planned by the hour: it changes its setpoint at most once an hour, and a price that moves every 15 minutes counts as its average over the hour. Its heat is priced by the outdoor temperature of each hour.

Working out the plan takes a fraction of a second for a home with many heating appliances. PowerPlan does it in a background thread, so Home Assistant does not wait for it, and one plan runs at a time. Triggers that arrive while a plan runs are answered by the next one.

The plan says what would be cheapest. The moment makes sure the home stays safe while the plan runs.

<a name="never"></a>
## What PowerPlan never does

- It never turns off a heat pump's power, or pauses one while it defrosts.
- It never lets a floor or a room fall further below your thermostat's setpoint than you allow, or a tank below the lowest temperature you set.
- It never writes to an appliance in trial mode, or while **Automatic control** is off.
- It never sends your data anywhere, except your postcode to your country's address register and the requests to fetch your grid tariff.

<a name="data_update"></a>
## How the data updates

| What | When |
|---|---|
| The meter's power and reading | as fast as your meter reports, usually every few seconds |
| Decisions for the moment | at most every few seconds, and at every hour change |
| The plan | every quarter of an hour, and when something changes |
| Tomorrow's prices | when the market publishes them, usually early afternoon |
| Your grid tariff | once a month, and with **Refresh the grid tariff** |
| Normal usage and each appliance's model | learned from the history every night |
| An appliance's power, hours, program, phases and comfort | measured from its history when you add it, and asked only when the history is too short or uneven |

A floor or a room whose cooling cannot be measured, because another heat source keeps its room warm, is planned on what it draws to hold its temperature, once PowerPlan has 7 days of it.

A learned value survives a season without data: when the history is too thin to measure it again, as for a floor in summer, PowerPlan keeps the last value it measured, for up to 400 days.

If the meter stops reporting, PowerPlan waits instead of guessing, and a repair says so. If prices are missing, it plans on estimated prices and says so on the price entities.

**See also:** [Capacity tariffs](capacity-tariffs.md) · [Savings](savings.md) · [Glossary](glossary.md)
