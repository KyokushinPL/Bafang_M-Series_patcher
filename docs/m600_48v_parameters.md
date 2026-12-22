# M600 48 V (46.7): stock parameters in plain numbers

Every value below was read from the stock image `CRX10NC4818i132046.7-28-2230-20201121.bin`
and, where marked **[emulated]**, checked by running the firmware's own code in the
emulator (Dec 2026).

## At a glance

| What | Stock value |
|---|---|
| Battery current limit | 18.0 A |
| Speed limit | set by the display / service tool |
| Assist levels | 0 to 5 (level 1 at switch-on) |
| Pedal-assist max per level | 35 / 55 / 76 / 88 / 100 % |
| Start window (after you start or resume pedalling) | 3.0 s, no level cap (curve alone) |
| Low-voltage cut, riding | 40.0 V |
| Low-voltage cut, at rest | 42.0 V |
| Power back on above | 46.0 V |
| Switch-on: no assist below | 44.0 V |
| Battery without data: power starts dropping at | 30 % charge |
| Phase advance | up to 15° at 18 A |
| Temperature fade starts | controller 70 °C, motor 130 °C |

## Assist levels

Percentages are of full motor demand; the 18 A battery current limit is always the
ceiling on top.

| Level | Throttle cap | Pedal-assist gain | Pedal-assist max (cap) | Effort boost from | Start value |
|---|---|---|---|---|---|
| 0 | 0 % (off) | n/a | 0 % (off) | n/a | n/a |
| 1 | 40 % | 7 | 35 % | 100 | 4.9 % |
| 2 | 55 % | 9 | 55 % | 90 | 4.9 % |
| 3 | 70 % | 11 | 76 % | 80 | 4.9 % |
| 4 | 85 % | 13 | 88 % | 75 | 7.3 % |
| 5 | 100 % | 15 | 100 % | 65 | 19.5 % |

- Throttle caps **[emulated]**: 1638 / 2252 / 2867 / 3481 / 4096 of 4096.
- Max (cap) **[emulated]**: 1433 / 2252 / 3112 / 3604 / 4096 of 4096. Assist never goes
  above it in normal riding (checked over torque 760 to 4100 mV at 40, 60 and 80 rpm).
- The display switches on at level 1 and offers 0 to 5 (C240 manual).

### How the firmware works out pedal assist

Every control cycle in normal riding, in this order **[emulated]**:

1. **Assist curve.** From 806 mV on the torque signal (750 mV = no force) assist rises
   in proportion to pedal force, at the level's gain. Below 806 mV the level gets the
   small fixed start value from the table. The rise is ×1.0 up to 10 km/h, ×1.2 up to
   15, ×1.3 up to 20, ×1.4 up to 25, ×1.5 up to 30, ×1.6 up to 35 and ×1.7 up to 60 km/h.
2. **Effort boost.** The firmware keeps a smoothed effort number:
   (torque mV − 901) × cadence rpm × 88 / 3195 × 10 / 95. It may be rider power in
   watts, but that is not proven. Above the level's "effort boost from" value, assist
   is multiplied by effort ÷ that value. At 150 or more it goes straight to the level's
   max. At 80 rpm the effort number reaches 150 at about 1550 mV, at 60 rpm at about
   1765 mV.
3. **Cap.** Assist is limited to the level's max.
4. **Low-cadence blend.** Below 71 rpm: assist × rpm × 50 / 4096 + 11 × (70 − rpm)
   (in units of 4096). At 60 rpm that is 73 % of the value plus 2.7 points; as cadence
   drops towards 0 it tends to 19 %.

Only in a short start window, the first 300 control cycles (about 3 s: one cycle every
10 ms, assuming the usual 8 MHz crystal) after you start or resume pedalling, the
firmware uses step 1 alone: no effort boost, no cap at the level's max and no
low-cadence blend. In that window the curve has one more switch: at its full-load point
(3599 / 3351 / 3103 / 2792 / 2606 mV, the stored 11878 / 11059 / 10240 / 9216 / 8601
divided by 3.3) it jumps to the level's max, which on levels 1 and 2 is lower than the
curve just before it. So a hard push in the window goes past the max on levels 1 and 2:
at 80 rpm, level 1 gives 34–41 % at 2400 mV and 42–51 % at 2800 mV, level 2 48–57 % and
59–71 % (5–15 km/h), against their 35 / 55 % max **[emulated]**. A lowered max doesn't
change this, because below the full-load point the window doesn't read it. Below about
2000 mV the window gives less than normal riding.

