# Gridrush – tehniline dokumentatsioon

See kaust selgitab Gridrushi andmete laadimise, salvestamise, kauplemise, mängukella, HTTP-liidese, hinnagraafiku, serveripoolse hindade peitmise, akude ja generaatorite ning statistika ja saavutuste teostust. Dokumendid on mõeldud nii meeskonnale kui ka projekti kaitsmisel kasutamiseks.

## Sisukord

1. [Süsteemi üldine ülesehitus](01-susteemi-ulevaade.md) – moodulid, lehed, vastutuse jaotus ning terviklik andmevoog
2. [Eleringi API ja andmete töötlemine](backend/02-eleringi-api-ja-andmed.md) – hindade pärimine, ajavöönd, valideerimine, uuendamine
3. [SQLite'i andmebaas](backend/03-sqlite-andmebaas.md) – hinnatabeli ja mänguajaloo tabelite skeem, SQL, salvestamine ja päeva valimine
4. [API, CGI-skript ja mänguseansid](backend/04-server-ja-manguseansid.md) – API teekonnad, CGI, seansside salvestamine, küpsised, JSON
5. [Kauplemisloogika](backend/05-kauplemisloogika.md) – mänguseis, ost-müük ootel korraldusena, raha, energiakogus, vara väärtus, valideerimine
6. [Serveripõhine mängukell](backend/06-serveripohine-mangukell.md) – ajamudel, kiirused, paus, päevavahetus
7. [Hinnagraafik ja veebiliides](frontend/07-hinnagraafik-ja-frontend.md) – `chart.js`, `trading.js`, JavaScripti olek, sündmused ja hüpikteated
8. [Anti-cheat ja piirangud](backend/08-anti-cheat.md) – hinnateabe väljastamine, usalduspiirid ja nõrkused
9. [Akud ja generaatorid](backend/09-akud-ja-generaatorid.md) – akupood ja akuvahetus, päikesepargid ja tuulikud, automaatne müük, „Taristu“ kast, seadmete väärtus
10. [Statistika ja saavutused](backend/10-statistika-ja-saavutused.md) – mänguajaloo tabelid, `cgi-bin/api.py/stats`, statistika leht, saavutused ja hüpikteated
11. [Juhuslikud sündmused](backend/11-juhuslikud-sundmused.md) – päeva sündmuse planeerimine, hinna- ja rahasündmused, Uudised kaart

## Lokaalne jooksutamine

Käivita käsud projekti **juurkaustas**:

```powershell
python -m pip install -r requirements.txt
python -m tools.sync_prices backfill
python -m tools.dev_server
```

Ava brauseris `http://127.0.0.1:8000/index.html`. Hindade laadimiseks peab olema internetiühendus; mängu töötamiseks peab SQLite'i andmebaasis olema vähemalt üks täielik 96-perioodiline päev. `backfill` laeb kõik puuduvad päevad alates 2. oktoobrist 2025 ja võtab aega; kiireks testimiseks piisab käsust `python -m tools.sync_prices` (laeb viimased kolm lõppenud päeva, tühja andmebaasi korral lisaks ühe juhusliku ajaloolise päeva) või `python -m tools.sync_prices day AAAA-KK-PP`. Pythonis kasutatakse ajavööndi `Europe/Tallinn` andmeid; Windowsi jaoks on `requirements.txt` failis `tzdata`.

Server loob käivitumisel (`loo_tabelid()`) samasse faili `data/gridrush.sqlite3` mänguajaloo tabelid. Käimasolevad mängud salvestatakse faili `data/sessions.sqlite3`, seega jäävad need alles ka serveri taaskäivitamisel. Ülikooli serverisse paigaldamine on kirjeldatud projekti [README-s](../README.md).

## Põhimõtted

- **Andmebaas** säilitab ajaloolisi Eleringi elektrihindu ning mängijate mänguajalugu (mängud, tehingud, päevade tulemused); **mänguseanss** hoiab raha, akusid, generaatoreid, ootel korraldust ja kella failis `data/sessions.sqlite3`.
- **Server otsustab** tehingu hinna, aja, lubatavuse, mängupäeva ja juba avaldatud elektrihinnad. Kasutaja kuupäeva valida ei saa: brauser saadab ainult raskusastme ja server valib päevad juhuslikult sellele vastavast hinnaamplituudi vahemikust.
- **Brauser kuvab** seisu ja saadab kasutaja tegevused serverisse; tulevase hinna väärtus on graafiku jaoks `null`.
- **Üks kalendripäev** tähendab tavaliselt 96 × 15-minutilist elektrihinnavahemikku. Suve- ja talveajale ülemineku eripäevi aktiivse mängu andmestikust välditakse.
- **Üks mängupäev** kestab 1× kiirusel umbes 180 sekundit päris elus.
- **Tehing** on ootel korraldus, mida täidetakse ühes perioodis kuni aku võimsuse lubatud koguseni (`võimsus × 0,25 h`); suurem kogus täitub mitme perioodi jooksul.
- **Vara väärtus** = raha + akus oleva energia realiseeritav väärtus + 80% seadmete ostuhinnast; kasumiprotsent arvutatakse päeva algväärtuse suhtes.
