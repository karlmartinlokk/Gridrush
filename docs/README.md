# Gridrush – tehniline dokumentatsioon

See kaust selgitab Gridrushi andmete laadimise, salvestamise, kauplemise, mängukella, HTTP-liidese, hinnagraafiku, serveripoolse hindade peitmise, akude ja generaatorite ning statistika ja saavutuste teostust. Dokumendid on mõeldud nii meeskonnale kui ka projekti kaitsmisel kasutamiseks.

## Sisukord

### Ülevaade (`overview/`)

- 00 [Mängu idee ja disain](overview/00-mangu-idee-ja-disain.md) – mängu idee, mängutsükkel ja disainiotsuste põhjused
- 01 [Süsteemi üldine ülesehitus](overview/01-susteemi-ulevaade.md) – mängu eesmärk ja komponentide skeem
- 02 [Terviklik andmevoog](overview/02-andmevoog.md) – hindade teekond Eleringist brauserini, ühe päringu teekond, andmete päritolu
- 03 [Mängu elutsükkel](overview/03-mangu-elutsukkel.md) – lehe avamisest mängu alustamise, kauplemise ja päevavahetuseni

### Backend (`backend/`)

- 01 [Eleringi API ja andmete töötlemine](backend/01-eleringi-api-ja-andmed.md) – hindade pärimine, ajavöönd, valideerimine, uuendamine
- 02 [SQLite'i andmebaas](backend/02-sqlite-andmebaas.md) – hinnatabeli ja mänguajaloo tabelite skeem, SQL, salvestamine ja päeva valimine
- 03 [API, CGI-skript ja mänguseansid](backend/03-server-ja-manguseansid.md) – API teekonnad, CGI, seansside salvestamine, küpsised, JSON
- 04 [Kauplemisloogika](backend/04-kauplemisloogika.md) – mänguseis, ost-müük ootel korraldusena, raha, energiakogus, vara väärtus, valideerimine
- 05 [Serveripõhine mängukell](backend/05-serveripohine-mangukell.md) – ajamudel, kiirused, paus, päevavahetus
- 06 [Anti-cheat ja piirangud](backend/06-anti-cheat.md) – hinnateabe väljastamine, usalduspiirid ja nõrkused
- 07 [Akud ja generaatorid](backend/07-akud-ja-generaatorid.md) – akud ja generaatorid kui progressioon, tootmismudel, automaatne müük, seadmete väärtus
- 08 [Statistika ja saavutused](backend/08-statistika-ja-saavutused.md) – mänguajalugu, arvutatavad näitajad, saavutused ja nende teated
- 09 [Juhuslikud sündmused](backend/09-juhuslikud-sundmused.md) – päeva sündmuse planeerimine, hinna- ja rahasündmused, Uudised kaart

### Frontend (`frontend/`)

- 01 [Hinnagraafik ja veebiliides](frontend/01-hinnagraafik-ja-frontend.md) – brauseri roll, graafiku joonistamine, hinnapunktide ajastus, kauplemine, parem paneel, hüpikteated
- 02 [Lehed](frontend/02-lehed.md) – lehtede sisu ja API teekonnad, Töölaud, Statistika ja Info leht
- 03 [Ülesehitus ja kujundus](frontend/03-ulesehitus-ja-kujundus.md) – tehnoloogia, failide jaotus, ühised JS-mustrid, värvid ja paigutus, ligipääsetavus
- 04 [Seisu värskendamine](frontend/04-seisu-varskendamine.md) – miks ja kui tihti iga leht serverilt küsib, vananenud vastuste vältimine
- 05 [Mängu alustamine ja lehe elutsükkel](frontend/05-mangu-alustamine.md) – lehe avamine, tutvustus, esimese päeva algus, lahkumine ja naasmine

## Lokaalne jooksutamine

Käivita käsud projekti juurkaustas:

```powershell
python -m pip install -r requirements.txt
python -m tools.sync_prices backfill
python -m tools.dev_server
```

Ava brauseris `http://127.0.0.1:8000/index.html`. Hindade laadimiseks peab olema internetiühendus; mängu töötamiseks peab SQLite'i andmebaasis olema vähemalt üks täielik 96-perioodiline päev. `backfill` laeb kõik puuduvad päevad alates 2. oktoobrist 2025 ja võtab aega; kiireks testimiseks piisab käsust `python -m tools.sync_prices` (laeb viimased kolm lõppenud päeva, tühja andmebaasi korral lisaks ühe juhusliku ajaloolise päeva) või `python -m tools.sync_prices day AAAA-KK-PP`. Pythonis kasutatakse ajavööndi `Europe/Tallinn` andmeid; Windowsi jaoks on `requirements.txt` failis `tzdata`.

Server loob käivitumisel (`loo_tabelid()`) samasse faili `data/gridrush.sqlite3` mänguajaloo tabelid. Käimasolevad mängud salvestatakse faili `data/sessions.sqlite3`, seega jäävad need alles ka serveri taaskäivitamisel. Ülikooli serverisse paigaldamine on kirjeldatud projekti [README-s](../README.md).

## Põhimõtted

- Andmebaas säilitab ajaloolisi Eleringi elektrihindu ning mängijate mänguajalugu (mängud, tehingud, päevade tulemused); mänguseanss hoiab raha, akusid, generaatoreid, ootel korraldust ja kella failis `data/sessions.sqlite3`.
- Server otsustab tehingu hinna, aja, lubatavuse, mängupäeva ja juba avaldatud elektrihinnad. Kasutaja kuupäeva valida ei saa: brauser saadab ainult raskusastme ja server valib päevad juhuslikult sellele vastavast hinnaamplituudi vahemikust.
- Brauser kuvab seisu ja saadab kasutaja tegevused serverisse; tulevase hinna väärtus on graafiku jaoks `null`.
- Üks kalendripäev tähendab tavaliselt 96 × 15-minutilist elektrihinnavahemikku. Suve- ja talveajale ülemineku eripäevi aktiivse mängu andmestikust välditakse.
- Üks mängupäev kestab 1× kiirusel umbes 180 sekundit päris elus.
- Tehing on ootel korraldus, mida täidetakse ühes perioodis kuni aku võimsuse lubatud koguseni (`võimsus × 0,25 h`); suurem kogus täitub mitme perioodi jooksul.
- Vara väärtus = raha + akus oleva energia realiseeritav väärtus + 80% seadmete ostuhinnast; kasumiprotsent arvutatakse päeva algväärtuse suhtes.
