<img src="docs/logo/logo.png" alt="Advanced Hot Tub" width="360">

# Advanced Hot Tub

**Et varmt vildmarksbad, når du vil bade, varmet op når strømmen er billigst.**

[Kom i gang](#kom-i-gang) · [Manual](docs/manual.md) · [Manual in English](docs/manual_en.md) · [Udviklingsplan](docs/udviklingsplan.md) · [Meld en fejl](https://github.com/OlNissen/ha-vildmarksbad/issues)

Advanced Hot Tub er en integration til [Home Assistant](https://www.home-assistant.io), der styrer pumpen
og det elektriske varmelegeme i et vildmarksbad. Du vælger, hvornår badet skal være varmt. Integrationen
regner ud, hvor længe der skal varmes, og lægger varmen i de billigste kvarterer inden da.

> **In English:** Home Assistant integration that heats an electric hot tub when power is cheapest.
> The integration is available in English, Danish, German, Swedish and Norwegian; the built-in dashboard is in
> Danish and English.
> Start with the [English manual](docs/manual_en.md).

## Det kan den

- **Varmer billigst muligt** ud fra elprisen, vandmængden og vejret, og lærer, hvor hurtigt netop dit bad varmer og køler.
- **Klar til tiden:** faste badedage, et enkelt ekstra bad eller knappen **Jeg går i bad nu**.
- **Passer på badet:** frostsikring, filtertid og stop af varmen, hvis flowet svigter eller vandet bliver for varmt.
- **Holder øje med vandet:** gemmer tal fra teststrimler og minder om måling, filterrens og vandskift.
- **Viser forbrug og pris** pr. dag, uge, måned og år, og hvad de næste 7 dage ventes at koste.
- **Giver besked** på telefonen, når badet er klar, hvis der er en fejl, eller hvis låget ser ud til at være glemt.

## Passer den til dit bad?

Badet skal have et **elektrisk varmelegeme** og en **pumpe**, som Home Assistant kan tænde og slukke hver
for sig. Et bad, der kun varmes med brændeovn, kan ikke styres.

| Du skal bruge | Bemærk |
| --- | --- |
| Home Assistant 2025.1 eller nyere | |
| Et relæ til pumpen og et til varmen | Fx en Shelly med to udgange. Relæet skal kunne tåle varmelegemets effekt |
| En temperaturføler i badet | |
| En udetemperatur | Egen føler eller en sensor fra en vejrtjeneste |
| En sensor med elpriser | [Energi Data Service](https://github.com/MTrab/energidataservice) eller [Nord Pool fra HACS](https://github.com/custom-components/nordpool). Den Nord Pool-integration, der er indbygget i Home Assistant, kan ikke bruges |

**Stærkt anbefalet:** måling af pumpens effekt eller en flowvagt. Uden mindst én af dem kan integrationen
ikke opdage, at pumpen er gået i stå. En ekstra temperaturføler i røret ved varmelegemet giver endnu en sikring.

## Før du begynder

⚠️ **Integrationen styrer strøm, varme og vand, og den er ny.** Den er kun i drift ét sted, sikringerne er
ikke fejlprøvet på et rigtigt anlæg endnu, og de erstatter ikke rigtigt sikkerhedsudstyr.

- Varmelegemet skal have en **mekanisk overkogningssikring**, og installationen en **fejlstrømsafbryder**.
- Lad en **elinstallatør** stå for den faste installation.
- Mærk altid på vandet, før nogen går i.

Læs [hvad integrationen gør og ikke gør for sikkerheden](docs/manual.md#8-sikkerhed), før du lader den styre badet.

## Kom i gang

### 1. Installér

**Med [HACS](https://hacs.xyz):**

1. Åbn HACS, tryk på de tre prikker øverst til højre, og vælg **Custom repositories**.
2. Indsæt `https://github.com/OlNissen/ha-vildmarksbad`, vælg typen **Integration**, og tryk **Add**.
3. Find **Advanced Hot Tub** i HACS, og hent den.
4. Genstart Home Assistant.

**Uden HACS:** kopiér mappen `custom_components/vildmarksbad` til mappen `custom_components` i din
Home Assistant-konfiguration, og genstart.

### 2. Tilføj badet

Gå til **Indstillinger → Enheder og tjenester → Tilføj integration**, og søg efter **Advanced Hot Tub**.
Vælg dine følere og relæer, og skriv vandmængden og varmelegemets effekt. Resten kan du ændre senere under
**Konfigurer**. [Alle felter er forklaret i manualen](docs/manual.md#felterne-i-opsætningen).

Integrationen starter i **Prøvekørsel**: den viser, hvad den ville gøre, men rører ingen relæer.
Den frostsikrer heller ikke badet endnu.

### 3. Åbn dashboardet

Dashboardet **Advanced** ligger nu i menuen med en fane til badet. Det er lavet af integrationen selv, så du skal
hverken hente kort eller rette navne. Har du flere af Advanced-integrationerne, får de hver sin fane samme sted.

**Vil du have flere grafer og en side til teststrimler?** Så findes der også et større dashboard på dansk, som du selv sætter op:

1. Hent [apexcharts-card](https://github.com/RomRider/apexcharts-card) (grafer) og
   [button-card](https://github.com/custom-cards/button-card) (siden til vandmåling) i HACS.
2. Opret et nyt, tomt dashboard, og giv det adressen `badeplan-dashboard`.
3. Åbn dashboardets rå konfigurationseditor, og indsæt [`dashboard/badeplan.yaml`](dashboard/badeplan.yaml).
4. Søg og erstat disse tre navne med dine egne:

| Står i filen | Erstat med |
| --- | --- |
| `sensor.vildmarksbad_temperatur` | Din temperaturføler i badet |
| `switch.vildmarksbad_varme` | Dit relæ til varmen |
| `sensor.elpris` | Din elprissensor |

Navne, der begynder med `badeplan_`, hører til integrationen og skal blive stående.

### 4. Vælg, hvornår du vil bade

På dashboardet vælger du en tilstand og eventuelt faste badedage:

| Tilstand | Vælg den, når |
| --- | --- |
| **Planlæg tid** (valgt fra start) | I bader på bestemte tidspunkter. Badet køler af imellem |
| **Smart** | Badet altid skal være næsten klar, så billigt som muligt |
| **Bade** | Badet skal holdes varmt nu, uanset pris |
| **Eco** | Der kun må varmes, når prisen er under din grænse |
| **Frostsikker** | Badet ikke bruges, men vandet ikke må fryse |

### 5. Slå styringen til

1. Følg planen et døgn eller to på dashboardet. Ser den rigtig ud?
2. **Slå al anden styring af de samme relæer fra**, fx automationer, Node-RED og termostater.
3. Slå **Prøvekørsel** fra, mens du er hjemme.
4. Afprøv sikringerne: stop pumpen, mens der varmes, og genstart Home Assistant, mens der varmes.
   Varmen skal slukke begge gange.

Har du en nyere Shelly (Plus, Pro, Gen3 eller senere), så udfyld også dens IP-adresse i opsætningen. Så slukker
varmen af sig selv inden for 5 minutter, hvis Home Assistant går ned. **Uden den kan varmen blive ved med at være tændt.**

## Hvis noget driller

| Problem | Prøv |
| --- | --- |
| Der sker ingenting | Er **Prøvekørsel** slået fra, og er **Badet er tømt** slået fra? |
| Status er **Fejl** | Find årsagen (oftest filter, hane eller pumpe), og tryk **Nulstil fejl** |
| Status er **Shelly svarer ikke** | Tjek IP-adressen. Shelly'en skal være Plus, Pro, Gen3 eller senere og må ikke have adgangskode |
| Ingen plan efter pris | Prissensoren skal have attributten `raw_today` |
| Det store dashboard viser "Enhed ikke fundet" | Er de tre navne i trin 3 erstattet? |
| Et kort viser "Custom element doesn't exist" | Hent apexcharts-card og button-card, og genindlæs siden |

Mere hjælp i [manualen](docs/manual.md). Finder du ikke svaret, så
[opret en sag](https://github.com/OlNissen/ha-vildmarksbad/issues), og skriv versionen, status og hvilket udstyr du har.

## For udviklere

Testene kræver kun Python, ikke Home Assistant:

    python -m unittest discover -s tests

## Licens

[MIT](LICENSE). Du må frit bruge, ændre og dele koden. Den leveres uden garanti, og du bruger den på eget ansvar.
