# Vildmarksbad

Home Assistant-integration, der styrer pumpe og varme til et vildmarksbad efter elprisen.
Du vælger, hvornår badet skal være varmt, og varmen lægges i de billigste kvarterer inden da.

**Version 0.1.0 er ikke afprøvet i Home Assistant endnu.** Start med tilstanden *Kun plan*.

## Installation

Kopiér `custom_components/vildmarksbad` til Home Assistants `custom_components`, genstart,
og tilføj integrationen **Vildmarksbad** under Enheder og tjenester.

## Brug

| Indstilling | Betydning |
| --- | --- |
| Bad mandag … søndag + klar kl. | Ugeplanen |
| Ekstra bad klar | Et enkelt bad uden for ugeplanen |
| Badetemperatur / Badets varighed | Holdes fra "klar kl." og så længe badet varer |
| Laveste temperatur | Vandet må ikke blive koldere (5 °C = kun frostsikring) |
| Varm op nu | Varmer straks til badetemperaturen |
| Målekørsel | Pumpen kører med mellemrum, så føleren viser badets temperatur |

## Tilstande

- **Fra**: intet planlægges eller styres.
- **Kun plan** (standard): viser, hvad den ville gøre. Rører ingen relæer.
- **Aktiv**: integrationen ejer pumpe- og varmerelæet.

## Før du vælger Aktiv

To styringer må ikke skrive til samme relæ. Slå disse fra først:

1. Node-RED-fanen **Vildmarksbad**.
2. EV Smart Charging **Vildmarksbad Varme**.
3. Termostaten `climate.vildmarkbad`.

## Sikkerhed

- Pumpen starter først. Varmen tændes kun, når pumpeeffekt og flow er i orden.
- Er flowet ikke i orden inden 30 sekunder, slukkes alt, og fejlen skal nulstilles.
- Ved overophedning slukkes varmen, og pumpen køler efter i 5 minutter.
- Uden temperaturmåling, eller ved 42 °C, varmes der ikke.
- Når varmen slukkes, kører pumpen 5 minutter efter.

Går Home Assistant ned, mens der varmes, kan integrationen ikke slukke. Varmen stoppes da kun
af badets egen overophedningssikring og eventuelle grænser, du har sat i Shelly'en.

## Udvikling

    python -m unittest discover -s tests
