# 01. Gridrushi süsteemi ülesehitus

## 1. Eesmärk

Gridrush on elektrihindadel põhinev kauplemismäng. Mängija jälgib hinnagraafikut, ostab elektrit odavalt akusse ja müüb selle hiljem kallimalt. Teenitud raha eest saab osta suuremaid akusid ning päikeseparke ja tuulikuid, mille toodang müüakse automaatselt. Kauplemine on simuleeritud: päris raha ega elektrit ei liigu.

Iga mängupäev on üks päris kalendripäev ajaloolistest Eesti elektrihindadest (96 × 15-minutilist hinnaperioodi). Päeva valib server mängija valitud raskusastme järgi; kasutaja ise kuupäeva valida ei saa.

Peamine arhitektuuriline põhimõte: mängureeglid, raha ja mängukell on serveris. Brauser kuvab ainult serverilt saadud seisu ja saadab kasutaja tegevused. Server väljastab brauserile ainult juba avanenud perioodide hinnad, nii et JavaScripti muutmisega ei saa kontojääki ega tulevasi hindu mõjutada ([backend 06](../backend/06-anti-cheat.md)).

## 2. Komponendid

🟦 klient/brauser (`public_html/`) &nbsp;&nbsp; 🟩 server (`gridrush/`) &nbsp;&nbsp; 🟨 andmebaas (`data/`) &nbsp;&nbsp; ⬜ välised teenused ja tööriistad

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "14px", "lineColor": "#8a8a8a", "textColor": "#0f172a", "edgeLabelBackground": "#e5e7eb"}}}%%
flowchart LR
    sim["Simulatsioon<br/>chart.js · trading.js"]
    toolaud["Töölaud<br/>setup.js"]
    stat["Statistika<br/>stats.js"]
    infoleht["Info<br/>info.js"]

    sisend["cgi-bin/api.py<br/>või dev_server.py"]
    api["api.py<br/>kasitle()"]
    sess["sessions.py"]
    game["game.py<br/>Kauplemismang"]
    reeglid["batteries · generators<br/>· events"]
    statsmod["statistics.py<br/>achievements.py"]
    db["db.py"]

    sdb[("sessions.sqlite3")]
    gdb[("gridrush.sqlite3")]

    sync["tools/sync_prices.py<br/>fetch_day · day_filter"]
    elering["Eleringi API"]

    sim & toolaud & stat & infoleht -->|"JSON + küpsis"| sisend
    sisend --> api
    api --> sess --> sdb
    api --> game
    api --> statsmod
    game --> reeglid
    game -->|"päeva hinnad"| db
    game -->|"ajalugu"| statsmod
    statsmod --> db
    db --> gdb
    elering -->|"HTTPS"| sync -->|"uued päevad"| db

    classDef web fill:#dbeafe,stroke:#2563eb,color:#0f172a
    classDef srv fill:#dcfce7,stroke:#16a34a,color:#0f172a
    classDef data fill:#fef3c7,stroke:#d97706,color:#0f172a
    classDef ext fill:#e5e7eb,stroke:#6b7280,color:#0f172a
    class sim,toolaud,stat,infoleht web
    class sisend,api,sess,game,reeglid,statsmod,db srv
    class sdb,gdb data
    class sync,elering ext
```

- Mänguserver ei pöördu kunagi Eleringi poole. Hinnad kogub eelnevalt käsurealt käivitatav `tools/sync_prices.py`, mäng loeb need ainult SQLite'ist ([backend 01](../backend/01-eleringi-api-ja-andmed.md), [backend 02](../backend/02-sqlite-andmebaas.md)).
- Brauser räägib ainult `api.py`-ga. Ülikooli serveri CGI-skript ja kohalik `dev_server.py` kutsuvad sama funktsiooni `kasitle()` ([backend 03](../backend/03-server-ja-manguseansid.md)).


## 3. Edasi lugemiseks

- [Mängu idee ja disain](00-mangu-idee-ja-disain.md) – miks mäng on selline ja millised disainiotsused tehti
- [Lehed](../frontend/02-lehed.md) – mis on igal lehel ja milliseid API teekondi see kasutab
- [Terviklik andmevoog](02-andmevoog.md) – hindade teekond Eleringist brauserini, ühe päringu teekond ja andmete päritolu
- [Mängu elutsükkel](03-mangu-elutsukkel.md) – mis juhtub lehe avamisest järgmise päevani