The patcher can change this window, off by default: a start-window cap per level
(stock 100 % on every level, i.e. no cap; ticking it in the app fills in the level max,
so the max holds from the first second) and the window length (stock 3.0 s; 0–5 s in
0.1 s steps, 0 = straight to normal riding as on M500 48 V). Neither changes normal
riding **[emulated]**.

Where the units come from: the torque signal in mV and the cadence in rpm are as the
CAN notes in the official [Bafang_M500_M600](https://github.com/OpenSourceEBike/Bafang_M500_M600) repo describe the torque-sensor frame `0x01F83100`; every
log there shows 750 mV at rest and holds no riding data. Speed is read in 0.1 km/h,
like the speed limit (not checked on the bike). Bafang's M600 manual and workbook name the same three inputs:
an integrated torque and cadence sensor plus a wheel speed sensor. How mV maps to real
pedal force (Nm) is not known, so judge feel on the bike.

![Assist output by level](img/m600_48v_assist_levels.png)

How to read it: one panel per level, blue at 80 rpm and orange at 60 rpm. Each level
climbs with pedal force, a bit steeper once the effort boost starts, then goes straight
to its max when the effort number reaches 150 and stays there. At 60 rpm the
low-cadence blend lowers every level. A thin dotted line marks an instant switch in the
firmware, not data in between.

Before that switch, level 2 gives about the same assist as level 3, even slightly more
(31.7 % against 31.0 % at 1500 mV and 80 rpm): levels 1 and 2 divide by 650 in the
curve, levels 3 to 5 by 1000. The levels only separate clearly at their max.

### Softening a level

Lower its **max**. In normal riding the effort boost brings each level up to its max
quickly, so the max sets how strong the level feels. The gain only shapes light
pedalling, before the effort number reaches 150. The app's max option changes all
three copies of the max in the firmware: the cap, the value used at effort 150, and the
curve's full-load value.

![Level 1: gain 5 against max 25 %](img/m600_48v_level1_gain.png)

## Speed and throttle

| What | Stock value |
|---|---|
| Speed limit | whatever the display / service tool sends (CAN frame 0x3203); not stored in the firmware |
| Assist fade | from the limit to limit + 2 km/h |
| Throttle mode | real throttle ride mode, same speed fade as pedal assist, capped per level (table above) |

## Power

| What | Stock value |
|---|---|
| Battery current limit | 18.0 A (464 counts) |
| Battery power at the limit (calculated) | about 860 W at 48 V, about 980 W at a full 54.6 V |
| Rated motor power (dealer manual) | 500 W |
| Phase advance | grows with current: 5° at 6 A, 10° at 12 A, 15° at 18 A (no cap above) |
| Power stage | 6 x HGN036N08S MOSFETs, 80 V |

## Battery voltages (13 cells in series)

| Threshold | Pack | Per cell |
|---|---|---|
| Cut while riding (battery current about 1 A or more) | 40.0 V | 3.08 V |
| Cut at rest (under about 1 A) | 42.0 V | 3.23 V |
| Power back on above | 46.0 V | 3.54 V |
| Switch-on: no assist if below | 44.0 V | 3.38 V |
| Charge estimate reads 0 % at | 40.0 V | 3.08 V |
| Over-voltage trip (error 07) | above 59.18 V | 4.55 V |
| Over-voltage clears | below 57.19 V | 4.40 V |
| Full charge (cell spec) | 54.6 V | 4.20 V |

- Cut / back-on values **[emulated]**: 41.98 / 39.98 / 46.01 V (one count = 0.024 V).
- How the cut works: after 100 checks in a row below the cut, the motor stops. It
  comes back only above the back-on voltage or after switching off and on.
- Common 18650 cells (Samsung 30Q/35E, LG MJ1, Molicel P28A) allow discharge down to
  2.5 V per cell.

## Charge estimate (battery that sends no data)

Resting voltage to charge %, **[emulated]**:

| Voltage | 40 | 40.5 | 41 | 42 | 43 | 44 | 45 | 46 | 47 | 48 | 49 | 50 | 51 | 52 | 53 | 54+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Charge % | 0 | 1 | 2 | 4 | 7 | 9 | 12 | 20 | 34 | 50 | 64 | 74 | 80 | 86 | 95 | 100 |

The estimate has no sag compensation: under load the voltage drops and the estimate
follows it down slowly, then climbs back after a rest **[emulated]**.

![Charge estimate](img/m600_48v_charge_estimate.png)

## Power by charge level (charge derate)

Power available as a share of full, **[emulated]**. A battery that sends no data is
treated as 0 °C and as the standard class, so it uses the **0–9 °C** column of
the first table. The class comes from the capacity the battery reports over CAN
(frame `0x3400`, bytes 0–1).

Below −10 °C every class gets the same, harsher caps; only a battery that reports its
temperature can get there:

| Charge | Below −10 °C |
|---|---|
| 0 % | 0 % |
| 1–10 % | 20 % |
| 11–20 % | 30 % |
| 21–50 % | 50 % |
| 51 % and up | 83 % |

`--battery-derate warm` treats every battery as 10 °C or warmer, so it removes this cap
and the −10 to −1 °C one too, also for a battery that reports a real cold temperature.

Standard class (reported capacity under 6,000 or 10,000–11,999; also every battery that sends no data):

| Charge | −10 to −1 °C | 0–9 °C | 10 °C and warmer |
|---|---|---|---|
| 0 % | 0 % | 0 % | 0 % |
| 1–10 % | 30 % | 30 % | 40 % |
| 11–15 % | 37 % | 37 % | 60 % |
| 16–20 % | 37 % | 37 % | 100 % |
| 21–30 % | 54 % | 74 % | 100 % |
| 31–40 % | 54 % | 100 % | 100 % |
| 41 % and up | 100 % | 100 % | 100 % |

![Charge derate, standard class](img/m600_48v_charge_derate.png)

Large-capacity class (reported capacity 12,000 or more):

| Charge | −10 to −1 °C | 0–9 °C | 10 °C and warmer |
|---|---|---|---|
| 0 % | 0 % | 0 % | 0 % |
| 1–5 % | 37 % | 37 % | 50 % |
| 6–10 % | 37 % | 37 % | 78 % |
| 11–20 % | 74 % | 74 % | 100 % |
| 21–30 % | 74 % | 100 % | 100 % |
| 31 % and up | 100 % | 100 % | 100 % |

Small-capacity class (reported capacity 6,000–9,999), harsher than the standard class:

| Charge | −10 to −1 °C | 0–9 °C | 10 °C and warmer |
|---|---|---|---|
| 0 % | 0 % | 0 % | 0 % |
| 1–5 % | 20 % | 20 % | 30 % |
| 6–10 % | 20 % | 30 % | 30 % |
| 11–20 % | 30 % | 37 % | 60 % |
| 21–40 % | 54 % | 75 % | 100 % |
| 41–50 % | 54 % | 100 % | 100 % |
| 51 % and up | 100 % | 100 % | 100 % |

The capacity is in the battery's own CAN units (12,000 would be 12 Ah if it is mAh).
The app's custom charge steps (`--charge-steps`) change only the standard class, 0–9 °C column.

## Temperature protection

Power available as a share of full, by the firmware's temperature reading
(taken to be °C, consistent with the 90 °C / 180 °C hard limits), **[emulated]**:

| Controller | Power | Motor | Power |
|---|---|---|---|
| below 70 | 100 % | below 130 | 100 % |
| 70–71 | 95 % | 130–134 | 90 % |
| 72–73 | 85 % | 135–139 | 80 % |
| 74–75 | 75 % | 140–144 | 70 % |
| 76–77 | 45 % | 145–149 | 60 % |
| 78–81 | 35 % | 150–154 | 50 % |
| 82–150 | 0 % | 155–164 | 30 % |
| | | 165 and up | 0 % |

![Temperature fade](img/m600_48v_temperature_fade.png)

- Controller sensor: NTC; motor sensor: PT1000. A controller reading above 150
  (sensor-fault range) gives 35 %.
- Separate hard protection: controller above 90 °C, motor above 180 °C, with
  hysteresis (display error 10 for the motor).

## Identification

| What | Stock value |
|---|---|
| File | CRX10NC4818i132046.7-28-2230-20201121.bin, 74,298 bytes, sha256 4dd80a40... |
| Label | CRX10NC4818i132046.7 / CR X10N.500.FC 3.2 / CR X10N.500.FC 3.2 A18 |
| Header | 89 45 82 00 (M600, factory 0x45, software 0x82) |
| Controller | NXP S32K142, app at flash 0x5000, no checksum |
