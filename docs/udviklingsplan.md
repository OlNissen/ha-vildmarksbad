# Udviklingsplan: Vildmarksbad

Status 13. december 2026.

## Mål

Badet er varmt, når du skal bruge det, til den lavest mulige pris, og uden at sikkerheden
afhænger af held. Integrationen skal kunne afløse både Node-RED-fanen "Vildmarksbad" og
EV Smart Charging "Vildmarksbad Varme".

## Hvor vi er

Version 0.2.0 er skrevet og ligger i et lokalt git-repo.

| Del | Status |
| --- | --- |
| Planlægger, priser, varmemodel, pumpesekvens, fire tilstande, Klar nu? | Skrevet og testet |
| Home Assistant-delen | Kørt mod en efterligning, **aldrig i en rigtig Home Assistant** |
| Dashboard med indbyggede kort | Skrevet, ikke set i Home Assistant |
| Installation | På GitHub, ikke installeret |

## Tilstande

Du vælger én af fire. De erstatter "Fra / Kun plan / Aktiv" fra 0.1.0.

| Tilstand | Hvad den gør | Elpris |
| --- | --- | --- |
| **Bade** | Varmer straks til badetemperaturen og holder den | Ligegyldig |
| **Planlæg tid** | Badet er klar til det valgte tidspunkt eller efter ugeplanen | Billigste kvarterer |
| **Eco** | Varmer kun, når prisen er under din maxpris, op til badetemperaturen | Aldrig over maxprisen |
| **Frostsikker** | Holder kun vand og rør frostfri | Ligegyldig |

- Frostsikringen virker i alle fire tilstande og går forud for maxprisen.
- "Kun plan" bliver en særskilt kontakt, **Prøvekørsel**, så hver tilstand kan afprøves
  uden at røre relæerne.
- "Fra" udgår. Når badet er tømt, slukkes alt med kontakten **Badet er tømt**, så pumpen
  ikke kører tør.

## Pumpe- og filtertid

Du sætter, hvor meget pumpen mindst skal køre:

- **Pr. dag:** mindste antal timer hvert døgn.
- **Pr. uge:** mindste antal timer i alt. Mangler der timer ud over de daglige, lægges de
  på de billigste dage og timer.

Tid, hvor pumpen alligevel kører (opvarmning, efterløb, målekørsel og frostsikring),
tæller med. Resten lægges i de billigste kvarterer. Det gælder i alle fire tilstande, men
ikke når **Badet er tømt**.

## Faser

Vi går først videre, når fasens krav er opfyldt.

### Fase 1: Kør i "Kun plan" (0.2)

Ingen relæer røres. Den gamle styring kører videre.

- Afprøvning i din Home Assistant med Prøvekørsel slået til (denne pc kan ikke køre et testmiljø).
- GitHub-repo og installation via HACS, eller manuel kopiering.
- Ret de fejl, der viser sig ved opsætning og genstart.
- De fire tilstande, maxpris til Eco og kontakten Prøvekørsel.
- **Klar nu?**: hvornår badet tidligst kan være varmt, og hvad det koster.
- Enkelt dashboard: ugeplan, temperaturkurve, planlagte varmeperioder, pris og status.

**Færdig når:** den har kørt 3 døgn uden fejl i loggen, og planerne ser fornuftige ud.

### Fase 2: Sikkerhed før "Aktiv" (0.3)

| Hul | Løsning | Status |
| --- | --- | --- |
| Går HA ned under opvarmning, slukker ingen for varmen | Shelly'en tændes med 5 minutters udløb, der fornyes | Kodet i 0.3.0 |
| En føler, der er frosset fast, opdages ikke | Ekstra føler, og stop hvis temperaturen ikke stiger på to timer | Kodet i 0.3.0 |
| Planen forvarmer til 42 °C | Højst 41 °C | Kodet i 0.3.0 |
| Genstart, før pumpens entiteter er klar, kan give falsk flowfejl | Vent på entiteterne efter opstart | Mangler |
| Intet stopper pumpen i et tømt bad | Kontakten Badet er tømt | Kodet i 0.2.0 |
| Prøvekørsel giver ingen frostsikring | Den gamle styring kører videre imens | Ved overtagelsen |

- Afprøv hver fejlsituation på anlægget: stop pumpen, fjern flow, genstart HA under opvarmning.

**Færdig når:** hullerne er lukket, og fejlprøverne slukker varmen på anlægget.

### Fase 3: Overtag styringen (0.4)

- Minimum pumpe- og filtertid pr. dag og pr. uge. Den skal virke, før vi overtager.
- Slå Node-RED-fanen, EV Smart Charging for badet og `climate.vildmarkbad` fra.
- Slå Prøvekørsel fra, første gang mens du er hjemme og kan holde øje.
- Vej tilbage: slå Prøvekørsel til og de tre gamle styringer til igen.

**Færdig når:** badet har været klar til tiden 5 gange i træk.

### Fase 4: Bedre planer, beskeder og forbrug (0.5)

- Justér varmemodellen ud fra målte data: opvarmningshastighed og varmetab.
- Gem pr. bad: ventet og målt temperatur, kWh og kr.
- **Forbrug og pris:** hvad hvert bad har kostet, og hvad du har sparet mod konstant varme.
- **Besked på telefonen:** badet er klar, badet kan ikke nå at blive varmt, og fejl.

**Færdig når:** temperaturen ved "klar kl." rammer inden for 1 °C.

### Fase 5: Komfort og vandpleje (0.6)

- **Feriemode:** datoer uden bade. Badet går i Frostsikker og vender tilbage bagefter.
- **Vandpleje:** påmindelser om klor, filterrens og vandskift.
- **Låg-alarm:** besked, hvis vandet taber varme hurtigere end normalt.
- **Ekstra billig strøm:** varm lidt mere, når prisen er meget lav.
- **Soloverskud:** kun hvis du har solceller, der skal bruges til badet.
- **Dashboard-kort** med pris og plan i samme graf.

## Uden for planen

- Kalender. Badetider sættes i integrationen.
- Gulvvarmen. Vildmarksbadet har sit eget repo og deler ingen kode med den.
- Ændringer i Shelly'ens firmware.

## Det skal du tage stilling til

1. Skal GitHub-repoet være offentligt (HACS) eller privat (manuel kopiering)?
2. Hvilke dage og tidspunkter bruger I normalt badet?
3. Hvad skal maxprisen i Eco være i kr./kWh?
4. Er der solceller eller en lågføler, vi skal tage højde for?
5. Hvor mange timer skal pumpen mindst køre pr. dag og pr. uge?
