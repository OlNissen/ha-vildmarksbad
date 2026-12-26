<img src="logo/logo.png" alt="Advanced Hot Tub" width="360">

# Manual

[Dansk](manual.md) · English

Advanced Hot Tub controls the pump and heater of a hot tub with an electric heater and
puts the heating where electricity is cheapest. This manual matches version 0.28.0. The integration is
available in Danish, English, German, Swedish and Norwegian; the built-in dashboard (**Advanced** in the
sidebar) is in Danish and English. The larger YAML dashboard is in Danish only.

## 1. Installation

**You need**

- Home Assistant 2025.1 or newer.
- An electric heater and a pump, each on its own relay, for example a Shelly with two outputs.
  A tub heated only by a wood stove cannot be controlled.
- A temperature sensor in the tub and an outdoor temperature.
- A price sensor from [Energi Data Service](https://github.com/MTrab/energidataservice) or
  [Nord Pool from HACS](https://github.com/custom-components/nordpool). It must have a `raw_today`
  attribute, which the Nord Pool integration built into Home Assistant does not.
- Strongly recommended: pump power measurement or a flow sensor. Without either, the integration cannot
  tell that the pump has stopped.

**Steps**

1. In HACS, open the three-dot menu, choose **Custom repositories**, add
   `https://github.com/OlNissen/ha-vildmarksbad` as an **Integration**, and download **Advanced Hot Tub**.
   Or copy `custom_components/vildmarksbad` into Home Assistant's `custom_components`.
2. Restart and add **Advanced Hot Tub** under **Settings → Devices & services**.
3. Choose sensors and relays, and enter water volume and heater rating. With a Shelly Plus, Pro, Gen3 or
   later, also enter its IP address and heater output (the first output is 0; the Shelly must not have a
   password). Without this, the heater can stay on if Home Assistant stops.
4. In the relay, set the heater output to **off** after power loss.
5. The **Advanced** dashboard appears in the sidebar by itself. For the larger one, create a dashboard with the URL `badeplan-dashboard` and paste `dashboard/badeplan.yaml` into the raw
   configuration editor. It needs `apexcharts-card` and `button-card`. Replace
   `sensor.vildmarksbad_temperatur` (water temperature), `switch.vildmarksbad_varme` (heater relay) and
   `sensor.elpris` (price) with your own entities.
6. Keep **Trial run** on until the plans look right. The tub is not frost protected meanwhile.
7. Disable every other automation that switches the same relays.
8. Turn Trial run off while you are home, and test: stop the pump during heating, and restart Home
   Assistant during heating. The heater must switch off both times.

## 2. For the family

Open the **Familie** (family) tab.

- **Ready:** hop in.
- **Not warm yet:** pick a day and time under **Vi vil bade** (we want to bathe).
- **Bathing now:** take off the lid and press **I'm bathing now**. The pump starts, and the heater too
  if the water is below the bath temperature. Put the lid back afterwards. The button turns itself off
  after 4 hours (or the bath duration, if longer), or earlier when the temperature suggests the lid is back on (an estimate).

A cold tub takes many hours to heat (about 0.8 °C per hour for 1600 litres and 1.7 kW), so choose a
time ahead rather than pressing "now".

## 3. Modes

| Mode | What it does |
| --- | --- |
| **Smart** | Keeps the water between "Smart: may drop to" and the bath temperature, heating in the cheapest quarters |
| **Plan a time** | Warm at the chosen times; otherwise the water may cool to the minimum temperature |
| **Bathe** | Holds the bath temperature regardless of price |
| **Eco** | Heats only when the price is at or below your maximum. Without prices it does not heat |
| **Frost protection** | Only keeps the water above 5 °C |

Weekly bath days and the extra bath apply in **Smart** and **Plan a time**.

## 4. Settings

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

**Holiday mode** skips planned baths between the two dates and only keeps the tub free of frost. Heating
starts in time for the first bath after you are home. **Notify when the tub is ready** sends a message
before a planned bath, or warns an hour before if the tub will not make it.

**Extra heat on cheap power** (off by default): when the price is as low as the week's 15 cheapest hours
and at least 20 % below the week's average, the tub heats to a higher temperature (41 °C at most) and
uses that heat later. Applies in Smart, and in Plan a time with a bath within two days.

When you record an addition, the pump runs for 30 minutes to mix it (adjustable).
You can also record what you add (chlorine, shock, pH plus/minus); choose them under Configure.

## 5. Faults

| Fault | Likely cause |
| --- | --- |
| Pump or flow | Clogged filter, closed valve, air in the pump or a broken pump |
| Overheating | A relay reports it is too hot. Check the installation |
| Temperature not rising | Lid off in harsh weather, misplaced sensor or broken heater |

Find the cause, then press **Reset fault**.

## 6. Safety

The integration starts the pump before the heater and stops the heater before the pump; stops heating
when flow is lost (this needs pump power or a flow sensor); does not heat at 42 °C (up to 45.5 °C only while the optional overheating
setting, off by default, is storing heat), without a temperature reading, or when the water at the
heater is 5 °C warmer than the tub; stops with a fault if the temperature does not rise during two hours
of heating; and, with a Shelly address configured, lets the relay switch itself off after 5 minutes if
Home Assistant stops.

It does **not** replace a mechanical high-limit cut-out or a residual-current device. Have the fixed
installation done by an electrician. It cannot tell whether the lid is on or whether someone is in the
tub, and it does not measure water quality. Always feel the water before children get in.
