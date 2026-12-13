<img src="logo/logo.png" alt="Advanced Hot Tub" width="360">

# Den store udviklingsplan

Status 13. december 2026, version 0.8.0.

## Visionen

Badet er varmt, når nogen vil i, det koster så lidt som muligt, og alle i huset kan bruge det uden at
tænke over hvordan. Integrationen skal kunne bruges af andre: på flere sprog, med andet udstyr og uden
at rette i koden.

## Hvor vi er

| Område | Status |
| --- | --- |
| Fem tilstande, inkl. Smart | Bygget og i drift siden 13/12 |
| "Jeg går i bad nu" med automatisk stop | Bygget; automatisk stop ikke prøvet med et rigtigt bad |
| Ugeplan, ekstra bad, prognose en uge frem | Bygget |
| Filtertid pr. dag og uge | Bygget |
| Forbrug, pris og prisprognose | Bygget |
| Familieside, indstillingsside, detaljer | Bygget; ikke set på telefon |
| Sikringer (flow, temperatur, auto-sluk, efterløb) | Bygget og testet i programmet; **ikke fejlprøvet på anlægget** |
| Dansk, engelsk, tysk, svensk, norsk | Integrationens tekster. Dashboard og fejlbesked kun på dansk |
| Logo og manual | Nyt i 0.8.0 |

## Det vigtigste først: gør det sikkert

1. **Slå den gamle styring fra.** Node-RED-fanen, EV Smart Charging for badet og termostaten. Så længe
   de findes, kan de tænde varmen uden om integrationens sikringer.
2. **Fejlprøver på anlægget**, mens nogen er hjemme:
   - Stop pumpen under opvarmning. Varmen skal slukke straks.
   - Genstart Home Assistant under opvarmning. Varmen skal slukke og pumpen køre efter.
   - Tag netværket fra Home Assistant. Shelly'en skal selv slukke varmen inden 5 minutter.
3. **Første rigtige bad** med knappen: passer stoppet, når låget lægges på?
4. **Tjek filtertiden.** Cirkulation hver 12. time og ingen filtertid giver ca. 20 minutter i døgnet.
5. **Mekanisk overkogningssikring** på varmelegemet, hvis der ikke allerede sidder en.

**Færdig når:** alle prøver er bestået, og kun én styring rører relæerne.

## Fase 1: Sig til, når noget sker (0.9)

| Forslag | Hvorfor | Indsats |
| --- | --- | --- |
| Besked på telefonen: klar, fejl, kan ikke nå det | I opdager fejl i tide | Lille |
| "Glemt låg": varmetabet er unormalt stort | Sparer formentlig mest strøm | Lille |
| Vagt: varmen kører længe uden stigning, pumpen trækker unormalt | Tidlig fejlfinding | Lille |
| Fejlbesked og dashboard på det valgte sprog | Andre kan bruge den | Lille |

## Fase 2: Klogere styring (1.0)

| Forslag | Hvad det giver | Indsats |
| --- | --- | --- |
| **Vejrudsigt** i planen i stedet for temperaturen lige nu | Rigtigere pris og timing i frost | Middel |
| **Vind** med i varmetabet | Færre overraskelser i blæst | Lille |
| **Lær badevanerne** af knappen og foreslå ugeplan | Mindre at indstille | Middel |
| **Klar om X timer** i stedet for en bundtemperatur i Smart | Lettere at forstå end grader | Lille |
| **Feriemode** med fra- og til-dato | Ingen glemt opvarmning | Lille |
| Varmetab lært særskilt for låg på og af | Bedre prognose | Middel |

**Færdig når:** vandet rammer inden for 0,5 °C til aftalt tid ti gange i træk.

## Fase 3: Komfort og vandpleje (1.1)

- Påmindelser om klor, pH, filterrens og vandskift, med dato for sidst gjort.
- Vandskift-guide: "Badet er tømt", påfyldning, og hvornår det kan være varmt igen.
- **Lågføler** (dør-/vindueskontakt): sikkert stop af badeknappen og besked om åbent låg.
- Antal bade, kWh og kr. pr. bad, og besparelsen i forhold til konstant varme.
- Stemmestyring: "Jeg går i bad" gennem Home Assistants assistent.

## Fase 4: Til andre (1.2)

- Vælg selv valuta og priskilde; i dag står der DKK.
- Andre relæer end Shelly til auto-sluk, og Shelly med adgangskode.
- Opsætningsguide, der foreslår følere og tjekker, at de giver mening.
- Flere bade i samme installation.
- Udgivelser med versionsnumre på GitHub og optagelse i HACS' standardliste.
- Omdøb mappen fra `vildmarksbad` til `hot_tub`. Det **bryder** eksisterende opsætning, så det skal ske,
  før andre tager den i brug, eller slet ikke.

## Muligt senere

- **Sol og batteri:** varm på overskud.
- **Effektloft:** vent, mens bilen lader eller ovnen kører.
- **Varmepumpe eller brændeovn** som ekstra varmekilde.
- **Kalender** er bevidst udeladt.

## Kendte begrænsninger

- Lågstoppet er et skøn ud fra temperaturen.
- Varmemodellen bygger på få døgns målinger; hård frost og blæst er ikke prøvet.
- Priser mere end et døgn frem er prognoser og kan være langt fra den rigtige pris.
- Planen bruger udetemperaturen lige nu for hele ugen.
- Prøvekørsel og tømt bad giver ingen frostsikring.
- Testene kører mod en efterligning af Home Assistant, ikke en rigtig.

## Forslag til rækkefølge

1. Sikkerhedspunkterne ovenfor (en aften).
2. Telefonbesked og "glemt låg".
3. Vejrudsigt.
4. Lågføler, hvis I vil købe en.
5. Resten efter lyst.

## Det skal du tage stilling til

1. Hvilke telefoner skal have beskeder?
2. Vil du købe en lågføler?
3. Skal andre kunne bruge integrationen? Så skal mappenavnet besluttes først.
4. Hvor mange timer skal filteret køre i døgnet (se filterets vejledning)?
