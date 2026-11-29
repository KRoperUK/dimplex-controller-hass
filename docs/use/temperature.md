---
description: How the Dimplex Hub integration writes a target temperature, why HVAC off reports 7 °C, and what the Dimplex cloud will not let you change.
---

# Temperature & schedules

## Setting a target

`climate.set_temperature` writes through `SetApplianceSetpointTemperature` — the same
endpoint the official app uses. It applies immediately and **does not touch your stored
timer schedule**.

```mermaid
sequenceDiagram
    autonumber
    participant HA as Home Assistant
    participant Cloud as Dimplex cloud
    participant App as Appliance

    HA->>Cloud: SetApplianceSetpointTemperature(21.0)
    alt accepted
        Cloud->>App: apply setpoint
        Cloud-->>HA: 200 OK
    else refused (some Quantum heaters)
        Cloud-->>HA: 403 Forbidden
        Note over HA: fall back rather than fail
        HA->>Cloud: rewrite timer periods to 21.0
        Cloud->>App: apply schedule
        Cloud-->>HA: 200 OK
    else unreachable
        Cloud-->>HA: timeout or 5xx
        Note over HA: raise an error, change nothing
    end
```

Only a **refusal** unlocks the fallback — HTTP 403, 405 or 501, meaning this appliance will
not accept the dedicated endpoint however many times you ask. A timeout or a 5xx is reported
as an error and nothing is written, because the schedule rewrite overwrites _every_ period:
before 4.1.0 a single dropped connection while nudging the target silently destroyed the
whole schedule. When the fallback does run it logs a warning naming the appliance and the
status, so it is visible rather than implicit.

Before 4.1.0 the integration only ever did the second path, which is why Quantum storage
heaters returned HTTP 403 and the write failed outright. The fallback is kept so no
appliance loses the ability to set a target, but on everything that accepts the dedicated
endpoint your schedule now survives a temperature change.

Targets move in the same steps as the official app's picker: **whole degrees on QRad**
heaters, 0.5 °C on other families. A value between steps (21.5 °C sent to a QRad by an
automation or a regulating thermostat, say) is rounded half-up to the nearest step before it
is written ([#366](https://github.com/KRoperUK/dimplex-controller-hass/issues/366)). The
setback target number uses the same step.

The accepted range comes from the appliance capability matrix, normally **7–30 °C**. Seven
is the frost-protection floor; the cloud's own pickers will not go below it. A setpoint
outside the entity's own limits is clamped to them before the first write (with a log
warning), and the boost preset's temperature goes through the same sanity check as the
read path, so the cloud's 255 "no target" sentinel becomes the default boost temperature
rather than a 255 °C write.

!!! warning "7 °C in Manual engages frost protection on a QRAD"
On observed QRAD firmware, setting exactly 7 °C while in Manual makes the cloud treat it
as the frost floor: frost protection engages and the entity reports **off**. Clearing
frost alone would leave the heater in User Timer, where it ignores setpoints and boost,
so turning it back on re-selects the Manual hold it was in, at 8 °C if the hold was
7 °C ([#367](https://github.com/KRoperUK/dimplex-controller-hass/issues/367)). That
memory is lost on a Home Assistant restart while the heater is in frost; then use the
**Operating mode** select. Prefer 8 °C and above for a low Manual hold.

## Why "off" reports 7 °C

Dimplex appliances have **no off mode**. What the official app calls "off" is frost
protection: a fixed 7 °C anti-freeze floor that stops pipes and rooms freezing while the
heater is otherwise dormant.

So `climate.turn_off` engages frost protection, and the entity then reports a 7 °C target.
That is correct, not a bug. `climate.turn_on` clears it again and, if the heater was in
Manual before frost engaged, re-selects Manual at its previous setpoint — the app leaves
frost the same way, by choosing a mode.

Turning off also clears boost and away first, so the appliance is not left holding a
conflicting mode. And if an appliance reports no live mode bits and an earlier release
parked it in the legacy frost/off _timer_ mode, turning on restores user-timer mode as
well — a live Manual hold is never rewritten.

## Advance vs boost

Both raise the temperature now, but they end differently.

|          | Boost                           | Advance                                           |
| -------- | ------------------------------- | ------------------------------------------------- |
| Duration | Fixed minutes you choose        | Until the next schedule period ends               |
| Target   | A temperature you choose        | The schedule's own target, unless you override it |
| Ends by  | Timer expiring                  | Schedule taking over                              |
| Use for  | "Warm this room up for an hour" | "Start this evening's heating early"              |

Advance is what the official app offers for Quantum and storage heaters, where an arbitrary
boost target is less meaningful than pulling the next charge/heat window forward.

Both are bits in the appliance's mode bitfield, and advance has no Home Assistant preset of
its own — see [Modes & presets](modes.md).

## Editing the weekly schedule

Partly supported, through actions rather than a UI. Home Assistant has no native shape for a
heater's weekly programme, so there is no schedule editor — but two writes are available:

- **`dimplex.set_period_setpoint`** changes one existing period's target temperature, matched
  on day and start time. The rest of the programme is untouched.
- **`dimplex.copy_schedule`** applies one appliance's whole schedule to other appliances on the
  same hub, timer mode included — the "make these three match that one" case.

Both are documented in the [actions reference](../reference/actions.md). Creating a period,
deleting one, or rewriting a week still needs the official Dimplex app; Home Assistant picks
up changes made there on the next schedule poll (every 15 minutes).

Read an appliance's periods from its diagnostic **Schedule** sensor first — its `periods`
attribute is the day / start / end / temperature of each, and `set_period_setpoint` only edits
a period that is already there.

## What the cloud will not let you do

- **No live wattage.** There is no power stream to read. Energy is
  [daily kWh history](energy.md), not a meter.
- **No schedule editor**, as above — only the two writes listed there.
- **Away tops out at 18 °C**, not the 7–30 °C a normal setpoint accepts. The official app's
  Away picker stops at 18 too, and the cloud silently reduces anything higher — so the
  integration clamps it locally and logs a warning, rather than letting your 21 °C become
  18 °C invisibly.
- **An empty appliance overview is a success response.** When heaters have not telemetered
  recently the cloud returns no appliances rather than an error, and entities go
  `unavailable`. This is common overnight and in summer.
- **Some Quantum heaters reject remote timer-mode and setpoint writes** with HTTP 403. The
  integration surfaces that as a readable error instead of a generic failure.

## Storage heaters behave differently

Charge-based appliances — Quantum and similar — store heat overnight and release it during
the day. Setting a target does nothing observable until there is stored charge to release,
so a change you make at midday may appear to have been ignored when it simply has nothing
to work with yet.

If you are testing behaviour on a storage heater, compare against the official app in the
same moment rather than against what a panel heater would do.

## Next

- [Actions](../reference/actions.md) — boost, away and advance with their fields
- [Entities](../reference/entities.md) — the climate entity and the schedule sensor
- [Automations](automations.md) — worked examples
