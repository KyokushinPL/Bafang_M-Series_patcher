# M600 48 V (46.7): parameters in plain numbers

Every value below was read from the stock image `CRX10NC4818i132046.7-28-2230-20201121.bin`
and, where marked **[emulated]**, checked by running the firmware's own code in the
emulator (Dec 2026). **Your build** is the "My M600 48 V build" preset (sha256
`e3484203...` on stock): `--unlock --charge-steps 15:74,10:37,5:30
--low-voltage-cut 39,41,45 --switch-on-empty 43`. A dash means "same as stock".

Nothing here has been tested on a bike.

## At a glance

| What | Stock | Your build |
|---|---|---|
| Battery current limit | 18.0 A | – |
| Speed limit | set by the display / service tool | locked: same; unlocked: 99 km/h |
| Throttle | full speed range, per-level cap | locked: full up to 4 km/h, zero from 6 km/h |
| Low-voltage cut, riding | 40.0 V | **39.0 V** |
| Low-voltage cut, at rest | 42.0 V | **41.0 V** |
| Power back on above | 46.0 V | **45.0 V** |
| Switch-on: no assist below | 44.0 V | **43.0 V** |
| Battery without data: power starts dropping at | 30 % charge | **15 % charge** |
| Phase advance | 15° at 18 A | – |

## Assist levels

Percentages are of full motor demand; the 18 A battery current limit is always the
ceiling on top.

| Level | Throttle cap | Pedal-assist gain | Pedal-assist max output |
|---|---|---|---|
| 0 | 0 % (off) | – | 0 % (off) |
| 1 | 40 % | 7 | 35 % |
| 2 | 55 % | 9 | 55 % |
| 3 | 70 % | 11 | 76 % |
| 4 | 85 % | 13 | 88 % |
| 5 | 100 % | 15 | 100 % |

- Throttle caps **[emulated]**: 1638 / 2252 / 2867 / 3481 / 4096 of 4096.
- Max output **[emulated]**: with heavy pedalling the assist settles at
  1433 / 2252 / 3112 / 3604 / 4096 of 4096 (35 / 55 / 76 / 88 / 100 %).
- Gain is how strongly assist follows your pedal force (stored bytes 7 to 15). The
  full-load points per level (raw 11878 / 11059 / 10240 / 9216 / 8601) are in the
  image too; their unit is not decoded yet.
- Your build: unchanged. The display switches on at level 1 and offers 0 to 5
  (C240 manual).

## Speed and throttle

| What | Stock | Your build |
|---|---|---|
| Speed limit | whatever the display / service tool sends (CAN frame 0x3203); not stored in the firmware | locked: same as stock |
| Assist fade | from the limit to limit + 2 km/h | – |
| Throttle mode | real throttle ride mode, same speed fade as pedal assist | – |
| Throttle while locked | – | full up to 4.0 km/h, fading to zero at 6.0 km/h |
| Unlocked limit (assist and throttle) | – | 99.0 km/h |

Key-code unlock (your build):

| Setting | Value |
|---|---|
| Code | uuuudddduuuudddd (u = level up, d = level down), 16 short presses |
| Start from | level 0 or 1 (switch-on level is 1) |
| Max pause between presses | 3.0 s |
| Display shows the active limit | yes |
| After switch-off | locked again |

## Power

| What | Stock | Your build |
|---|---|---|
| Battery current limit | 18.0 A (464 counts) | – |
| Battery power at the limit (calculated) | about 860 W at 48 V, about 980 W at a full 54.6 V | – |
| Rated motor power (dealer manual) | 500 W | – |
| Phase advance | grows with current: 5° at 6 A, 10° at 12 A, 15° at 18 A (no cap above) | – |
| Power stage | 6 x HGN036N08S MOSFETs, 80 V | – |

The patcher allows 5 to 26 A on this build.

## Battery voltages (13 cells in series)

| Threshold | Stock | Per cell | Your build | Per cell |
|---|---|---|---|---|
| Cut while riding (battery current about 1 A or more) | 40.0 V | 3.08 V | **39.0 V** | 3.00 V |
| Cut at rest (under about 1 A) | 42.0 V | 3.23 V | **41.0 V** | 3.15 V |
| Power back on above | 46.0 V | 3.54 V | **45.0 V** | 3.46 V |
| Switch-on: no assist if below | 44.0 V | 3.38 V | **43.0 V** | 3.31 V |
| Charge estimate reads 0 % at | 40.0 V | 3.08 V | **39.0 V** | 3.00 V |
| Over-voltage trip (error 07) | above 59.18 V | 4.55 V | – | |
| Over-voltage clears | below 57.19 V | 4.40 V | – | |
| Full charge (cell spec) | 54.6 V | 4.20 V | – | |

