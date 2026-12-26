<img src="logo/logo.png" alt="Advanced Hot Tub" width="360">

# Udviklingsplan

Her kan du se, hvad integrationen kan i dag, hvad den ikke kan endnu, og hvad der er idéer til.
Planen passer til version 0.28.0. Rækkefølgen kan ændre sig, og der er ingen datoer.

Mangler du noget, eller vil du hjælpe? [Opret en sag](https://github.com/OlNissen/ha-vildmarksbad/issues).

## Målet

Badet er varmt, når nogen vil i, det koster så lidt som muligt, og alle i huset kan bruge det uden at
tænke over hvordan. Integrationen skal kunne bruges med forskelligt udstyr, uden at nogen retter i koden.

## Det kan den i dag

| Område | Indhold |
| --- | --- |
| Styring | Fem tilstande, faste badedage, ekstra bad, "Jeg går i bad nu" og feriemode |
| Pris | Varmer i de billigste kvarterer, også med vejrudsigt, natvarme og ekstra varme på billig strøm |
| Sikring | Flow, temperatur, efterløb, frostsikring og automatisk sluk med Shelly |
| Beskeder | Badet er klar, når det ikke, fejl, for varmt vand, varmt relæ, glemt låg og vedligehold |
| Vandpleje | Teststrimler, tilsætning, filterrens og vandskift |
| Overblik | Forbrug og pris i dag, uge, måned, år og i alt, og prognose for 7 dage |
| Sprog | Dansk, engelsk, tysk, svensk og norsk i integrationen |

## Kendte begrænsninger

- Det store dashboard og beskeden om fejl findes kun på dansk. Andre beskeder er på dansk eller engelsk.
- Priser vises i danske kroner.
- Automatisk sluk, når Home Assistant går ned, virker kun med Shelly Plus, Pro, Gen3 eller senere uden adgangskode.
- Om låget er lagt på eller glemt, er et skøn ud fra temperaturen.
- Integrationen er kun i drift ét sted, og sikringerne er ikke fejlprøvet på et rigtigt anlæg endnu.
- Varmemodellen bygger på få målinger. Hård frost og blæst er ikke prøvet.
- Priser mere end et døgn frem er prognoser og kan være langt fra den rigtige pris.
- Prøvekørsel og tømt bad giver ingen frostsikring.
- Testene kører mod en efterligning af Home Assistant, ikke en rigtig.

## Idéer til det næste

**Lettere for nye brugere**

- Dashboard og fejlbesked på flere sprog.
- Valgfri valuta.
- Opsætning, der tjekker, at de valgte følere giver mening.
- Automatisk sluk med andre relæer end Shelly, og Shelly med adgangskode.
- Udgivelser med versionsnumre på GitHub og optagelse i HACS' standardliste.

**Klogere styring**

- Vind med i varmetabet.
- Forslag til ugeplan ud fra, hvornår badet bliver brugt.
- "Klar om X timer" i stedet for en bundtemperatur i Smart.
- Varmetab lært særskilt med og uden låg.

**Komfort**

- Lågføler, så badeknappen stopper sikkert.
- Forbrug og pris pr. bad, og besparelsen i forhold til konstant varme.
- Guide til vandskift.
- Stemmestyring.

**Måske senere**

- Varm på overskud fra sol og batteri.
- Vent, mens bilen lader eller ovnen kører.
- Varmepumpe eller brændeovn som ekstra varmekilde.
- Flere bade i samme installation.
