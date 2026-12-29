<img src="logo/logo.png" alt="Advanced Hot Tub" width="360">

# Manual

Dansk · [English](manual_en.md)

Advanced Hot Tub holder styr på pumpe og varme til et vildmarksbad og lægger varmen, hvor strømmen
er billigst. Er du ny, så begynd med [Installation](#1-installation). Skal du bare bade, så læs
[Til familien](#2-til-familien). Manualen passer til version 0.28.0.

1. [Installation](#1-installation)
2. [Til familien](#2-til-familien)
3. [Vælg tilstand](#3-vælg-tilstand)
4. [Indstillinger](#4-indstillinger)
5. [Pumpe og filter](#5-pumpe-og-filter)
6. [Forbrug, pris og vedligehold](#6-forbrug-pris-og-vedligehold)
7. [Status og fejl](#7-status-og-fejl)
8. [Sikkerhed](#8-sikkerhed)
9. [Spørgsmål og svar](#9-spørgsmål-og-svar)

## 1. Installation

### Det skal du bruge

- Home Assistant 2025.1 eller nyere (logoet vises fra 2026.3).
- Et elektrisk varmelegeme og en pumpe med hvert sit relæ, fx en Shelly med to udgange.
- En temperaturføler i badet og en udetemperatur.
- En elprissensor fra [Energi Data Service](https://github.com/MTrab/energidataservice) eller
  [Nord Pool fra HACS](https://github.com/custom-components/nordpool). Sensoren skal have attributten
  `raw_today`. Det har den Nord Pool-integration, der er indbygget i Home Assistant, ikke.
- Stærkt anbefalet: måling af pumpens effekt eller en flowvagt, og en ekstra føler i røret ved varmelegemet.
- Til dashboardet: `apexcharts-card` (grafer) og `button-card` (siden til vandmåling).

### Trin for trin

1. Åbn HACS, tryk på de tre prikker, vælg **Custom repositories**, indsæt
   `https://github.com/OlNissen/ha-vildmarksbad` med typen **Integration**, og hent **Advanced Hot Tub**.
   Eller kopiér `custom_components/vildmarksbad` til Home Assistants `custom_components`.
2. Genstart, og tilføj **Advanced Hot Tub** under **Indstillinger → Enheder og tjenester**.
3. Udfyld felterne nedenfor.
4. Sæt i relæet varmeudgangen til at være **slukket**, når strømmen kommer igen.
5. Dashboardet **Advanced** kommer af sig selv i menuen. Vil du også have det store dashboard, så opret et med adressen `badeplan-dashboard`, og indsæt `dashboard/badeplan.yaml` i den rå
   konfigurationseditor. Erstat `sensor.vildmarksbad_temperatur`, `switch.vildmarksbad_varme` og
   `sensor.elpris` med dine egne. Har dashboardet en anden adresse, så ret også
   `/badeplan-dashboard/maal` i filen.
6. Lad **Prøvekørsel** være slået til, til planerne ser rigtige ud. Badet frostsikres ikke imens.
7. Slå al anden styring af de samme relæer fra. To styringer på ét relæ får det til at klapre, og den
   anden kan tænde varmen uden om sikringerne.
8. Slå Prøvekørsel fra, mens du er hjemme, og afprøv: stop pumpen under opvarmning, og genstart
   Home Assistant under opvarmning. Varmen skal slukke begge gange.

### Felterne i opsætningen

Du kan ændre dem senere under **Enheder og tjenester → Advanced Hot Tub → Konfigurer**.

| Felt | Skal udfyldes | Betydning |
| --- | --- | --- |
| Vandtemperatur | Ja | Føleren i badet |
| Ekstra temperaturføler | Nej | Sidder i røret ved varmelegemet og afslører for lidt flow. Er den valgt, varmes der ikke, når den ikke svarer |
| Udetemperatur | Ja | Bruges til varmetab og frostsikring |
| Vejrudsigt | Nej | Gør varmeplan og frostsikring bedre |
| Temperaturføler i varmerens relæ | Nej | Giver besked, hvis relæet bliver for varmt |
| Temperaturføler i kassen | Nej | Måler, hvor pumpe og rør ligger, så frostsikringen passer bedre |
| Elpris | Ja | Prissensoren |
| Varmerelæ og Pumperelæ | Ja | De to kontakter, integrationen styrer |
| Pumpens effekt | Anbefales | Viser, om pumpen faktisk kører |
| Varmelegemets effekt | Nej | Giver det rigtige forbrug. Uden den regnes med varmelegemets størrelse |
| Flowvagt | Anbefales | Skal være tændt, når vandet løber |
| Relæernes overophedningsalarm | Nej | Slukker varmen, hvis et relæ melder overophedning |
| Overtemperatur | 41 = fra | Se [Sikkerhed](#8-sikkerhed), før du ændrer den |
| Vandmængde og Varmelegemets størrelse | Ja | Første gæt på, hvor hurtigt badet varmer. Derefter lærer integrationen af målingerne |
| Mindste pumpeeffekt | Ja | Under dette tal regnes pumpen for stoppet. Sæt det lidt under det, pumpen normalt bruger |
| Shelly'ens IP-adresse og udgang | Anbefales | Lader varmen slukke selv, hvis Home Assistant går ned. Kræver Shelly Plus, Pro, Gen3 eller senere uden adgangskode. Første udgang er 0, den næste 1 |
| Besked til | Nej | Notify-tjenester, fx `mobile_app_min_telefon`. Flere adskilles med komma |
| Besked om klar til | Nej | Hvem der får "badet er klar". Tom betyder de samme som ovenfor |
| Målinger og Midler | Nej | Hvad du måler og hælder i, så kun de felter vises |

## 2. Til familien

Åbn fanen **Familie**.

Øverst står vandkvaliteten: 🟢 fint · 🟡 skal måles, justeres eller skiftes · 🔴 bad ikke. Den bygger på
den seneste gemte måling.

| Du ser | Det betyder |
| --- | --- |
| ✅ Vandet er varmt | Tjek vandkvaliteten, og hop i |
| ⏳ Ikke varmt endnu | Vælg under **Vi vil bade**, hvornår I vil i |
| 🛁 God fornøjelse | Knappen er tændt |
| ⚠️ Badet har en fejl | Hent den, der passer badet |

**Gå i bad nu**

1. Tag låget af, og tryk **Jeg går i bad nu**.
2. Pumpen starter. Er vandet under badetemperaturen, tænder varmen, og temperaturen holdes uanset pris, så længe
   knappen er tændt.
3. Læg låget på bagefter. Knappen slår selv fra, men du kan også trykke den fra.

Knappen slår selv fra efter 4 timer (eller badets længde, hvis den er længere), eller tidligere når temperaturen tyder på,
at låget er på igen. Det sidste er et skøn og kan tage fejl.

**Bad senere:** tryk **Vi vil bade**, og vælg dag og tid. Et koldt bad tager mange timer at varme op
(ca. 0,8 °C i timen for 1600 liter og 1,7 kW), så vælg hellere et tidspunkt end at trykke "nu".

## 3. Vælg tilstand

| Tilstand | Brug den når | Sådan gør den |
| --- | --- | --- |
| **Smart** | Badet skal altid være næsten klar | Holder vandet mellem "Smart: bund" og badetemperaturen og varmer i de billigste kvarterer |
| **Planlæg tid** | I bader på faste tidspunkter | Varmt til tidspunktet; ellers køler vandet af til "Aldrig under" |
| **Bade** | Badet skal være varmt nu og blive ved | Holder badetemperaturen uanset pris |
| **Eco** | Prisen bestemmer | Varmer kun, når prisen er højst din maxpris. Uden priser varmes der ikke |
| **Frostsikker** | Badet står stille om vinteren | Holder kun vandet over 5 °C |

Faste badedage og et ekstra bad bruges i **Smart** og **Planlæg tid**.

**Smart bund:** jo lavere, jo billigere, men jo længere tid tager et spontant bad. Med 38 °C er der
under 4 timer op til 41 °C. Med 30 °C er der omkring 14 timer.

## 4. Indstillinger

| Indstilling | Område | Betydning |
| --- | --- | --- |
| Badetemperatur | 30–41 °C | Den temperatur, badet skal have |
| Smart: bund | 25–40 °C | Så koldt må badet blive i Smart |
| Aldrig under | 5–39 °C | Nedre grænse i Planlæg tid |
| Eco: pris | 0–10 kr./kWh | Højeste pris, Eco må varme til |
| Badets længde | 1–12 timer | Hvor længe et planlagt bad holdes varmt. Knappen **Jeg går i bad nu** holder mindst 4 timer |
| Faste badedage | mandag–søndag | Dag og klokkeslæt, hvor vandet skal være varmt |
| Et ekstra bad | dag og tid | Ét bad uden for ugeplanen |
| Prøvekørsel | til/fra | Viser, hvad den ville gøre. Rører ingen relæer og giver **ingen frostsikring** |
| Badet er tømt | til/fra | Slukker pumpe og varme. **Ingen frostsikring** af vand, der står i rør og pumpe |

**Varm ekstra ved billig strøm** (slået fra fra start): er strømmen meget billig, varmes der op til
**Billig strøm: varm op til** (højst 41 °C), og badet tærer på varmen bagefter. "Meget billig" betyder
lige så billig som ugens 15 billigste timer og mindst 20 % under ugens snit. Gælder i Smart, og i
Planlæg tid, når der er bad inden for to døgn. Det sparer mest, når priserne svinger meget.

## 5. Pumpe og filter

| Indstilling | Område | Betydning |
| --- | --- | --- |
| Mindste filtertid pr. dag | 0–24 timer | Pumpen kører mindst så længe hvert døgn |
| Mindste filtertid pr. uge | 0–100 timer | Mindst i alt fra mandag til søndag |
| Cirkulation hver | 0–12 timer | En kort, fast kørsel med mellemrum; 0 slår den fra |
| Cirkulationens længde | 6–30 minutter | Hvor længe hver af de korte kørsler varer |

Tid, hvor pumpen alligevel kører, tæller med i filtertiden. Resten lægges i de billigste kvarterer.
Spørg leverandøren af dit filter, hvor meget det skal køre.

## 6. Forbrug, pris og vedligehold

- **Brugt** og **pris** vises for i dag, ugen og måneden, målt på varmelegemet og pumpen.
- **Prisprognosen** viser ventet forbrug og pris dag for dag. En stjerne betyder, at dagen bygger på
  skønnede priser, som kan ændre sig meget.
- Priserne vises i kroner og kommer fra din prissensor. Tjek selv, om den har tariffer og moms med.

Varmemodellen lærer løbende, hvor hurtigt badet varmer og køler, så prognosen bliver bedre med tiden.

**Vedligehold**

På mobilen er det nemmest på fanen **Mål vandet**: tryk på tallet, og tryk **Gem måling**.

Sådan måler du: dyp strimlen, aflæs efter emballagens vejledning, skriv tallene ind, og tryk
**Gem måling**. pH, frit klor og alkalinitet er valgt fra start. Har du andre strimler, så vælg flere
målinger under **Enheder og tjenester → Advanced Hot Tub → Konfigurer**.

| Måling | Godt niveau |
| --- | --- |
| pH | 7,0–7,6 |
| Frit klor | 1–5 mg/L (følg dit middel) |
| Total klor | højst 1 over frit klor |
| Alkalinitet | 80–120 mg/L |
| Hårdhed | 100–300 mg/L |
| Cyanursyre | højst 100 mg/L; derover skal vandet skiftes |
| Brom | 3–5 mg/L |

**Pumpen blander selv:** når du trykker en mængde, kører pumpen i 30 minutter (kan ændres; 0 slår det
fra). Trykker du **Intet** bagefter, stopper den igen. Det virker ikke under prøvekørsel eller tømt bad.

**Når du hælder noget i:** tryk på mængden under **Hvad har du hældt i?**, og tryk **Gem**. Det kommer
med i historikken. Hvilke midler der vises, vælges i opsætningen (klorgranulat fra start). Dosér efter
emballagen.

| Opgave | Påmindelse fra start |
| --- | --- |
| Mål vandet | Dagen efter et bad, ellers efter 7 dage |
| Rens filteret | Efter 10 bade, senest efter 60 dage |
| Skift noget af vandet (ca. ¼) | Efter 15 personbade |
| Skift vandet | Efter 60 personbade, senest efter 180 dage |

Badeknappen og de faste badetider tæller et bad med 2 personer. Ret **Antal i seneste bad**, hvis der
var flere, færre eller ingen. **Vandet er brugt** viser i procent, hvor tæt I er på et skift.

Tallene er et udgangspunkt, ikke en officiel norm. Ret dem, så de passer til jeres bad; 0 slår en
grænse fra.

## 7. Status og fejl

| Status | Betydning | Gør |
| --- | --- | --- |
| Venter | Intet at lave lige nu | |
| Starter pumpen | Venter på pumpeeffekt og flow | |
| Varmer | Pumpe og varme kører | |
| Efterkøring | Pumpen køler varmelegemet i 5 minutter | |
| Cirkulerer | Pumpen kører uden varme | |
| Venter på udstyret | En sensor eller et relæ melder sig ikke | Vent, og tjek strøm og net |
| Shelly svarer ikke | Varmen kan ikke tændes sikkert | Tjek Shelly'en og netværket |
| Temperatursensor mangler | Der varmes ikke uden måling | Tjek føleren |
| Maksimumtemperatur | Vandet er for varmt, eller der løber for lidt igennem | Tjek filter og pumpe, hvis det gentager sig |
| Badet er tømt | Alt er slukket | Slå kontakten fra, når der er vand i igen |
| Fejl | Varmen er låst slukket | Find årsagen, og tryk **Nulstil fejl** |

| Fejl | Sandsynlig årsag |
| --- | --- |
| Pumpe eller flow | Stoppet filter, lukket hane, luft i pumpen eller defekt pumpe |
| Overophedning | Et relæ melder, at det er for varmt. Tjek installationen |
| Temperaturen stiger ikke | Låget er af i hårdt vejr, føleren sidder forkert, eller varmelegemet virker ikke |

## 8. Sikkerhed

Det gør integrationen:

- Pumpen starter før varmen, og varmen slukkes før pumpen.
- Varmen slukkes straks, hvis flowet forsvinder. Kommer der ikke flow inden 30 sekunder, låses den.
  Det kræver, at du har valgt pumpens effekt eller en flowvagt; ellers går integrationen ud fra, at pumpen kører.
- Der varmes ikke ved 42 °C, uden temperaturmåling, eller hvis vandet ved varmen er 5 °C varmere end badet.
- Stiger temperaturen ikke på to timers varme, stoppes der med en fejl (ikke mens badeknappen er tændt).
- Med Shelly-adressen udfyldt slukker varmen selv efter 5 minutter, hvis Home Assistant går i stå.
  Uden den kan varmen blive ved med at være tændt.
- Vejrudsigten (valgfri i opsætningen) bruges i varmeplanen, så varmetabet regnes med den ventede
  temperatur. Frostsikringen går efter det koldeste nu eller de næste 6 timer. Din egen udeføler vejer
  tungest de første timer.
- Gemmevarme: mellem kl. 22 og 6 må planlagt og smart tilstand varme over badetemperaturen (op til 41 °C),
  når det er billigere end at varme senere, medregnet varmetabet. Ikke så tæt på et planlagt bad, at vandet
  ikke kan nå at køle ned igen. Sæt tallet til badetemperaturen eller lavere for at slå det fra.
- Kasseføleren (valgfri) måler dér, hvor rørene ligger. Ved 15 °C eller derover køres ingen ekstra
  frostkørsler; under 8 °C kører pumpen med det samme og bliver ved, til kassen er 8 °C igen.
- Er vandet over 41,2 °C, får du en besked, og familiesiden viser en advarsel.
- Overtemperatur (opsætningen, slået fra ved 41): på eget ansvar og kun hvor børn ikke kan komme til.
  Om natten frem mod et planlagt bad må der gemmes op til den valgte værdi (højst 45 °C), men aldrig
  mere, end at vandet er nede på badetemperaturen til badet. Uden planlagt bad sker det ikke.
  Skyderen i opsætningen er det tilladte maksimum; skyderen på dashboardet vælger inden for det.
  "Sparet med overtemperatur" viser forskellen i planens pris med og uden.
  Sikkerhedsstoppet på 42 °C hæves kun, mens det sker. Advarslen over 41 °C gælder stadig.
- Varmerelæet: vælger du dets temperaturføler i opsætningen, viser integrationen God, Varm eller For
  varm og sender en besked ved grænsen (90 °C). Varmen stoppes ikke.
- Varmetid tæller som pumpe- og filtertid. En fast kørsel springes over, hvis pumpen har kørt inden
  for det sidste halve interval, eller varmeplanen starter den inden for det næste halve. En
  frostkørsel springes kun over, hvis pumpen lige har kørt (prognosen tæller ikke dér).
- Frostsikring: vandet holdes over 5 °C, og pumpen kører kort (mindst 10 minutter) oftere, jo koldere
  det er ude: under 1 °C hver 2. time, under −3 °C hver time, under −8 °C hver halve time. Er vandet under
  20 °C, rykkes ét trin op. Status viser **Frostsikrer**.
- Med en føler ved varmeren lærer den af rørene: en frostkørsel stopper, når vandet ved varmeren har samme
  temperatur som badet (tidligst efter 3 minutter). Temperaturen, der måles lige når pumpen starter efter
  mindst 30 minutters stilstand, styrer næste pause: 20 °C eller varmere giver dobbelt så lang pause (højst
  4 timer), under 10 °C den halve. Viser føleren under 8 °C, starter pumpen med det samme. Føleren kan kun
  måle, hvor den sidder; andre rørstykker kan være koldere.

Det gør den **ikke**:

- Den erstatter ikke en mekanisk overkogningssikring på varmelegemet eller en fejlstrømsafbryder.
  Lad en elinstallatør stå for den faste installation.
- Den kan ikke måle, om låget er på, eller om nogen er i badet.
- Den måler ikke vandkvaliteten.

Mærk altid på vandet, før børn går i.

## 9. Spørgsmål og svar

**Hvorfor varmer den ikke, når jeg trykker "Jeg går i bad nu"?**
Vandet er allerede på badetemperaturen, Prøvekørsel er slået til, badet er markeret tømt, der er en
fejl, eller varmen har været slukket i under 5 minutter.

**Hvorfor varmer den midt om natten?** Der er strømmen billigst.

**Hvorfor ændrer planen sig?** Når morgendagens priser kommer omkring kl. 13, regnes der om.

**Hvorfor er vandet koldere end badetemperaturen?** I Smart må det falde til bunden, og i Planlæg tid
køler det af mellem badene.

**Hvad sker der ved strømsvigt?** Varmen starter slukket, hvis relæet er sat op som i trin 4 under [Installation](#1-installation).
Integrationen husker indstillinger og efterløb.

### Prisprognosens træfsikkerhed

Integrationen gemmer prognosen for hver dag og sammenligner den med de rigtige priser, når de kommer. "Prisprognosens afvigelse" er den gennemsnitlige fejl i kr./kWh; "Natten" er prognosen minus de rigtige priser mellem kl. 00 og 06 (negativ = prognosen var for lav). Tallene kommer først efter et par dage.

### Glemt låg, besked om klar og feriemode

- **Glemt låg:** integrationen måler, hvor hurtigt badet køler, og sammenligner med det normale. Køler det over 1,6 gange så hurtigt, får du en besked. Sensoren "Varmetab i forhold til normalt" viser tallet i procent. Tal over 160 % kan også komme af hård blæst, så det er et tip, ikke en sikker dom. Køler badet over 3 gange så hurtigt som normalt, bruges målingen aldrig til at lære varmetabet, uanset hvor længe låget er af.
- **Besked når badet er klar:** inden for 3 timer før et planlagt bad får du en besked, når vandet har nået badetemperaturen. En time før får du i stedet besked, hvis badet ikke når den til tiden, med det tidspunkt, det tidligst er klar. Kan slås fra med "Besked når badet er klar".
- **Feriemode:** slå "Feriemode" til og vælg "Ferie fra" og "Hjemme igen" (den første dag, I er hjemme). I perioden springes ugeplanens og det ekstra bad over, og badet holdes frostfrit. Planen starter selv opvarmningen i tide til første bad efter ferien, så det varer cirka halvanden dag at varme op fra frostgrader. Er "Hjemme igen" tom, varer ferien, til du slår den fra.

### Forbrug og pris i år og i alt

"Forbrug i år" og "Pris i år" tæller fra 1. januar, "i alt" fra den dag, integrationen begyndte at måle. Dagene gemmes i 70 dage, men årstotalerne gemmes for altid. Under "i alt" står et skøn for et helt år, når der er mindst 14 dages målinger. Skønnet regner den målte periode om til 365 dage, så det bliver for højt, hvis målingerne kun dækker vinteren.

### Hvem får beskeden om klar

Under Konfigurer kan du under "Besked om klar til" skrive de notify-tjenester, der skal have "badet er klar" og "badet når det ikke". Er feltet tomt, får de samme telefoner som til alle andre beskeder. Fejl, varmt vand og relæ går altid til alle.
