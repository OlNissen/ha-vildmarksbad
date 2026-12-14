<img src="logo/logo.png" alt="Advanced Hot Tub" width="360">

# Manual

[Dansk](manual.md) · English

Advanced Hot Tub controls the pump and heater of a wood-fired-style hot tub with an electric heater and
puts the heating where electricity is cheapest. This manual matches version 0.11.0. The integration is
available in Danish, English, German, Swedish and Norwegian; the supplied dashboard is in Danish.

## 1. For the family

Open the **Familie** (family) tab.

- **Ready:** hop in.
- **Not warm yet:** pick a day and time under **Vi vil bade** (we want to bathe).
- **Bathing now:** take off the lid and press **I'm bathing now**. The pump starts, and the heater too
  if the water is below the bath temperature. Put the lid back afterwards. The button turns itself off
  after the bath duration, or earlier when the temperature suggests the lid is back on (an estimate).

A cold tub takes many hours to heat (about 0.8 °C per hour for 1600 litres and 1.7 kW), so choose a
time ahead rather than pressing "now".

## 2. Modes

| Mode | What it does |
| --- | --- |
| **Smart** | Keeps the water between "Smart: may drop to" and the bath temperature, heating in the cheapest quarters |
| **Plan a time** | Warm at the chosen times; otherwise the water may cool to the minimum temperature |
| **Bathe** | Holds the bath temperature regardless of price |
| **Eco** | Heats only when the price is at or below your maximum. Without prices it does not heat |
| **Frost protection** | Only keeps the water above 5 °C |

Weekly bath days and the extra bath apply in **Smart** and **Plan a time**.

## 3. Settings

| Setting | Range | Meaning |
| --- | --- | --- |
| Bath temperature | 30–41 °C | Target for a bath |
| Smart: may drop to | 25–40 °C | Lowest temperature in Smart |
| Minimum temperature | 5–39 °C | Lower limit in Plan a time |
| Max price in Eco | 0–10 per kWh | Highest price Eco may heat at |
| Bath duration | 1–12 h | How long the bath is held warm and when the button turns off |
| Minimum filter time per day / week | 0–24 h / 0–100 h | The pump runs at least this long, in the cheapest quarters |
| Circulation every / length | 0–12 h / 6–30 min | Short, regular pump runs; 0 turns them off |
| Trial run | on/off | Shows what it would do. Touches no relays and gives **no frost protection** |
| Tub is drained | on/off | Turns pump and heater off. **No frost protection** for water left in pipes and pump |

**Maintenance** follows use: the bathing button and the weekly bath times count baths, and you can
correct how many people were in. Enter test strip values and press **Save test result** to keep a history;
choose the measurements in the integration's Configure dialog (pH, free chlorine and alkalinity by default). The water is rated in
percent from person-baths and age, and a partial change buys more time. Limits are adjustable.

**Extra heat on cheap power** (off by default): when the price is as low as the week's 15 cheapest hours
and at least 20 % below the week's average, the tub heats to a higher temperature (41 °C at most) and
uses that heat later. Applies in Smart, and in Plan a time with a bath within two days.

When you record an addition, the pump runs for 30 minutes to mix it (adjustable).
You can also record what you add (chlorine, shock, pH plus/minus); choose them under Configure.

## 4. Faults

| Fault | Likely cause |
| --- | --- |
| Pump or flow | Clogged filter, closed valve, air in the pump or a broken pump |
| Overheating | A relay reports it is too hot. Check the installation |
| Temperature not rising | Lid off in harsh weather, misplaced sensor or broken heater |

Find the cause, then press **Reset fault**.

## 5. Safety

The integration starts the pump before the heater and stops the heater before the pump; stops heating
when flow is lost; does not heat at 42 °C, without a temperature reading, or when the water at the
heater is 5 °C warmer than the tub; stops with a fault if the temperature does not rise during two hours
of heating; and, with a Shelly address configured, lets the relay switch itself off after 5 minutes if
Home Assistant stops.

It does **not** replace a mechanical high-limit cut-out or a residual-current device. Have the fixed
installation done by an electrician. It cannot tell whether the lid is on or whether someone is in the
tub, and it does not measure water quality. Always feel the water before children get in.

## 6. Installation

1. Add the repository to HACS / Marketplace as a custom integration and install it, or copy
   `custom_components/vildmarksbad` into Home Assistant's `custom_components`.
2. Restart and add **Advanced Hot Tub** under Devices & services.
3. Choose sensors and relays, enter water volume and heater rating, and optionally the Shelly IP address
   and heater output (the Shelly must not have a password). Price sensor: Energi Data Service or Nord Pool.
4. In the Shelly, set the heater output to **off** after power loss.
5. Create a dashboard and paste `dashboard/badeplan.yaml` (needs `apexcharts-card` for the graphs and `button-card` for the measuring page).
6. Keep **Trial run** on until the plans look right.
7. Disable every other automation that switches the same relays.
8. Turn Trial run off while you are home, and test: stop the pump during heating, and restart Home
   Assistant during heating. The heater must switch off both times.
