# 09. Juhuslikud sündmused (uudised)

## 1. Idee

Mängupäeva võib tabada juhuslik sündmus, mis muudab mõneks ajaks elektrihinda või mängija rahajääki. Sündmused lisavad ettearvamatust: ajaloolise päeva hinnad ei ole päris samad, mis Eleringis, ja mängija peab reageerima ootamatule hinnamuutusele. Sündmused on failis `gridrush/events.py`, neid rakendab server ja brauser näitab neid simulatsioonilehe Uudised kaardil.

| Sündmus | Tüüp | Mõju |
|---|---|---|
| Auvere | hind | Hinnad +50% 1 h jooksul |
| Paks napp | kindel hind | Hind −500 €/MWh 45 min jooksul |
| Estlink | hind | Hinnad +30% 2 h jooksul |
| Päikese uputus | hind | Hinnad −70% 2 h jooksul |
| Kass | raha | −7,5% rahajäägist |
| Vargus | raha | −10% rahajäägist |
| Kivimüük | raha | +15% rahajäägist |
| Alltöövõtja | raha | −20% rahajäägist |

Rahasündmused on protsent rahajäägist, mitte kindel summa, et need oleksid mõjusad nii mängu alguses kui ka hiljem, kui mängijal on palju raha.

## 2. Planeerimine

Iga päeva alguses otsustab server, kas päeval on sündmus (tõenäosus 40%), ja kui on, siis milline ja millisel perioodil (juhuslik periood 1–95). Päevas on kõige rohkem üks sündmus, keskmiselt umbes igal 2,5. päeval. Sündmus planeeritakse ette, aga mängija näeb seda alles siis, kui periood kätte jõuab.

## 3. Rakendamine

Sündmus rakendatakse mängukella uuendamisel selle perioodi alguses ([05](05-serveripohine-mangukell.md)), enne generaatorite müüki ja korralduse täitmist. Seega kasutavad sama perioodi tehingud juba muudetud hinda.

- Hinnasündmus muudab hindu järgmise paari tunni perioodides. Tõus ja langus arvutatakse hinna absoluutväärtusest, et „hinnatõus“ tõstaks hinda ka siis, kui hind on negatiivne (−20 € +50% → −10 €, mitte −30 €).
- Rahasündmus muudab rahajääki ühe korra. Rahajääk ei lähe kunagi alla nulli, sest negatiivne jääk blokeeriks ostud.

Hinnad muudetakse mängu enda koopias, mitte andmebaasis. Teised mängud ja andmebaas muutust ei näe. Kõik, mis hinda kasutab (tehingud, generaatorid, vara väärtus, graafik), saab muudetud hinna automaatselt, eraldi koodi pole vaja.

Kuna muudatus tehakse enne perioodi hinna avaldamist, ei näe brauser ette, et sündmus tuleb ([06](06-anti-cheat.md)). See teeb ka välise hinnaallika kasutamise vähem kasulikuks: sündmusega muudetud hinda Eleringist ei leia.

Toimunud sündmus on mänguseisu väljal `event` kuni päeva lõpuni. Statistikasse sündmusi ei salvestata.

## 4. Kuvamine

Uudised kaart näitab sündmuse nime, kirjeldust ja mõju (nt „Hinnad +50% 1 h jooksul“, „Raha −74,25 €“). Tõus on roheline, langus punane. Uue sündmuse ilmumisel osutab kaardile mõne sekundi põrkav nool, sest kaart võib olla ekraanist allpool. Liikumist vähendava eelistusega (`prefers-reduced-motion`) nool ei põrka.

## 5. Piirangud

- Sündmusest ei hoiatata ette: hinnamuutus algab samal perioodil, kui teade ilmub.
- Päeva lõpu lähedal algav hinnasündmus jääb lühemaks, sest see ei ulatu järgmisse päeva.
- „Paks napp“ kasu piirab aku võimsus: Starter-akuga saab kolme perioodi jooksul osta kuni 3 MWh.
- Brauser mäletab näidatud sündmust ainult mälus. Lehe uuesti laadimisel näidatakse sama päeva sündmust ja noolt uuesti.
