# 02. Terviklik andmevoog

## 1. Hindadest brauserini

```text
Eleringi avalik elektrihindade API
    │ HTTPS, JSON, Eesti hinnakirjed
    ⇓
gridrush/fetch_day.py
    │ aja- ja riigipõhine päring
    ⇓
gridrush/day_filter.py
    │ sorteeritud [{timestamp, price}, ...]
    ⇓
tools/sync_prices.py
    │ kontroll: täielikkus, duplikaadid
    ⇓
gridrush/db.py ── SQLite: data/gridrush.sqlite3
    │               ├─ electricity_prices (hinnad)
    │               └─ games, transactions, daily_stats (mänguajalugu, statistics.py)
    │
    │ mängu alustamisel / päevavahetusel: ühe päeva 96 hinda
    ⇓
gridrush/game.py ── ühe mängija mänguseis (salvestatakse sessions.py abil)
    │   ├─ raha, energia, aktiivne ja omatud akud, ootel korraldus
    │   ├─ generaatorid ja nende automaatne müük
    │   ├─ kell, kiirus, hinnaperioodi indeks
    │   └─ salvesta_seis() → games, transactions, daily_stats
    ⇓
gridrush/api.py ── JSON API ja seansiküpsis gridrush_session
    │   (cgi-bin/api.py serveris, tools/dev_server.py oma arvutis)
    │
    ├── GET  cgi-bin/api.py/demo/state       → praegune mänguseis
    ├── GET  cgi-bin/api.py/demo/prices      → avanenud hinnad, ülejäänud null
    ├── GET  cgi-bin/api.py/stats?scope=…    → statistika ja saavutused
    ├── POST cgi-bin/api.py/demo/start, reset, resume, pause, speed, next-day
    ├── POST cgi-bin/api.py/demo/trade, cancel-order
    └── POST cgi-bin/api.py/demo/buy-battery, switch-battery, buy-generator
    ⇓
Brauser: chart.js, trading.js, global.js, popup.js, setup.js, stats.js, info.js
    └─ graafik, nupud, raha, aku, taristu, statistika ja teated
```

Kõigi teekondade sisend, vastus ja veakoodid on kirjeldatud dokumendis [backend 03](../backend/03-server-ja-manguseansid.md).

Väga oluline: `tools/sync_prices.py` ja mänguserver on erinevad protsessid. Mänguserver ei too uusi elektrihindu internetist; hindade kogumine toimub eraldi tööriistaga ja mäng loeb need SQLite'ist. Server kirjutab samasse andmebaasifaili ainult mänguajaloo tabeleid, mille loob käivitumisel `loo_tabelid()`.

## 2. Ühe päringu teekond (näide: ost)

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "14px", "lineColor": "#8a8a8a", "textColor": "#0f172a", "edgeLabelBackground": "#e5e7eb"}}}%%
flowchart LR
    brauser["Brauser<br/>trading.js"]
    sisend["cgi-bin/api.py"]
    laadi["1. laeb seansi"]
    tehing["2. Kauplemismang<br/>.tehing()"]
    salvesta["3. salvestab seansi"]
    sdb[("sessions.sqlite3")]
    gdb[("gridrush.sqlite3")]

    brauser -->|"POST demo/trade"| sisend --> laadi --> tehing --> salvesta
    salvesta -.->|"JSON-vastus"| brauser
    sdb --> laadi
    salvesta --> sdb
    tehing -->|"tehingud, ajalugu"| gdb

    classDef web fill:#dbeafe,stroke:#2563eb,color:#0f172a
    classDef srv fill:#dcfce7,stroke:#16a34a,color:#0f172a
    classDef data fill:#fef3c7,stroke:#d97706,color:#0f172a
    class brauser web
    class sisend,laadi,tehing,salvesta srv
    class sdb,gdb data
```

Iga päring läbib sama kolm sammu ühe andmebaasitehingu sees (`BEGIN IMMEDIATE` … `COMMIT`), nii et samaaegsed päringud ei sega üksteist. Teised teekonnad erinevad ainult 2. sammus: `kasitle()` kutsub teist meetodit (nt `jatka()`, `osta_aku()`, `uus_paev()`). Enne iga tegevust viib `_uuenda_kell()` mängukella järele: avab uued hinnaperioodid, rakendab päeva sündmuse, müüb generaatorite toodangu ja täidab ootel korralduse järgmise osa ([backend 05](../backend/05-serveripohine-mangukell.md)).

## 3. Kust andmed tulevad

| Andmed | Allikas → hoidla | Kes kasutab |
|---|---|---|
| Elektrihinnad | Eleringi API → `sync_prices.py` → `gridrush.sqlite3` (`electricity_prices`) | `game.py` mängu alguses ja päevavahetusel |
| Käimasolev mänguseis | `Kauplemismang` → `sessions.sqlite3` (`sessions`) iga päringu lõpus | `api.py` iga päringu alguses |
| Mänguajalugu | `Kauplemismang` → `statistics.py` → `gridrush.sqlite3` (`games`, `transactions`, `daily_stats`) | `GET stats`, saavutused |
| Saavutused | arvutatakse iga kord statistikast, ei salvestata | `global.js`, `stats.js` |
| Mängijatunnus | server loob → küpsis `gridrush_session` | `api.py` |
| Akude, generaatorite, sündmuste mudelid | konstandid failides `batteries.py`, `generators.py`, `events.py` | `game.py` |

Brauser ei hoia ühtegi andmeallikat: ta kuvab serverilt saadud seisu ja saadab ainult kasutaja tegevused. Tulevased hinnad ei jõua brauserisse kunagi ([backend 06](../backend/06-anti-cheat.md)).
