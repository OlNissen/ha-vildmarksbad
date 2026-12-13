# Udviklingsplan: Vildmarksbad

Status 13. december 2026.

## Mål

Badet er varmt, når du skal bruge det, til den lavest mulige pris, og uden at sikkerheden
afhænger af held. Integrationen skal kunne afløse både Node-RED-fanen "Vildmarksbad" og
EV Smart Charging "Vildmarksbad Varme".

## Hvor vi er

Version 0.1.0 er skrevet og ligger i et lokalt git-repo.

| Del | Status |
| --- | --- |
| Planlægger, priser, varmemodel, pumpesekvens | Skrevet, 16 test består |
| Home Assistant-delen (opsætning, entiteter, styring) | Skrevet, **aldrig kørt** |
| Dashboard | Mangler |
| Installation | Ikke på GitHub, ikke installeret |

## Faser

Vi går først videre, når fasens krav er opfyldt.

### Fase 1: Kør i "Kun plan" (0.2)

Ingen relæer røres. Den gamle styring kører videre.

- Test af Home Assistant-delen i et rigtigt HA-testmiljø (kræver nyere Python, end denne pc har).
- GitHub-repo og installation via HACS, eller manuel kopiering.
- Ret de fejl, der viser sig ved opsætning og genstart.
- Enkelt dashboard: ugeplan, temperaturkurve, planlagte varmeperioder, pris og status.

**Færdig når:** den har kørt 3 døgn uden fejl i loggen, og planerne ser fornuftige ud.

### Fase 2: Sikkerhed før "Aktiv" (0.3)

Disse huller findes i 0.1.0:

| Hul | Løsning |
| --- | --- |
| Går HA ned under opvarmning, slukker ingen for varmen | Auto-sluk i Shelly'en, som integrationen løbende fornyer |
| En føler, der er frosset fast på en værdi, opdages ikke | Stop, hvis temperaturen ikke stiger under opvarmning |
| Genstart, før pumpens entiteter er klar, kan give falsk flowfejl | Vent på entiteterne efter opstart |
| "Fra" og "Kun plan" giver ingen frostsikring | Frostsikring, der virker uanset tilstand, som eget valg |

- Afprøv hver fejlsituation på anlægget: stop pumpen, fjern flow, genstart HA under opvarmning.

**Færdig når:** alle fire huller er lukket, og fejlprøverne slukker varmen.

### Fase 3: Overtag styringen (0.4)

- Slå Node-RED-fanen, EV Smart Charging for badet og `climate.vildmarkbad` fra.
- Sæt tilstanden til "Aktiv", første gang mens du er hjemme og kan holde øje.
- Vej tilbage: sæt "Kun plan" og slå de tre gamle til igen.

**Færdig når:** badet har været klar til tiden 5 gange i træk.

### Fase 4: Bedre planer (0.5)

- Justér varmemodellen ud fra målte data: opvarmningshastighed og varmetab.
- Gem pr. bad: ventet og målt temperatur, kWh og kr.
- Sammenlign med, hvad konstant varme ville have kostet.
- Besked, hvis badet ikke kan nå at blive varmt.

**Færdig når:** temperaturen ved "klar kl." rammer inden for 1 °C.

### Fase 5: Udvidelser (vælges efter behov)

- Ekstra billig strøm: varm lidt mere, når prisen er meget lav.
- Låget som input, hvis der kommer en føler på det.
- Soloverskud, hvis du har solceller, der skal bruges til badet.
- Eget kort til dashboardet med pris og plan i samme graf.

## Uden for planen

- Gulvvarmen. Vildmarksbadet har sit eget repo og deler ingen kode med den.
- Ændringer i Shelly'ens firmware.

## Det skal du tage stilling til

1. Skal GitHub-repoet være offentligt (HACS) eller privat (manuel kopiering)?
2. Hvilke dage og tidspunkter bruger I normalt badet?
3. Hvor koldt må vandet blive mellem badene? Standard er 5 °C, altså kun frostsikring.
4. Er der solceller eller en lågføler, vi skal tage højde for?
