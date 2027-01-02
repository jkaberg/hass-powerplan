<!-- kind: reference -->
[PowerPlan docs](../README.md) › Reference › [Appliances](README.md) › Panel heater

# Panel heater

A panel heater or another radiator PowerPlan pauses in the hours where pausing costs least comfort.

## What it needs

A thermostat, or a smart plug with a power sensor.

<a name="device"></a>
## Which device is it?

Pick the device that controls it. If you do not see it, check that Home Assistant can switch or set it.

<a name="match"></a>
## Is this the right device?

Shown only when PowerPlan knows more than one way of talking to the device. Choose one; the best fit is already selected. Which entity PowerPlan reads and controls is checked on the next step.

## Data points

What PowerPlan reads and controls on this appliance, and what it does without each one. The [data points step](README.md#data-points) finds them on the device and asks for the rest.

<!-- generated:begin data_points:radiator · tools/docs.py writes this block; change the needs or strings.json, not this table -->
| Data point | Needed | What it is for | Without it |
|---|---|---|---|
| On/off switch | Required when PowerPlan turns it on and off | The switch that turns the appliance on and off. | PowerPlan cannot control it. |
| Temperature | Recommended | The temperature the device measures. | PowerPlan can only pause it in expensive hours, not heat ahead. |
| Power | Recommended | What the appliance draws right now, in watts. | The rated power stays your answer and is not measured. |
| Energy | Optional | The appliance's energy meter, in kWh. | Energy is counted from the power instead. |
| Setpoint | Required when PowerPlan sets its temperature | The temperature the device is set to - what PowerPlan changes. | PowerPlan cannot control it. |
<!-- generated:end data_points:radiator -->

<a name="questions"></a>
## About {name}

Answer what you know. Every other setting is worked out from these answers and shown under **Advanced**.

Where the room's temperature and the heater's power are already in Home Assistant's history, PowerPlan measures how much the heater draws and how fast the room cools when it is off. Those numbers replace the typical ones, and the review says how many days they came from. You can change them under **Advanced**.

If the room's cooling measurement is too thin to use, and PowerPlan has at least 7 days of what the heater draws, it works out the heat loss from that draw instead, so a room kept warm by other heat is planned on what it really takes. The review says "measured: holds on 12 W". A cooling measurement that passes later replaces it.

Where the thermostat's setpoint is in Home Assistant's history, a temperature it held for at least half of the last 14 days is the comfort temperature, and is not asked. It is never taken from a thermostat PowerPlan has already controlled, since then the history is PowerPlan's own.

<!-- generated:begin questions:radiator · tools/docs.py writes this block; change the questionnaire or strings.json, not this table -->
| Question | What it asks |
|---|---|
| Heater type | What kind of heater this is. |
| Room | Which room this heats, which sets the comfort and floor temperatures below. |
| Control | Whether PowerPlan controls a plug or a thermostat. |
| Power | The appliance's power draw, in watts. |
| Area | The heated area, in square meters. |
| Comfort temperature | The temperature you want when home; blank uses the room's usual. |
| Colder than the setpoint, at most | How many degrees under the setpoint the room may fall; blank uses the room's usual. |
| Warmer than the setpoint, at most | How many degrees over the setpoint PowerPlan may warm the room; blank uses the usual. |
| Advanced › Minimum on | Advanced: seconds a switch stays on at least. |
| Advanced › Minimum off | Advanced: seconds a switch stays off at least. |
| Advanced › Command interval | Advanced: seconds between two writes to the device. |
| Advanced › Follow presence | Advanced: lower the target when nobody is home. |
| Advanced › Save while asleep | Advanced: lower the target 1 K through the quiet hours. |
| Advanced › Weekly schedule | Advanced: a schedule helper – on is comfort, off is the vacation level. |
| Advanced › Arrival calendars | Advanced: calendars whose next event is an arrival, a deadline for the comfort target. |
| Advanced › Run now lasts at most | Advanced: how many hours Run now lasts before it turns itself off. |
<!-- generated:end questions:radiator -->

PowerPlan never lowers the temperature unless you ask. **Save when nobody is home** lowers the target 3 °C while everyone is away, and **Save while asleep** lowers it 1 °C through the quiet hours you set for notifications, 22:00 to 07:00 unless you changed them. Both are off for a new appliance. You turn them on under **Advanced** as **Follow presence** and **Save while asleep**, or later with the switches on the appliance, and neither goes under the lowest temperature. The temperature is back at comfort when the quiet hours end.

> [!NOTE]
> Since v0.0.11, **Save when nobody is home** is off for a new appliance, and **Save while asleep** is new. An appliance set up before keeps its **Save when nobody is home** as it was.

<a name="questions_followup"></a>
## How far should preheat go?

The panel heater has no follow-up question.

## The plan

By default PowerPlan keeps the room at comfort and lets it fall at most half a degree in expensive hours, then heats again when the price falls. A heater with its own thermostat may also be warmed up to 2 °C above comfort before a price rise; one on a plug only pauses. A move must save at least 10 % of the heat it moves. The room is never let further under the setpoint than you allow. The other plans it offers are listed on [Appliances](README.md#radiator); each is explained on [Plans](../strategies.md).

## Everyday use

Put a panel heater in a room with a heat pump, and PowerPlan heats with the cheaper one, as [Circuits, groups and rooms](../circuits-groups-rooms.md#room) explains.

## Limits

<a name="limits"></a>
### How far from the setpoint

The limits follow the thermostat. **Colder than the setpoint, at most** is how far under it the room may fall, and **Warmer than the setpoint, at most** how far over it PowerPlan may warm it. With 2 degrees each way, a setpoint of 25 °C gives 23 to 27, 20 gives 18 to 22, and 12 gives 10 to 14. So a heating mode or an automation that turns the thermostat down is followed at once.

You start with 3 degrees colder in a bathroom, living room and kitchen, 2 in a hall and 1 in a bedroom, and 2 degrees warmer, which is also the most you can choose.

PowerPlan never aims for less than 5 °C, whatever the setpoint. On a plug, the setpoint is **Comfort temperature** on the appliance.

If you turn the thermostat up by more than the colder distance, the room is suddenly under its limit. PowerPlan then heats it at once, over your capacity target if it has to. Turn it up in smaller steps, or allow a larger distance, to avoid that.

> [!NOTE]
> Since v0.0.24, the two limits follow the setpoint. Before, they were two fixed temperatures, so a thermostat turned down to 12 °C was put back up to its minimum. An appliance set up before is converted from the limits it had. If its thermostat was outside them at the update, on Away for example, it gets the usual distances. **Never colder than** and **Never warmer than** are gone from this appliance, so an automation that sets them has to set the two new entities instead.

### On a plug

A plug has no temperature: PowerPlan then relies on the room's temperature sensor, or on time.

**See also:** [Appliances](README.md) · [Plans](../strategies.md) · [Devices](../devices.md)
