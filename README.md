<img src="docs/logo/logo.png" alt="Advanced Hot Tub" width="360">

# Advanced Hot Tub

**[Manual (dansk)](docs/manual.md)** · [Manual (English)](docs/manual_en.md) · [Udviklingsplan](docs/udviklingsplan.md)

Home Assistant-integration, der styrer pumpe og varme til et vildmarksbad efter elprisen.
Du vælger, hvornår badet skal være varmt, og varmen lægges i de billigste kvarterer inden da.

**Version 0.8.0 er ny og kun i drift ét sted.** Sikringerne er ikke fejlprøvet på et anlæg endnu. Begynd med **Prøvekørsel** slået til.

## Installation

Kopiér `custom_components/vildmarksbad` til Home Assistants `custom_components`, genstart,
og tilføj integrationen **Advanced Hot Tub** under Enheder og tjenester. Dashboardet ligger i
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
| Mindste filtertid pr. dag / uge | Pumpen kører mindst så længe; anden pumpetid tæller med (ugen er mandag–søndag) |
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
- Uden temperaturmåling, eller ved 42 °C på en af de to følere, varmes der ikke.
- Stiger temperaturen ikke mindst 0,3 °C på to timers uafbrudt varme, stoppes der med en fejl.
- Planen forvarmer aldrig over 41 °C.
- Temperaturføleren sidder i badet. Føler nummer to sidder i flowet ved varmen; er den 5 °C varmere end
  badet, slukkes varmen (for lidt vand igennem).
- Med Shelly'ens IP-adresse udfyldt tændes varmen med 5 minutters udløb, der fornyes løbende.
- Når varmen slukkes, kører pumpen 5 minutter efter.

Uden Shelly-adressen kan integrationen ikke slukke, hvis Home Assistant går ned under
opvarmning. En mekanisk overkogningssikring på varmelegemet er stadig den sikreste beskyttelse.

## Smart

Holder badet varmt hele tiden mellem "Smart: må falde til" og badetemperaturen og lægger varmen i de
billigste kvarterer en uge frem. Faste badedage fra ugeplanen gælder stadig: dér er vandet fuldt varmt.

## Jeg går i bad nu

Kontakten varmer straks op til badetemperaturen, hvis vandet er under den, og holder den derefter. Den lader pumpen køre, uanset plan og pris. Den slår selv fra efter
badets længde, eller tidligere når temperaturen tyder på, at låget er lagt på igen (mindst 30 minutter,
et fald på 0,5 °C og derefter en stigning på 0,5 °C). Det er et skøn: en lågføler findes ikke. Imens
læres varmetabet ikke, og fejlen "temperaturen stiger ikke" er slået fra.

## Dashboard

`dashboard/badeplan.yaml` har tre faner: **Familie** (enkel), **Indstillinger** (alt) og **Detaljer** (grafer).

## Ekstra billig strøm

Slå **Varm ekstra ved billig strøm** til, så varmer badet op til en højere temperatur (højst 41 °C),
når prisen lige nu er lige så lav som ugens 15 billigste timer og mindst 20 % under ugens snit, og tærer
på varmen bagefter. Gælder i Smart, og i Planlæg tid, når der er bad inden for to døgn. Slået fra fra start.

## Vedligehold

Vedligeholdet følger brugen. Badeknappen og de faste badetider tæller badene, og du kan rette, hvor
mange der var i. Vandet vurderes i procent efter personbade og alder, og et delvist skift giver mere tid.
Tal fra teststrimler gemmes med dato, giver historik og råd, og hvilke værdier der måles, vælges i integrationens opsætning
(pH, frit klor og alkalinitet fra start). Påmindelser sendes tidligst kl. 9 til Home Assistant og den
valgte notify-tjeneste.

Under **Mål vandet** noteres også, hvad der hældes i (klor, chokklor, pH-plus og -minus). Midlerne vælges
i opsætningen og gemmes med dato i samme historik.

## Forbrug og pris

Forbruget måles på varmelegemets og pumpens effektsensorer og ganges med elprisen i samme øjeblik.
Det tæller fra installationen af 0.5.0 og vises for i dag, ugen og måneden. Prisprognosen viser
ventet forbrug og pris dag for dag efter den aktuelle plan; dage med skønnede priser er markeret.

## Udvikling

    python -m unittest discover -s tests