- All cut / back-on values **[emulated]** (stock 41.98 / 39.98 / 46.01 V, yours
  40.99 / 39.00 / 45.01 V, one count = 0.024 V).
- How the cut works: after 100 checks in a row below the cut, the motor stops. It
  comes back only above the back-on voltage or after switching off and on.
- Your 39 V riding cut is 3.00 V per cell, above the 2.5 V minimum of common 18650
  cells (Samsung 30Q/35E, LG MJ1, Molicel P28A).

## Charge estimate (battery that sends no data)

Resting voltage to charge %, **[emulated]**:

| Voltage | 39 | 39.5 | 40 | 40.5 | 41 | 42 | 43 | 44 | 45 | 46 | 47 | 48 | 49 | 50 | 51 | 52 | 53 | 54+ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Stock % | 0 | 0 | 0 | 1 | 2 | 4 | 7 | 9 | 12 | 20 | 34 | 50 | 64 | 74 | 80 | 86 | 95 | 100 |
| Your build % | 0 | 1 | 2 | 3 | 3 | 5 | 7 | 9 | 12 | 20 | 34 | 50 | 64 | 74 | 80 | 86 | 95 | 100 |

The estimate has no sag compensation: under load the voltage drops and the estimate
follows it down slowly, then climbs back after a rest **[emulated]**.

## Power by charge level (charge derate)

Power available as a share of full, **[emulated]**. A battery that sends no data is
treated as 0 °C and as the small-capacity class, so it lands in the **0–9 °C,
small battery** column. That column is the only one your build changes.

Small-capacity class (reported capacity under 12,000; also every battery that sends no data):

| Charge | Below 0 °C | 0–9 °C, stock | 0–9 °C, your build | 10 °C and warmer |
|---|---|---|---|---|
| 0 % | 0 % | 0 % | 0 % | 0 % |
| 1–5 % | 30 % | 30 % | 30 % | 40 % |
| 6–10 % | 30 % | 30 % | **37 %** | 40 % |
| 11–15 % | 37 % | 37 % | **74 %** | 60 % |
| 16–20 % | 37 % | 37 % | **100 %** | 100 % |
| 21–30 % | 54 % | 74 % | **100 %** | 100 % |
| 31–40 % | 54 % | 100 % | 100 % | 100 % |
| 41 % and up | 100 % | 100 % | 100 % | 100 % |

Large-capacity class (reported capacity 12,000 or more; unchanged in your build):

| Charge | Below 0 °C | 0–9 °C | 10 °C and warmer |
|---|---|---|---|
| 0 % | 0 % | 0 % | 0 % |
| 1–5 % | 37 % | 37 % | 50 % |
| 6–10 % | 37 % | 37 % | 78 % |
| 11–20 % | 74 % | 74 % | 100 % |
| 21–30 % | 74 % | 100 % | 100 % |
| 31 % and up | 100 % | 100 % | 100 % |

The capacity is in the battery's own CAN units (12,000 would be 12 Ah if it is mAh).
The patcher's "Warm rows" option makes a no-data battery use the 10 °C column;
"Off" gives 100 % at every charge level (the low-voltage cut still protects).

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

- Controller sensor: NTC; motor sensor: PT1000. A controller reading above 150
  (sensor-fault range) gives 35 %.
- Separate hard protection: controller above 90 °C, motor above 180 °C, with
  hysteresis (display error 10 for the motor). The patcher never changes any of this.

## Identification

| What | Stock | Your custom file |
|---|---|---|
| File | CRX10NC4818i132046.7-28-2230-20201121.bin, 74,298 bytes | same size, same code |
| Label | CRX10NC4818i132046.7 / CR X10N.500.FC 3.2 / CR X10N.500.FC 3.2 A18 | CRX10NC4810i142015.5 / CR X10N.250.FC 4.2 / CR X10N.250.FC 4.2 A30 |
| Header | 89 45 82 00 (M600, factory 0x45, software 0x82) | – |
| Controller | NXP S32K142, app at flash 0x5000, no checksum | – |
| Size with the unlock | 74,780 bytes (largest official image: 74,994) | – |
