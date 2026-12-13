# Vildmarksbad

Home Assistant-integration, der styrer pumpe og varme til et vildmarksbad efter elprisen.
Du vælger, hvornår badet skal være varmt, og varmen lægges i de billigste kvarterer inden da.

**Version 0.2.0 er ikke afprøvet i en rigtig Home Assistant endnu.** Lad **Prøvekørsel** være slået til.

## Installation

Kopiér `custom_components/vildmarksbad` til Home Assistants `custom_components`, genstart,
og tilføj integrationen **Vildmarksbad** under Enheder og tjenester. Dashboardet ligger i
`dashboard/badeplan.yaml`.
Prognosegrafen øverst kræver apexcharts-card.

## Tilstande

| Tilstand | Hvad den gør |
| --- | --- |
| Bade | Varmer straks og holder badetemperaturen, uanset pris. Bliver ved, til du skifter |
| Planlæg tid | Badet er klar til "klar kl.", varmet i de billigste kvarterer |
| Eco | Varmer kun, når prisen er højst din maxpris. Uden priser varmes der ikke |
| Frostsikker | Holder kun vandet over 5 °C |

Vandet holdes over 5 °C i alle tilstande, også når prisen er over maxprisen.

## Indstillinger

| Indstilling | Betydning |
| --- | --- |
| Bad mandag … søndag + klar kl. | Ugeplanen (Planlæg tid) |
| Ekstra bad klar | Et enkelt bad uden for ugeplanen |
| Badetemperatur / Badets varighed | Holdes fra "klar kl." og så længe badet varer |
| Laveste temperatur | Vandet må ikke blive koldere i Planlæg tid |
| Maxpris i Eco | Højeste pris i kr./kWh, der må varmes til |
| Klar nu: tidligst / pris | Hvornår badet kan være varmt, hvis der varmes fra nu |
| Målekørsel | Pumpen kører med mellemrum, så føleren viser badets temperatur |
| Prøvekørsel | Viser, hvad den ville gøre. Rører ingen relæer |
| Badet er tømt | Slukker pumpe og varme |

## Før du slår Prøvekørsel fra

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
