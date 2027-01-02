<!-- kind: reference -->
[PowerPlan docs](../README.md) › Reference › [Appliances](README.md) › Floor heating

# Floor heating

Electric floor heating PowerPlan warms in cheap hours, storing heat in the floor so the room stays at comfort through expensive ones.

## What it needs

A floor thermostat Home Assistant shows as a climate entity, such as a Heatit Z-TRM. PowerPlan finds its floor sensor and its eco mode by itself.

<a name="device"></a>
## Which device is it?

Pick the device that controls it. If you do not see it, check that Home Assistant can switch or set it.

<a name="match"></a>
## Is this the right device?

Shown only when PowerPlan knows more than one way of talking to the device. Choose one; the best fit is already selected. Which entity PowerPlan reads and controls is checked on the next step.

## Data points

What PowerPlan reads and controls on this appliance, and what it does without each one. The [data points step](README.md#data-points) finds them on the device and asks for the rest.

<!-- generated:begin data_points:floor_heating · tools/docs.py writes this block; change the needs or strings.json, not this table -->
| Data point | Needed | What it is for | Without it |
|---|---|---|---|
| Setpoint | Required | The temperature the device is set to - what PowerPlan changes. | PowerPlan cannot control it. |
| Temperature | Required | The temperature the device measures. | PowerPlan cannot plan the heat. |
| Floor temperature | Recommended | The floor's own temperature, which the plan heats the floor by. | The plan uses the room temperature instead. |
| Lowest floor temperature | Recommended | The thermostat's lowest floor temperature, which it keeps by itself. | The lowest temperature holds only while PowerPlan runs. |
| Power | Recommended | What the appliance draws right now, in watts. | PowerPlan uses a typical figure per square meter and cannot measure it. |
| Energy | Optional | The appliance's energy meter, in kWh. | Energy is counted from the power instead. |
| Outdoor temperature | Optional | The temperature outside. | Your home's outdoor temperature is used. |
| Mode select | Required when PowerPlan sets its mode | The thermostat's mode: heating or energy saving. | PowerPlan cannot switch it to energy saving. |
| Eco setpoint | Recommended when PowerPlan sets its mode | The temperature the thermostat holds in energy-saving mode. | The thermostat keeps its own energy-saving temperature. |
| Hysteresis | Optional when PowerPlan sets its mode | How far the temperature may swing before the thermostat switches. | The thermostat keeps its own setting. |
<!-- generated:end data_points:floor_heating -->

<a name="questions"></a>
## About {name}

Answer what you know. Every other setting is worked out from these answers and shown under **Advanced**.

Where the floor's temperature and power are already in Home Assistant's history, PowerPlan measures how fast the floor cools when it is off and how much it draws. Those numbers replace the typical ones, and the review says how many days they came from. You can change them under **Advanced**.

When the floor's cooling measurement is too thin to use, as for a floor in a room another heat source keeps warm, and PowerPlan has at least 7 days of what the floor draws, it works out the floor's heat loss from that draw instead: the draw divided by how much warmer the floor is than outdoors, and the cooling time from that loss. A floor that holds on 12 watts is planned as one that holds on 12 watts, not on the typical figure. The review says "measured: holds on 12 W", and a measurement that passes later replaces it.

Without history, a heating foil under wood, laminate, vinyl or carpet is taken to draw 60 W per square meter, and a mat under tiles 120. A foil warms the room more than the floor. When the thermostat regulates on the floor sensor, PowerPlan accepts a measured cooling time between 20 minutes and 6 hours. When it regulates on the room's air, it accepts 5 hours to 500 hours, because the room's air follows the building. A number outside that range is shown on the review but not used.

Since v0.0.11, a foil floor measured on the room's air can keep a cooling time over 48 hours; before, such a number was refused. Since v0.0.11, a foil floor's measured power is used even when it is far from the typical figure, and a foil floor set up before then at the mat figure, 120 W per square meter, is moved to 60 when you update.

Where the thermostat's setpoint is in Home Assistant's history, a temperature it held for at least half of the last 14 days is the comfort temperature, and is not asked. It is never taken from a thermostat PowerPlan has already controlled, since then the history is PowerPlan's own.

<!-- generated:begin questions:floor_heating · tools/docs.py writes this block; change the questionnaire or strings.json, not this table -->
| Question | What it asks |
|---|---|
| Room | Which room this heats, which sets the comfort and floor temperatures below. |
| Floor covering | What is on the floor, which sets how it stores and gives off heat. |
| Heating type | What is under the floor. |
| Area | The heated area, in square meters. |
| Sensor | Which sensor the thermostat regulates on. |
| Comfort temperature | The temperature you want when home; blank uses the room's usual. |
| Colder than the setpoint, at most | How many degrees under the setpoint the room may fall; blank uses the room's usual. |
| Warmer than the setpoint, at most | How many degrees over the setpoint PowerPlan may warm the room; blank uses the usual. |
| Advanced › Screed depth | Advanced: millimeters of screed over the cable. |
| Advanced › Heat loss | Advanced: watts lost per kelvin to the outside. |
| Advanced › Coast time | Advanced: hours for the floor's heat to fall by two thirds when off. |
| Advanced › Thermostat swing | Advanced: the thermostat's own hysteresis. |
| Advanced › Minimum on | Advanced: seconds a switch stays on at least. |
| Advanced › Minimum off | Advanced: seconds a switch stays off at least. |
| Advanced › Command interval | Advanced: seconds between two writes to the device. |
| Advanced › Follow presence | Advanced: lower the target when nobody is home. |
| Advanced › Save while asleep | Advanced: lower the target 1 K through the quiet hours. |
| Advanced › Weekly schedule | Advanced: a schedule helper – on is comfort, off is the vacation level. |
| Advanced › Arrival calendars | Advanced: calendars whose next event is an arrival, a deadline for the comfort target. |
<!-- generated:end questions:floor_heating -->

PowerPlan never lowers the temperature unless you ask. **Save when nobody is home** lowers the target 3 °C while everyone is away, and **Save while asleep** lowers it 1 °C through the quiet hours you set for notifications, 22:00 to 07:00 unless you changed them. Both are off for a new appliance. You turn them on under **Advanced** as **Follow presence** and **Save while asleep**, or later with the switches on the appliance, and neither goes under the lowest temperature. The temperature is back at comfort when the quiet hours end.

> [!NOTE]
> Since v0.0.11, **Save when nobody is home** is off for a new appliance, and **Save while asleep** is new. An appliance set up before keeps its **Save when nobody is home** as it was.

<a name="questions_followup"></a>
## How far should preheat go?

The floor heating has no follow-up question.

## The plan

By default the floor is warmed a little before the price rises, coasts through the expensive hours, and heats again after. It stays off through hours your home has no room for, after warming just enough beforehand to last them. Through hours where the price does not change it holds comfort. It coasts at most half a degree under comfort and warms at most a degree over it. It never goes further from the setpoint than you allow, and never above what the covering allows. PowerPlan tells the thermostat of a new floor at most every 20 minutes. The other plans it offers are listed on [Appliances](README.md#floor_heating); each is explained on [Plans](../strategies.md).

## Everyday use

Put several floors in a group so they take turns when an hour is tight, as [Circuits, groups and rooms](../circuits-groups-rooms.md#group) explains.

## Limits

<a name="limits"></a>
### How far from the setpoint

The limits follow the thermostat. **Colder than the setpoint, at most** is how far under it the room may fall, and **Warmer than the setpoint, at most** how far over it PowerPlan may warm it. With 2 degrees each way, a setpoint of 25 °C gives 23 to 27, 20 gives 18 to 22, and 12 gives 10 to 14. So a heating mode or an automation that turns the thermostat down is followed at once.

You start with 3 degrees colder in a bathroom, living room and kitchen, 2 in a hall and 1 in a bedroom, and 2 degrees warmer.

Two limits never move: PowerPlan aims for no less than 5 °C, and for no more than the floor covering allows.

If you turn the thermostat up by more than the colder distance, the room is suddenly under its limit. PowerPlan then heats it at once, over your capacity target if it has to. Turn it up in smaller steps, or allow a larger distance, to avoid that.

> [!NOTE]
> Since v0.0.24, the two limits follow the setpoint. Before, they were two fixed temperatures, so a thermostat turned down to 12 °C was put back up to its minimum. An appliance set up before is converted from the limits it had. If its thermostat was outside them at the update, on Away for example, it gets the usual distances. **Never colder than** and **Never warmer than** are gone from this appliance, so an automation that sets them has to set the two new entities instead.

### What the covering allows

The highest floor temperature depends on the covering: 30 °C for tiles in a bathroom, 29 °C for tiles in other rooms, and 27 °C for wood, laminate, vinyl and carpet. PowerPlan sets the thermostat's own floor limit, so the floor is safe even if PowerPlan stops.

Since v0.0.11, a floor under vinyl or carpet is limited to 27 °C instead of 28, and tiles to 29 °C outside a bathroom instead of 30. A floor set up before keeps its numbers until you open **Change setup** on it and save.

On **Heat capacitor**, the energy-saving setpoint is your comfort temperature minus the coast, 0.5 °C by default, and never under the coldest you allow. A pause switches the thermostat to energy saving, so the thermostat itself keeps the floor there. When you change the comfort temperature, the energy-saving setpoint follows within 15 minutes.

> [!NOTE]
> Since v0.0.11, PowerPlan writes the thermostat's lowest floor temperature and its energy-saving setpoint while it controls the floor: at start and when the floor is added, then it checks them once a day. A setting that does not take is tried again every 15 minutes, and a [repair](../troubleshooting.md#provision_refused) says so if the thermostat keeps refusing. In trial mode nothing is written. Before v0.0.11, both stayed at the thermostat's own values.

**See also:** [Appliances](README.md) · [Plans](../strategies.md) · [Devices](../devices.md)
